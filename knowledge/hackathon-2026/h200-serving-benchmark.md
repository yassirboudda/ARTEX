# H200 inference benchmark plan

## Establish a serving baseline

- Use the published DeepSeek V4.1 Flash vLLM recipe as the initial H200 reference. It uses four-way tensor parallelism and Engram offload to pinned host RAM. Record the actual GPU topology, host RAM, model revision, runtime version, and available KV memory before comparing configurations.
- Benchmark harmless structured-output workloads with 2K, 8K, and 32K input tokens at concurrency 1, 4, 8, and 16. Keep the output budget and workload fixed. Run cold and warm prefixes separately.
- Record output tokens per second, valid responses per second, p95 time to first token, p95 time per output token, prefix hit rate, preemptions, and KV occupancy. Prefix reuse primarily saves prefill work. Assess decode independently.

## Decide which experiments to run

- The llm.asm results are an RTX 3090 and Qwen reference. The author reports 224.55 tokens/s for the Linux static binary and 194–226 for a separate UEFI build of Qwen3.5-35B. Validate any Hopper implementation with its own baseline.
- SealKV reports peak throughput gains over BF16 with Qwen3-8B on an H100 at 64K. Check exact model and attention backend compatibility before comparing it with the native H200 cache. Include structured-output correctness and long-context retrieval accuracy.
- MFlashKV is a remote storage experiment. Its Hopper path requires compatible RoCEv2, GPUDirect RDMA, and DOCA. Consider it only if the serving baseline shows that eviction and repeated prefill cost more than remote cache reads.

## References

[vLLM DeepSeek V4.1 Flash recipe](https://github.com/vllm-project/recipes/blob/main/models/deepseek-ai/DeepSeek-V4.1-Flash.yaml)
[vLLM benchmark reference](https://docs.vllm.ai/en/stable/benchmarking/cli/)
[llm.asm engine benchmark](https://raw.githubusercontent.com/alesha-pro/llm.asm/main/00-engine/README.md)
[SealKV paper](https://arxiv.org/abs/2612.02036)
[MiniMax MFlashKV](https://github.com/MiniMax-AI/MFlashKV)
