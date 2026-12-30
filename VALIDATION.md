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

See [the post-reboot checks](LIGHT-CHECKS.md) for the reviewed boot-error baseline and bounded battery fixtures.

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

## Layer 0 and accelerator checks • initial streaming implementation

These measurements describe the first streaming implementation. [The later experiment](FOLLOWUP.md) covers the current session cache, multi-step comparisons, GPU matrix replay and target-only speculation.

A test-only llama.cpp hook routed all six Q2_X2 matrices in layer 0 to the physical Hexagon v81. On a single decode step following “Hello”, the CPU handled the Q8_0 key and value projections, attention, normalization, activation quantization, residuals and remaining layers. The DSP computed every row of the six ternary matrices. The ordinary server stays CPU-only.

| Projection | Complete rows | FastRPC calls |
|---|---:|---:|
| Attention query | 4,096 | 57 |
| Attention gate | 4,096 | 57 |
| Attention output | 6,656 | 57 |
| FFN gate | 19,968 | 278 |
| FFN up | 19,968 | 278 |
| FFN down | 6,656 | 278 |
| Total | 61,440 | 1,005 |

All six results, the 6,656-element layer output and two sets of 202,048 final logits matched the CPU trace byte for byte. Injecting a truncated second tile closed the DSP handle, discarded the partial output and produced identical results through CPU fallback. The test borrows GGML buffers synchronously, reuses 79,872 bytes of host output scratch and keeps one DSP session open. It does not retain a model mapping. Concurrent sessions are outside the test scope.

The old 32-block protocol would require 58,656 calls for 1,876,992 blocks. The new method sends up to 128 KiB of weights per call, shares one Q8_K vector across rows, and returns one float per row. On the same 12-row fixture, the new call took 595 µs including 115 µs in the DSP service. The old 12-call and 10-call paths took 4,543 and 3,738 µs respectively. Despite this reduction, the single decode step with layer 0 offloaded took 1,739 ms versus 357 ms on CPU. These single samples support keeping offload disabled. No throughput sweep was performed.

Adreno X2-90 OpenCL independently matched all twelve complete 6,656-wide FFN gate rows before and after output scaling. The block-level test still passed. Rusticl continued to warn about the installed libclc. GPU dispatch remains separate from the server.

## Quality and speculative decoding

The original NEON and Q2_X2 paths matched 4,849,152 additional FP32 logits on eight three-step continuations. Combined with the initial five prompts, this covers 8,890,112 exact values. Subtraction and capital-city prompts in English, Spanish, French, German, Chinese and Japanese passed. The eighth, a Python REPL snippet, produced `>>> 6` where the test required the answer to begin with `6`. This small set cannot measure general language quality.

The [Glimmer DFlash2 Stock 309 draft](https://huggingface.co/realmistaking/Muse-Glimmer-1.5-30B-DFlash2-CompactVRAM-309MiB-563MiB-GGUF/tree/2c43050fa929b31c90efe135c609b8e77d2720ef) loaded locally through b13449. The original NEON and private Q2_X2 targets each reproduced the same eight greedy tokens as their respective draft-free baseline. Both accepted **0 of 15 proposals** on “The capital of Australia is”. The draft was trained for the base family. Broader Puli compatibility remains uncertain.

| Target | Decode ms without / with draft | Whole test peak RSS KiB |
|---|---:|---:|
| NEON | 3,022 / 10,740 | 8,377,456 |
| Q2_X2 | 2,473 / 9,148 | 9,520,688 |

Each guarded test starts two servers sequentially. Peak RSS covers both runs and does not isolate draft memory. A second Q2_X2 check used the staged candidate and the prompt “1, 2, 3, 4,”. Both runs agreed on all eight tokens. The draft again accepted 0 of 15 proposals. Server VmHWM sampled after generation increased from 8,978,716 to 9,529,636 KiB (+538 MiB) and reported decode time rose from 2,489 to 9,096 ms. The server warned that automatic memory fitting could not measure the extra model before target context initialization. Both servers subsequently loaded. Keep speculation off by default.

## Reproducing the follow-up

Use the updated x2 runtime and the same guard prerequisites as above. Regenerate the accelerator fixtures as described in [X2.md](X2.md). The Hexagon SDK, FastRPC host library and a working OpenCL driver are required for the corresponding tests. Run these separately and check results between steps.

```sh
python tests/guard.py x2/hex.sh device
python tests/guard.py x2/rows.sh
python tests/guard.py x2/gpu.sh --rows
python tests/guard.py x2/layer.sh
python tests/guard.py python tests/quality.py
python tests/guard.py scripts/draft.sh
python tests/guard.py python tests/draft.py neon
python tests/guard.py python tests/draft.py x2
python tests/guard.py python tests/draft.py x2 '1, 2, 3, 4,'
```

## Local release preparation

The candidate adds 160 bytes of GGUF metadata to mark the modified model name and description. The staging script copies the tensor region unchanged and checks the original repack digest and tensor layout. The candidate contains the modified GGUF, JSON manifest, model card, NOTICE, license files, usage policy and SHA256SUMS. It excludes the draft, SDK, runtime binaries and device logs.

The [publisher's pinned card](https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/blob/1942c4667ec1ac4ba2c64513739f3b99390ab983/README.md) identifies Apache 2.0 for the base and the NAL for Loyal modifications. The [NAL](https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/blob/1942c4667ec1ac4ba2c64513739f3b99390ab983/LICENSE-NAL.txt) covers redistribution notices, attribution and Anthropic restrictions. Staging pins and checks all three upstream terms files. These steps prepare a local review folder and perform no upload.

```sh
d="${PULI_HOME:-$HOME/local-ai/puli-x2}"
python tests/guard.py python x2/stage.py "$d/hf-candidate"
tests/candidate.sh "$d/hf-candidate"
```

Use a new destination and allow at least 12 GiB free. The second command requires the earlier NEON smoke trace. To exercise the layer with the candidate, export `PULI_X2_FILE` pointing to its GGUF before running the layer check.

The staged GGUF is 8,774,824,672 bytes with SHA-256 `7eda87966a1ac973dcd48f26c1ca7f6db666f231dadc76d83b489733226a61a0`. Full file readback matched. The modified file loaded with its new name and matched all 808,192 logits of the NEON smoke trace. The layer and fallback tests above also ran with the staged file. [Release 1fba5f7](https://huggingface.co/Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF/tree/1fba5f75a3296c63e6a57abbe252b7a3546dd2f7) is public. Anonymous verification matched the remote LFS SHA-256 and length, the first and last 4 KiB of the model, the checksum list and all six accompanying files. Run `python scripts/check-public.py "$d/hf-candidate"` to repeat this check against the local release directory.

## Laptop health during follow-up

No new embedded controller transfer errors or PCIe error counter changes were observed during these tests. The display driver logged another timeout and the video codec reported a missing firmware file. Their relationship to the earlier freeze remains unknown. The highest sampled temperature in the follow-up was 49.6°C. Continue using guarded checks and keep the throughput sweep paused.
