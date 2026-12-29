# A16 validation • 29 December 2026

Based on Loyal Puli 1.5 by [Loyal](https://loyal.ai). The custom Q2_X2 checkpoint ran locally on the Snapdragon X2 Elite CPU. GPU and Hexagon tests are separate replays.

## Stability and temperature

A previous throughput run froze the machine. The prior boot showed display timeouts and corrected PCIe storage errors. The cause remains unresolved. Passive observation covered 8.01 hours with 481 samples, no gap above 150 seconds and no PCIe counter changes. Display timeouts recurred during the observation window. Idle transition correlation remains open. The wall-clock offset from monotonic time changed by 7,340.7 seconds across suspend, so compare events within each awake interval.

After resume both file digests matched. Short CPU tests showed zero new storage errors and the desktop responded before and after each run. The highest observed validation sample was 57.1°C. No heavy benchmark was attempted during these checks.

| File | Bytes | SHA-256 |
|---|---:|---|
| Original TQ1_G | 7,603,581,504 | `e6005c21f57c8383d57fb9cb3c44c972dde7b3c69545af1fd8d9f3ce4c52182c` |
| Local Q2_X2 | 8,774,824,512 | `ad6a4a5d11d78ff474f615746b7696e909d0e79ef97cfd47ade340968045cf10` |

Later, repeated I²C and DMA errors appeared on the ASUS embedded controller bus. The temperature monitor and validation wrapper now exclude the embedded controller and retain SoC thermal zones and NVMe sensors. The wrapper also checks for new bus warnings. The relationship to the earlier freeze is unknown.

The monitor samples SoC temperatures every second and NVMe temperatures every five seconds. The validation wrapper shares those samples, stops on data three seconds old, and checks PCIe counters every five seconds during work plus before and after each run. Run `python tests/thermal_check.py` to test the timing and thresholds without heating the machine.

## CPU correctness

With llama.cpp b13449, four threads, power saver and 512 context, all four paths returned “ Canberra. The capital” for “The capital of Australia is”. All 808,192 FP32 logits matched byte for byte. Q2_X2 sequential and batched prefill also agreed. Arithmetic, code, prose and Unicode added 3,232,768 matching logits for NEON versus Q2_X2. These comparisons cover 20 greedy steps across five prompts.

Each row below records one warm-file correctness check with six input tokens and four output tokens. The first choice comes from prefill. The remaining time includes exporting logits. The order was fixed and there were no repetitions. Sustained throughput and optimal thread count remain unknown.

| Mode | Load ms | Prefill ms | Next 3 steps ms | Peak RSS KiB |
|---|---:|---:|---:|---:|
| Reference | 404.63 | 15,074.00 | 7,772.51 | 7,778,428 |
| NEON | 415.58 | 2,349.11 | 1,305.40 | 7,777,948 |
| Fused | 432.17 | 2,336.80 | 1,296.24 | 7,779,616 |
| Q2_X2 | 379.85 | 1,906.84 | 1,067.88 | 8,923,600 |

For “Hello”, a two-token input, the four FP16 capacities produced identical logits across two choices. The Q8_0 run explicitly enabled flash attention. Both choices agreed with FP16, with relative logit L2 differences of 0.01618 and 0.01429. Leave FP16 enabled pending broader quality tests. These short probes do not assess retrieval or full-window behavior.

| Context | KV | KV MiB | First choice ms | Total ms | Peak RSS KiB | Minor faults |
|---:|---|---:|---:|---:|---:|---:|
| 512 | FP16 | 26 | 1036.98 | 1393.86 | 8,918,728 | 61,672 |
| 2048 | FP16 | 104 | 1063.78 | 1422.34 | 9,008,220 | 62,720 |
| 4096 | FP16 | 208 | 1048.28 | 1404.38 | 9,113,400 | 62,476 |
| 8192 | FP16 | 416 | 1045.59 | 1403.42 | 9,329,064 | 62,617 |
| 512 | Q8_0 | 13.81 | 1076.58 | 1434.10 | 8,918,144 | 61,660 |

Times start before backend initialization and end before teardown. Resource counters include the compiler and child processes in each guarded invocation. Major faults were zero throughout these five checks.

## Defects and replay

* The first FFN gate matched at input, scaling, rotation, projection and output on NEON, fused and Q2_X2. Independent reconstruction matched 6,656 products and thirteen 512-point transforms.
* Separate rounding of multiplication and addition changed four of twelve Hexagon rows by up to 0.00003052. Explicit fused operations in HVX replay, OpenCL and the host oracle restored agreement. The physical CDSP matched twelve 6,656-wide rows with 26 or 32 blocks per call (12 or 10 calls). A six-row CPU and six-row DSP split also matched. The host applies activation scales and assembles the output. A truncated request was rejected and the session reopened successfully.
* A standalone paired NEON prototype reused each activation vector for two rows. All twelve matched. It remains outside runtime dispatch pending speed measurements.
* One replay spent 70.1 µs packing on the host. With twelve calls, 138 µs of the 4,076.8 µs round trip ran inside the DSP service including HVX locking. With ten calls, service time was 112 µs of 3,594.5 µs. The differences include host work, scheduling, marshalling and transport. The service timer has microsecond resolution. Avoid extrapolating to full layers.
* The DSP module is ELF32. A single flat mapping of the 8.77 GB file exceeds its address space. The service accepts up to 32 records of 326 bytes per call. Actual available mapping space and persistent buffer lifetime remain untested.
* Live localhost chat answered Paris, then Rome over streaming, then Paris again with 158 of 164 prompt tokens cached. Attribution headers matched. A budget of 16 generated tokens was too short for this chat. The test allows 96. Invalid tools triggered HTTP 500. After patching request parsing, malformed tools, messages and JSON all returned HTTP 400. Tool continuation was checked with mock data.

## Reproduction on the test laptop

Follow [the build and conversion instructions](X2.md) first. These commands assume the A16 PCIe topology, AC power, Hyprland, power-profiles-daemon and a user systemd session. The optional eight-hour monitor below requests **system suspend at 80°C** and warns at 75°C. The separate validation wrapper stops work at 70°C. Software polling cannot enforce a hardware temperature cap. The ordinary launcher does not start the monitor.

```sh
systemd-run --user --unit=puli-thermal --collect -p RuntimeMaxSec=9h \
  powerprofilesctl launch --profile power-saver --reason Puli --appid puli-thermal \
  /usr/bin/python "$PWD/tests/thermal.py"
```

Run one check at a time. Inspect warnings and stop on instability.

```sh
tests/short-check.sh reference
tests/short-check.sh neon
tests/short-check.sh fused
tests/short-check.sh x2
tests/short-check.sh neon mixed
tests/short-check.sh x2 mixed
tests/short-check.sh x2 serial
cmp build/day/{smoke,serial}-x2.bin
tests/context.sh
tests/trace.sh
model="${PULI_HOME:-$HOME/local-ai/puli-x2}/Loyal-Puli-1.5-30B-Q2_X2.gguf"
python tests/rotation.py "$model"
# Requires the physical device build from X2.md
python tests/guard.py x2/rows.sh
python tests/guard.py scripts/package.sh
# Set stage to the final directory printed by package.sh
python tests/guard.py tests/isolated.sh "$stage/puli-arm64.tar.gz"
python tests/guard.py python tests/chat.py "$stage/puli-arm64/x2-bin/llama-server" "$model"
```

The local archive includes native binaries and notices. Bubblewrap verified checksums, library selection and server startup in version mode with the source tree and home directory hidden. Weights, SDK and device logs stay local.
