# Persistent Hexagon weights, Adreno matrices and Puli drafting

Based on Loyal Puli 1.5 by [Loyal](https://loyal.ai), repacked to Q2_X2. These are short A16 correctness experiments with four CPU threads, a 512-token context and power saver. The regular server stays on CPU. The experiments below use the [published build instructions](X2.md) and the [temperature guard](VALIDATION.md).

## Hexagon v81

The test plugin keeps six layer-zero Q2_X2 weight buffers inside one synchronous FastRPC session. It transfers each matrix once in chunks of at most 128 KiB. Every subsequent matrix request supplies the current Q8_K activation and reads up to 2,048 output rows. The service owns copies of the weights. It retains no pointers to transient RPC buffers and maps no checkpoint into the DSP address space. CPU work includes Q8_0 keys and values, attention, scaling and the other 51 layers.

| Matrix | Shape (rows × columns) | Initial weight bytes | Initial calls | Reuse calls |
|---|---:|---:|---:|---:|
| Attention query | 4,096 × 6,656 | 7,454,720 | 59 | 2 |
| Attention gate | 4,096 × 6,656 | 7,454,720 | 59 | 2 |
| Attention output | 6,656 × 4,096 | 7,454,720 | 61 | 4 |
| FFN gate | 19,968 × 6,656 | 36,341,760 | 288 | 10 |
| FFN up | 19,968 × 6,656 | 36,341,760 | 288 | 10 |
| FFN down | 6,656 × 19,968 | 36,341,760 | 282 | 4 |
| Total | 61,440 rows | 131,389,440 | 1,037 | 32 |

Counts include data and compute calls. Session setup, resets and teardown are excluded. Weight payload on reuse was **zero bytes**. The previous streamed implementation needed 1,005 calls per step. The session assumes one immutable model and one caller. Close the session before switching models. Do not load this plugin into a concurrent server.

For “Hello”, two single-token decode steps matched the CPU before and after cache reuse. Checks covered matrix inputs, projection results, complete layer outputs and all three logit vectors including prefill. A deliberately truncated upload discarded the partial layer and the CPU reproduced the same results. The service also rejected premature reads, duplicate writes, misaligned chunks, invalid matrix IDs and out-of-order offsets. Reset, early close and reopen passed.

The two post-prefill steps together took 2,971 ms with Hexagon and 720 ms on CPU. Fewer calls and less traffic did not make the hybrid path faster. These single observations include trace handling. The next optimization target is DSP computation, especially the FFN projections. Full-model residency remains untested.

## Adreno X2-90

The OpenCL test replays the second decode step from the CPU trace with 256-row tiles and bounded reusable buffers. All six matrices above matched across every row, before and after applying output scales. The host computes the scaled reference from the traced raw projection and checkpoint gain. This tests matrix-vector products for one activation per matrix. GPU inference is still experimental. Mesa Rusticl warned that the installed libclc lacked its expected patches.

## Puli-specific speculative decoding

The standalone greedy decoder checks Puli's vocabulary size and BOS, EOS and EOT identifiers. It uses tokenized single digits to propose simple increasing sequences and searches up to 256 recent tokens for repeated suffixes. Proposals stop at the reserved ID range. Up to three tokens are verified together by the target. A mismatch removes the rejected KV suffix and pauses drafting for two iterations. No external assistant or cross-request history is used.

| Prompt | Proposed | Accepted | Decode calls, greedy → lookup |
|---|---:|---:|---:|
| 1, 2, 3, 4, | 5 | 5 | 9 → 4 |
| red blue green red blue green red | 6 | 6 | 9 → 3 |
| The capital of Australia is | 0 | 0 | 9 → 9 |

All ten output tokens per case matched plain greedy decoding. Injecting an incorrect two-token guess exercised one rollback and preserved the output. These prompts deliberately exercise repetition and abstention. Acceptance here cannot predict general chat speed. The separate [DFlash2 probes](VALIDATION.md) used a different strategy and output budget.

## Reproduce on the A16

Rebuild the current x2 runtime with the test hook if necessary. Generate the block fixture and first-token trace as described in X2.md and VALIDATION.md. Run each command separately, stopping on a mismatch, thermal alert or hardware warning. Use the same GGUF for the trace and replay. The display report is read-only.

```sh
python tests/guard.py x2/hex.sh device
python tests/guard.py x2/rows.sh
python tests/guard.py x2/layer.sh
python tests/guard.py python x2/matrices.py
python tests/guard.py x2/speculate.sh
# Optional raw continuation with a custom prompt, capped at 128 input and 10 output tokens
python tests/guard.py x2/speculate.sh '2, 3, 4, 5,'
python tests/display.py
```

The matrix fixture is created in a temporary file under build and removed on normal exit. Activation traces remain under build/day. Keep them private.

## Display investigation

On kernel 7.3.8-26-omarchy the first 41 DPU timeout entries observed in the current boot all named encoder 42. Read-only `modetest -M msm -e -c` identified encoder 42 as the built-in eDP-1 panel at 2880 × 1800, running at 120 Hz. The attached DP-1 display used a different encoder. The preceding boot also logged 41 encoder-42 warnings.

The [upstream DPU disable handler](https://codebrowser.dev/linux/linux/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c.html#1424) reports a frame completion timer still pending during encoder disable. The local boot separately recorded a warning about vblank being disabled in self-refresh. Panel self-refresh transitions warrant investigation. The exact local kernel source was unavailable and no causal link to the earlier system freeze was established.

At the first 41-event snapshot, no timeout was within five seconds of a logged screensaver start, idle cancellation, wake command or return to activity. Two fell within 30 seconds of a screensaver start. A later snapshot at 14:04 PST contained 59 warnings. Only one was within five seconds of a screensaver start, and none were within five seconds of a logged wake, cancellation or return to activity. Warnings continued while inference was idle. The journal has limited desktop transition coverage and the script compares monotonic timestamps within a single boot. No refresh rate, display power, kernel or firmware settings were changed. A supervised comparison at 60 Hz would be informative if the user wants to change the display mode.
