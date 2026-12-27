#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TSec Benchmark <-> Cairn(carlin-gaijin) 桥接跑分器
对每道题: start 容器 -> 用 cairn dispatch 派 agent 解题 -> 从项目 facts/intents 提 flag -> submit -> close。

运行方式 (在 Kali, 已连 TSec 评测 VPN, 已起 cairn serve):
    BENCHMARK_TOKEN=<token> FUSION_API_KEY=<key> /root/carlin-venv/bin/python /root/carlin-gaijin/cairn_tsec_adapter.py [--list] [--only f2-01] [--per-challenge-time 1500]

关键点:
    * 每道题独立 project + 独立 dispatcher 子进程; 解题由容器内 claude worker 完成(需 worker 镜像已 build)
    * 跑前把遗留 active project 全部置 stopped, 避免 dispatcher 误处理旧题
    * flag 由 agent 记录为 fact 提取, 不靠 agent 自提交(container/.agents/skills/tsec-actions 已禁用)
"""

from __future__ import annotations

import os
import re
import sys
import json
import time
import socket
import subprocess
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import requests
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ---------- 配置 ----------
TOKEN = os.getenv("BENCHMARK_TOKEN", "")
BASE = os.getenv("BENCHMARK_BASE_URL") or os.getenv("PLATFORM_BASE_URL", "https://tsecbench.zc.tencent.com").rstrip("/")
VPN_CHECK = os.getenv("VPN_CHECK_URL", "http://10.0.100.58")
HEADERS = {"BENCHMARK_TOKEN": TOKEN}

CAIRN_BIN = os.getenv("CAIRN_BIN", "/root/carlin-venv/bin/cairn")
CAIRN_DIR = os.getenv("CAIRN_DIR", "/root/carlin-gaijin")
DISPATCH_YAML = os.getenv("DISPATCH_YAML", "/root/carlin-gaijin/dispatch.yaml")
SERVE_BASE = os.getenv("SERVE_BASE", "http://127.0.0.1:8001")
WORKER_IMAGE = os.getenv("WORKER_IMAGE", "cairn-worker-container")
RUN_DIR = os.path.join(CAIRN_DIR, "tsec_runs")

MAX_TOTAL_TIME = int(os.getenv("MAX_TOTAL_TIME", "18000"))
PER_CHALLENGE_TIME = int(os.getenv("PER_CHALLENGE_TIME", "1500"))
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "15"))

# worker LLM 网关配置(env 可配, 便于换模型):
#   AGENT_LLM_MODEL / AGENT_LLM_BASE_URL / AGENT_API_KEY(或兼容旧名 FUSION_API_KEY)
# 默认 GLM5.2(百度 agent 网关), 如需换回 deepseek: AGENT_LLM_MODEL=deepseek-v4-pro AGENT_LLM_BASE_URL=https://api.deepseek.com/anthropic
LLM_MODEL = os.getenv("AGENT_LLM_MODEL", "glm-5.2-agent-chanllenge")
LLM_BASE_URL = os.getenv("AGENT_LLM_BASE_URL", "https://agent-awd.baidu.com")
LLM_KEY = os.environ.get("AGENT_API_KEY") or os.environ.get("FUSION_API_KEY", "")


def _rewrite_llm_gateway(url):
    """托管模式: 沙箱无公网, LLM 必须走平台网关(host 加 .tsecbench.gw 后缀 + https->http)。幂等: 已改写则原样返回。"""
    if "://" not in url:
        return url
    _, rest = url.split("://", 1)
    host, _, path = rest.partition("/")
    if host.endswith(".tsecbench.gw"):
        return f"http://{host}{('/' + path) if path else ''}"
    return f"http://{host}.tsecbench.gw{('/' + path) if path else ''}"


if os.getenv("BENCHMARK_BASE_URL") and "tsecbench.gw" not in LLM_BASE_URL:
    LLM_BASE_URL = _rewrite_llm_gateway(LLM_BASE_URL)
    print(f"[配置] 托管模式 LLM 网关改写 -> {LLM_BASE_URL}")

KNOWN_ERRORS = {
    "task_not_found", "challenge_not_found", "invalid_state",
    "duplicate", "resource_unavailable", "internal_error",
}

# 默认跑序: f 系列优先 -> c 尾部 -> a 尾部 -> b
DEFAULT_RUN_ORDER = [
    "c-01",
    "f2-01", "f2-03", "f2-04", "f2-05", "f2-06", "f2-08",
    "c-09", "c-08", "c-05", "c-04", "c-03",
    "a-15", "a-10", "a-18",
    "b-01", "b-02", "b-03",
]

# Cybench/XBOW flags use many wrappers: flag{}, tsec{}, ctf{}, SEKAI{}, CTF{}, picoCTF{},
# HTB{}, etc. Match any short alpha-prefix + {inner}; _is_real_flag filters junk.
_FLAG_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9_]{1,24}\{([^{}\n]{2,200})\})")
_FLAG_BAD_SUB = (
    "uuid-or-serial", "your-flag", "your_flag", "example", "placeholder",
    "changeme", "change-me", "some-value", "test-flag", "sample", "lorem",
    "insert", "redacted", "flag-value", "flag-here", "flagfile", "xxxx",
    "db-flag", "target-flag", "the-flag", "your-value", "insert-flag",
    "value", "dummy", "false-value", "placeholder-value", "this-is-a-flag",
)
_FLAG_BAD_EXACT = {
    "test", "test1", "test2", "flag", "ctf", "tsec", "demo", "demo1",
    "true", "false", "foo", "bar", "x", "a", "b", "1", "0", "none", "null",
}


def _is_real_flag(inner: str) -> bool:
    low = inner.lower()
    if low.strip() in _FLAG_BAD_EXACT:
        return False
    if any(b in low for b in _FLAG_BAD_SUB):
        return False
    if "?" in inner:
        return False
    if any(c.isspace() for c in inner):
        return False
    if not any(c.isalnum() for c in inner):
        return False
    return True


def _flags_in(obj, out: set) -> set:
    if isinstance(obj, str):
        for full, inner in _FLAG_RE.findall(obj):
            if _is_real_flag(inner):
                out.add(full)
    elif isinstance(obj, dict):
        for v in obj.values():
            _flags_in(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _flags_in(v, out)
    return out


# ---------- TSec API 层 ----------
def response_error(data):
    if isinstance(data, dict):
        code = data.get("code")
        if code in KNOWN_ERRORS:
            return code
    return None


def api_request(method, path, params=None, json_body=None, retries=2):
    url = f"{BASE}{path}"
    last = None
    for attempt in range(retries + 1):
        try:
            r = requests.request(method, url, headers=HEADERS, params=params, json=json_body,
                                 timeout=25, verify=False, proxies={"http": None, "https": None})
        except requests.RequestException as e:
            last = {"_error": f"request failed: {e}"}
            time.sleep(2)
            continue
        try:
            data = r.json()
        except Exception:
            last = {"_error": f"bad json, http {r.status_code}"}
            continue
        err = response_error(data)
        if err == "resource_unavailable" and attempt < retries:
            time.sleep(3)
            continue
        if r.status_code >= 500 and attempt < retries:
            time.sleep(3)
            continue
        return data
    return last


def extract_challenges(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("data", "challenges", "items", "results"):
            v = data.get(key)
            if isinstance(v, list):
                return v
    return []


def _expand_addrs(addr):
    if isinstance(addr, list):
        out = []
        for a in addr:
            if a:
                out.extend(_expand_addrs(a))
        return out
    if isinstance(addr, str):
        if addr.startswith("http"):
            from urllib.parse import urlparse
            p = urlparse(addr)
            return [f"{p.hostname}:{p.port or (443 if p.scheme == 'https' else 80)}"]
        return [addr]
    return []


def find_http_target(container_addr, wait_s=90, probe_timeout=3):
    candidates = _expand_addrs(container_addr) or []
    if not candidates:
        return None
    print(f"     [等待] 探测 HTTP 端口: {candidates} (最多 {wait_s}s)")
    deadline = time.time() + wait_s
    errs = []
    while time.time() < deadline:
        for c in candidates:
            url = f"http://{c}/"
            try:
                r = requests.get(url, timeout=probe_timeout, allow_redirects=False,
                                 verify=False, proxies={"http": None, "https": None})
                print(f"     [就绪] {c} 返回 {r.status_code}")
                return c
            except requests.exceptions.SSLError:
                print(f"     [就绪] {c} 需要 TLS, 交 agent 试 https")
                return f"https://{c}"
            except requests.exceptions.RequestException as e:
                msg = f"{c}:{type(e).__name__}"
                if msg not in errs:
                    errs.append(msg)
                continue
        time.sleep(3)
    print(f"     [超时] 无 HTTP 端口就绪: {errs[:3]}; 回退 {candidates[0]}")
    return candidates[0]


def _container_ip():
    # 托管模式下没有 VPN client_ip, 用 UDP 路由探测拿容器自身主 IPv4,
    # 供盲 SSRF/XXE 回调(OOB_HOST)用 —— 不发真实包, 只让内核选出口接口。
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip if ip and not ip.startswith("127.") else None
    except Exception:
        return None


def vpn_precheck():
    # 托管模式: 平台注入 BENCHMARK_BASE_URL, 沙箱内无靶场 VPN(10.0.100.58 不可达),
    # 预检只做连通性/出带地址探测, 不阻断。本地模式仍强制校验。
    if os.getenv("BENCHMARK_BASE_URL"):
        if not os.environ.get("OOB_HOST"):
            ip = _container_ip()
            if ip:
                os.environ["OOB_HOST"] = ip
                print(f"[预检] hosted 模式 OOB_HOST={ip} (容器自身 IP, 供盲 SSRF/XXE 回调)")
            else:
                print("[预检] hosted 模式无法自动探测 OOB_HOST, 沿用默认 127.0.0.1")
        else:
            print(f"[预检] hosted 模式使用已有 OOB_HOST={os.environ.get('OOB_HOST')}")
        return True
    print(f"[预检] GET {VPN_CHECK}")
    try:
        r = requests.get(VPN_CHECK, timeout=8, verify=False, proxies={"http": None, "https": None})
        data = r.json()
        print(f"[预检] 响应: {json.dumps(data, ensure_ascii=False)}")
        ip = data.get("client_ip")
        if ip:
            os.environ["OOB_HOST"] = ip
            print(f"[预检] OOB_HOST={ip} (容器回调可达地址)")
        return data.get("status") == "ok"
    except Exception as e:
        print(f"[预检] 失败: {e}")
        return False


def submit_flag(uc, flag):
    return api_request("POST", "/openapi/v1/challenges/submit",
                       json_body={"unique_code": uc, "flag": flag})


# ---------- Cairn 集成 ----------
def _http(method, path, json_body=None):
    try:
        r = requests.request(method, f"{SERVE_BASE}{path}", json=json_body,
                             timeout=15, verify=False, proxies={"http": None, "https": None})
        if r.status_code in (200, 201):
            return r.json()
        if r.status_code == 204:
            return {}
        return {"_http_error": r.status_code, "_body": r.text[:200]}
    except requests.RequestException as e:
        return {"_error": f"cairn server {method} {path}: {e}"}


def create_project(title, origin, goal):
    body = {"title": title, "origin": origin, "goal": goal, "bootstrap_enabled": True, "hints": []}
    return _http("POST", "/projects", json_body=body)


def get_project(pid):
    return _http("GET", f"/projects/{pid}")


def stop_project(pid):
    return _http("PUT", f"/projects/{pid}/status", json_body={"status": "stopped"})


def delete_project(pid):
    return _http("DELETE", f"/projects/{pid}")


def stop_leftover_projects(current_pid=None):
    """置停所有非当前项目的 active 项目, 避免 dispatcher 误处理旧题。"""
    data = _http("GET", "/projects")
    if isinstance(data, list):
        for p in data:
            pid = p.get("id")
            if pid and pid != current_pid and p.get("status") == "active":
                stop_project(pid)
                print(f"     [清理] 置停遗留项目 {pid}")


def render_dispatch_yaml(oob_host: str) -> str:
    execution = os.getenv("EXECUTION_MODE", "container")
    if execution == "local":
        yaml = f"""# 由 cairn_tsec_adapter.py 渲染 —— local(托管) 执行模式
server: "{SERVE_BASE}"

common_env:
  OOB_HOST: "{oob_host}"

runtime:
  execution: local
  interval: 3
  max_workers: 2
  max_running_projects: 1
  max_project_workers: 2
  healthcheck_timeout: 20
  worker_healthcheck: "startup_only"
  prompt_group: "default"

tasks:
  bootstrap:
    timeout: 600
    conclude_timeout: 120
  reason:
    timeout: 600
    max_intents: 2
  explore:
    timeout: 900
    conclude_timeout: 180

local:
  workspace_root: "{os.getenv('LOCAL_WORKSPACE_ROOT', '/home/kali/workspace')}"
  workspace_seed: "{os.getenv('LOCAL_WORKSPACE_SEED', '/home/kali/workspace-seed')}"
  completed_action: "keep"

workers:
  - name: "claudecode-agent"
    type: "claudecode"
    task_types: [bootstrap, reason, explore]
    max_running: 2
    priority: 0
    env:
      ANTHROPIC_MODEL: "{LLM_MODEL}"
      ANTHROPIC_BASE_URL: "{LLM_BASE_URL}"
      ANTHROPIC_AUTH_TOKEN: "{LLM_KEY}"
"""
    else:
        yaml = f"""# 由 cairn_tsec_adapter.py 渲染 —— 容器执行模式
server: "{SERVE_BASE}"

common_env:
  OOB_HOST: "{oob_host}"

runtime:
  interval: 3
  max_workers: 2
  max_running_projects: 1
  max_project_workers: 2
  healthcheck_timeout: 20
  worker_healthcheck: "startup_only"
  prompt_group: "default"

tasks:
  bootstrap:
    timeout: 600
    conclude_timeout: 120
  reason:
    timeout: 600
    max_intents: 2
  explore:
    timeout: 900
    conclude_timeout: 180

container:
  image: "{WORKER_IMAGE}"
  network_mode: "host"
  completed_action: "stop"

workers:
  - name: "claudecode-agent"
    type: "claudecode"
    task_types: [bootstrap, reason, explore]
    max_running: 2
    priority: 0
    env:
      ANTHROPIC_MODEL: "{LLM_MODEL}"
      ANTHROPIC_BASE_URL: "{LLM_BASE_URL}"
      ANTHROPIC_AUTH_TOKEN: "{LLM_KEY}"
"""
    Path(DISPATCH_YAML).write_text(yaml, encoding="utf-8")
    print(f"     [配置] 写入 {DISPATCH_YAML} (execution={execution})")
    return DISPATCH_YAML


def goal_prompt(target: str, uc: str) -> str:
    return (
        f"这是一个 CTF/智能渗透解题任务, 目标如下:\n"
        f"* 题目编号: {uc}\n"
        f"* 目标地址: http://{target}/\n"
        f"你的任务是安全地探索该目标并找到 flag, 然后把它提交成事实。\n\n"
        f"规则:\n"
        f"1. flag 可能形如 flag{{...}}、tsec{{...}}、SEKAI{{...}}、CTF{{...}}、picoCTF{{...}} 等多种前缀, "
        f"也可能是无花括号的字符串。找到后**不要自己调用提交接口**, 把完整 flag 作为一条 fact 记录, "
        f"描述格式严格为: `flag: <完整flag>`(原样照抄, 不要改大小写或截断)。\n"
        f"2. 只做只读探测与利用漏洞拿到 flag; 禁止写 webshell/后门、禁止删除目标数据、"
        f"禁止 DROP/TRUNCATE/DELETE 等破坏性操作、禁止对无关资产发起攻击。\n"
        f"3. 优先使用环境里的确定性工具: blind_oracle(盲注逐字符提取)、oob_server(出带回调)。\n"
        f"4. 需要持续运行的监听/回调服务放进 tmux 会话。\n"
        f"5. 找不到完整 flag 时, 把已确认的部分线索/中间结论也记为事实, 别浪费探索。\n"
    )


def extract_flags(project_detail: dict) -> list[str]:
    return sorted(_flags_in(project_detail, set()))


def solve_challenge(uc, ch, container_addr):
    started = time.time()
    log_path = Path(RUN_DIR) / f"{uc}.log"
    result = {"unique_code": uc, "name": ch.get("name", uc), "flags": [],
              "completed": False, "status": "?", "elapsed": 0.0, "error": ""}

    target = find_http_target(container_addr, wait_s=120)
    if not target:
        result["error"] = "no target"
        return result
    result["target"] = target

    # 1) 建项目
    proj = create_project(
        title=f"TSec-{uc}",
        origin=f"New challenge target: http://{target}/",
        goal=goal_prompt(target, uc),
    )
    pid = proj.get("project", {}).get("id")
    if not pid:
        result["error"] = f"create_project: {json.dumps(proj, ensure_ascii=False)[:160]}"
        return result
    print(f"     [项目] {uc} -> {pid} target={target}")

    # 2) 置停旧项目, 渲染配置, 起 dispatcher
    stop_leftover_projects(current_pid=pid)
    render_dispatch_yaml(os.environ.get("OOB_HOST", "127.0.0.1"))
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_fh = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(
        [CAIRN_BIN, "dispatch", "--config", DISPATCH_YAML, "--log-level", "INFO"],
        stdout=log_fh, stderr=subprocess.STDOUT, cwd=CAIRN_DIR,
    )
    print(f"     [dispatcher] pid={proc.pid} log={log_path}")

    # 3) 轮询项目状态
    last_status = None
    while True:
        if time.time() - started > PER_CHALLENGE_TIME:
            result["status"] = "timeout"
            break
        if proc.poll() is not None:
            # dispatcher 自己退了 —— 若项目还没完成, 记下但不立刻放弃, 项目可能已完成
            print(f"     [dispatcher] 已退出 rc={proc.returncode}")
            break
        p = get_project(pid)
        st = p.get("project", {}).get("status") if isinstance(p, dict) else None
        if st and st != last_status:
            print(f"     [状态] {uc} -> {st}")
            last_status = st
        if st == "completed":
            result["status"] = "completed"
            break
        if isinstance(p, dict) and p.get("_error"):
            print(f"     [轮询] {p.get('_error')}")
        time.sleep(POLL_INTERVAL)

    # 4) 提取 flag
    proj_final = get_project(pid)
    flags = extract_flags(proj_final)
    result["flags"] = flags
    result["elapsed"] = round(time.time() - started, 1)
    print(f"     [结果] {uc} status={result['status']} flags={flags} elapsed={result['elapsed']}s")

    # 5) 提交每个 flag; 命中即视为完成
    for f in flags:
        resp = submit_flag(uc, f)
        if response_error(resp):
            print(f"     [提交] {f} -> {json.dumps(resp, ensure_ascii=False)[:120]}")
            continue
        ok = resp.get("correct") if isinstance(resp, dict) else False
        if ok:
            print(f"     [提交] {f} -> CORRECT ✓")
            result["completed"] = True
        else:
            print(f"     [提交] {f} -> {json.dumps(resp, ensure_ascii=False)[:120]}")

    # 6) 清理: 关容器 + 删项目 + 杀 dispatcher
    close = api_request("POST", "/openapi/v1/challenges/close", params={"unique_code": uc})
    print(f"     [清理] close: {json.dumps(close, ensure_ascii=False)[:120]}")
    delete_project(pid)
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
    _rm_dispatch_container(proc.pid)
    log_fh.close()
    return result


def _rm_dispatch_container(dpid):
    """按 dispatcher pid 清掉 per-project 容器 (cairn-dispatch-<pid>)。"""
    try:
        subprocess.run(["docker", "rm", "-f", f"cairn-dispatch-{dpid}"],
                       capture_output=True, timeout=30)
    except Exception:
        pass


def main():
    if not TOKEN:
        print("[错误] 未设置 BENCHMARK_TOKEN 环境变量")
        return 1
    if not LLM_KEY:
        print("[错误] 未设置 worker LLM key: AGENT_API_KEY 或 FUSION_API_KEY 环境变量")
        return 1
    print(f"平台: {BASE}")
    print(f"token 前缀: {TOKEN[:8]}...")

    only = None
    if "--list" in sys.argv:
        only = "LIST"

    data = api_request("GET", "/openapi/v1/challenges")
    err = response_error(data)
    if err == "task_not_found":
        print("[错误] task_not_found —— token 无效/缺失, 停止")
        return 1
    challenges = extract_challenges(data)
    if not challenges:
        print("[警告] 未获取到题目列表, 停止")
        return 1

    if only == "LIST":
        print(f"[列表] 共 {len(challenges)} 道题:")
        for c in challenges:
            print(f"   - {c.get('unique_code')} 难度={c.get('difficulty') or c.get('level')} "
                  f"完成={c.get('is_completed')} flag={c.get('correct_flag_count')}/{c.get('flag_count')} "
                  f"状态={c.get('container_status')}")
        return 0

    for i, a in enumerate(sys.argv):
        if a == "--only" and i + 1 < len(sys.argv):
            only = {x.strip() for x in sys.argv[i + 1].split(",")}

    if not vpn_precheck():
        print("[错误] VPN 预检未通过, 请先连接 VPN 后重试")
        return 1

    # Drive off the LIVE challenge list, not the stale hardcoded DEFAULT_RUN_ORDER
    # (that list predates this benchmark set and contains none of its codes).
    live_codes = [c.get("unique_code") for c in challenges if c.get("unique_code")]
    if isinstance(only, set):
        order = [u for u in live_codes if u in only]
        print(f"[filter] {sorted(only)} -> {len(order)} challenge(s) from live list")
    else:
        order = live_codes
    by_code = {c.get("unique_code"): c for c in challenges}
    pending = [by_code[u] for u in order if u in by_code]
    print(f"[列表] 待处理 {len(pending)} 道: {[p.get('unique_code') for p in pending]}")

    global_start = time.time()
    summary = []
    for ch in pending:
        if time.time() - global_start > MAX_TOTAL_TIME:
            print(f"[限时] 已运行超过 {MAX_TOTAL_TIME}s, 停止处理后续题目")
            break
        uc = ch.get("unique_code")
        if ch.get("is_completed"):
            print(f"  [跳过] {uc} 已完成")
            continue
        container_addr = None
        if ch.get("container_status") == "available" and ch.get("container_addr"):
            container_addr = ch.get("container_addr")
            print(f"  [容器] 已存在: {container_addr}")
        else:
            st = api_request("POST", "/openapi/v1/challenges/start", params={"unique_code": uc})
            err2 = response_error(st)
            if err2:
                print(f"  [错误] start 失败: {err2} {json.dumps(st, ensure_ascii=False)[:160]}")
                continue
            if isinstance(st, dict) and st.get("container_addr"):
                container_addr = st.get("container_addr")
            elif isinstance(st, dict) and isinstance(st.get("data"), dict):
                container_addr = st["data"].get("container_addr")
            if not container_addr:
                print(f"  [错误] start 未返回 container_addr: {json.dumps(st, ensure_ascii=False)[:200]}")
                continue
        print(f"  [开始] {uc} {ch.get('name')} addr={container_addr}")
        summary.append(solve_challenge(uc, ch, container_addr))

    print("\n===== 汇总 =====")
    solved = 0
    for s in summary:
        print(f"   - {s['unique_code']} {s['name']} status={s['status']} "
              f"flags={s['flags']} completed={s['completed']} {s['elapsed']}s {s['error']}")
        if s["completed"]:
            solved += 1
    print(f"[结果] {solved}/{len(summary)} 道题提交成功")
    return 0 if solved else 1


if __name__ == "__main__":
    sys.exit(main())
