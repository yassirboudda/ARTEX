FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY swarmkit ./swarmkit

# Run as a non-root UID. Combined with the compose hardening
# (cap_drop ALL, no-new-privileges, read_only rootfs, pids/mem/cpu limits,
# no docker socket, and workers on an internal-only network) this keeps the
# blast radius of a compromised "Nemo Claw" agent to a single throwaway container.
RUN useradd -m -u 10001 agent
USER 10001
ENV PYTHONUNBUFFERED=1

# The actual process is chosen per-service by docker-compose `command:`.
CMD ["python", "-c", "print('set a command in docker-compose')"]
