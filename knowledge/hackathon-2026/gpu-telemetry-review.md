# GPU telemetry review

## Read a device in context

- In GPU telemetry, open Details for a device. Check its workload group before comparing readings.
- Use the compute chart for activity and the VRAM chart for memory pressure. A device can retain allocated memory while it is idle.
- Check temperatures and power alongside recent samples. A single sample can reflect a transient change.

## Record a useful observation

- Pause updates to hold a stable view. Record the device, workload, metric, timestamp, and the relevant observation window.
- Compare the pattern across devices running the same workload. Note the expected baseline before classifying a deviation.
- Treat values in this PoC as generated fixtures when describing an exercise.

## Reference

[OpenTelemetry metrics specification](https://opentelemetry.io/docs/specs/otel/metrics/)
