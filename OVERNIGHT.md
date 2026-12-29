# Trit and Spark • overnight engineering checklist

**Current decision — passive observation only.** A forced shutdown interrupted the first throughput run. The previous kernel journal recorded display timeouts and a burst of correctable PCIe errors on the NVMe path. Causality is unresolved. No throughput claim is supported. Keep heavy stages off the unattended queue until a supervised smoke test succeeds.

## Completed before the interruption

- [x] Pin llama.cpp b13449, publisher patch and original checkpoint by SHA-256.
- [x] Verify the 7,603,581,504-byte file against the publisher digest.
- [x] Build the upstream ARM64 runtime and preserve the reference CPU library.
- [x] Implement the NEON SDOT path with separate 16-weight gain groups.
- [x] Check 1,024 synthetic dot products against the generic implementation.
- [x] Run the publisher quantization tests.
- [x] Inspect 312 ternary tensors and enumerate four matrix shapes.
- [x] Round-trip 16,384 sampled weights through a 70-byte two-bit layout.
- [x] Check 1,024 pre-gain group sums in the v81 simulator.
- [x] Repeat those checks on physical CDSP over FastRPC.
- [x] Correct rounding in the first two fused butterfly passes.
- [x] Match 16 steps of full logits on one prompt across all three CPU variants.

## Tonight • low-impact checks

- [ ] Preserve the prior boot ID and the incident timeline locally.
- [ ] Record root-port and NVMe endpoint error counters separately.
- [ ] Track corrected, nonfatal and fatal errors independently.
- [ ] Sample available memory, swap, CPU temperature and power state.
- [ ] Detect gaps caused by sleep, shutdown or clock changes.
- [ ] Check whether PCIe events recur without inference.
- [ ] Check for new display timeouts and correlate with idle transitions.
- [ ] Review Btrfs errors and NVMe controller resets.
- [ ] Distinguish FastRPC failures from GPU and display messages.
- [ ] Preserve logs privately and exclude device identifiers from public results.
- [ ] Check launcher help and shell syntax without loading weights.
- [ ] Audit the Git index for generated SDK files, weights and credentials.
- [ ] Verify the MIT code license and upstream model attribution.
- [ ] Verify GitHub and Hugging Face links and image rendering.
- [ ] Summarize observed hours and missing data in a morning report.

## First supervised session • stability gate

- [ ] Confirm backups and inspect drive health and controller error logs.
- [ ] Compare current PCIe link state with the earlier A16 SSD investigation.
- [ ] Review the display-driver warning on boot.
- [ ] Compare wall clock and monotonic time before correlating events.
- [ ] Recheck model integrity after the forced shutdown.
- [ ] Verify available memory and free storage before loading.
- [ ] Capture a no-model idle baseline for comparison.
- [ ] Run one 4-thread, 4-token reference completion.
- [ ] Check for new kernel warnings, UI lag and SSD errors immediately.
- [ ] Repeat one small NEON completion only after the first passes.
- [ ] Run a separate fused completion under the same conditions.
- [ ] Verify process teardown and memory recovery after each run.
- [ ] Require stable counters and a responsive desktop before increasing load.

Stop on any new storage errors, controller reset, persistent display lag, failed parity, severe memory pressure or lost power. Save the partial result. Do not automatically retry a hang, reset the DSP or change kernel settings.

## Correctness before speed

- [ ] Verify that the dynamic linker selects each requested library.
- [ ] Sweep trit boundary bytes 85, 86, 170 and 171.
- [ ] Exercise the four packed tail bytes independently.
- [ ] Test every gain position and both 128-weight scales.
- [ ] Compare all-zero, alternating and saturated signed activations.
- [ ] Check every observed projection width against the generic path.
- [ ] Compare first-layer activations before and after rotation.
- [ ] Isolate input scaling from FWHT normalization.
- [ ] Compare scalar and fused transforms on impulse vectors.
- [ ] Check FP16 inputs still take the upstream path.
- [ ] Expand greedy logit checks to arithmetic, code, prose and Unicode.
- [ ] Save first divergent position, maximum error and top-two margin.
- [ ] Compare batched prefill with sequential decoding.
- [ ] Validate cache reuse across independent requests.

## CPU performance matrix

- [ ] Start with a short 12-thread reference run and save the raw sample.
- [ ] Compare reference, NEON and fused at equal prompt and decode lengths.
- [ ] Randomize order across five repetitions.
- [ ] Sweep 4, 6, 8, 10, 12, 14, 16 and 18 threads gradually.
- [ ] Compare performance cores alone with mixed scheduling.
- [ ] Separate prompt processing from generation.
- [ ] Test prompt lengths 32, 128, 512 and 2,048.
- [ ] Compare 32, 128 and 256 generated tokens.
- [ ] Report time to first token and end-to-end latency.
- [ ] Separate cold startup from warm startup without dropping system caches.
- [ ] Measure peak resident memory and page faults.
- [ ] Compare isolated dot-product time with full-model time.
- [ ] Profile gain unpacking and horizontal reductions.
- [ ] Evaluate paired-row reuse of Q8_K activations.
- [ ] Check whether explicit rounding costs more than the fused passes save.
- [ ] Compare medians, spread and temperature drift.
- [ ] Retain the simplest variant that wins repeatably at matched accuracy.

## Quantization and memory

- [ ] Count exact bytes by GGUF tensor type.
- [ ] Estimate bytes streamed per generated token excluding unused embedding rows.
- [ ] Validate two-bit repacking across all 312 tensors in streaming chunks.
- [ ] Preserve the gain and scale bytes exactly.
- [ ] Compare the 70-byte block with a padded layout.
- [ ] Benchmark unpacking overhead against the larger memory footprint.
- [ ] Keep activation quantization fixed during weight comparisons.
- [ ] Evaluate Q8_0 activations separately from Q8_K.
- [ ] Compare official Q4_K_M and Q8_0 checkpoints after checking disk space.
- [ ] Measure task quality and logit drift on a common prompt set.

## Hexagon v81 • inspired by HexEngine

- [ ] Expand replay fixtures to all observed shapes and layers.
- [ ] Apply gains and logarithmic scales on the DSP.
- [ ] Compare final floating-point projections against the CPU reference.
- [ ] Add malformed descriptor and short-buffer tests.
- [ ] Compare scalar replay with an HVX implementation.
- [ ] Measure host packing, FastRPC overhead and DSP execution separately.
- [ ] Compare one request per projection with batched requests.
- [ ] Estimate VTCM use for double-buffered tiles.
- [ ] Check mapping limits before testing resident weights.
- [ ] Compare CPU-only and split FFN rows at fixed token counts.
- [ ] Validate output stitching and synchronization at the split.
- [ ] Check mapped buffer lifetime and cleanup on early exit.
- [ ] Test a single layer before expanding offload.
- [ ] Require matched end-to-end logits and a repeatable speedup before enabling hybrid mode.

## Application and release

- [ ] Verify one-shot chat and multi-turn history.
- [ ] Exercise low, medium, high and xhigh reasoning settings.
- [ ] Confirm server attribution on plain and streaming responses.
- [ ] Test a mock weather tool without executing external actions.
- [ ] Validate tool arguments, malformed JSON and tool-result continuation.
- [ ] Compare 512, 2K, 4K and 8K contexts before considering longer runs.
- [ ] Compare FP16 and Q8 KV memory, latency and quality.
- [ ] Check long-context retrieval with a known answer.
- [ ] Verify DFlash 2 draft compatibility before enabling speculation.
- [ ] Record acceptance rate, memory overhead and net decode improvement.
- [ ] Check a clean source build outside the primary workspace.
- [ ] Test interrupted downloads and checksum failures.
- [ ] Build a relocatable ARM64 release with dependency notices.
- [ ] Test the release without access to the build tree.
- [ ] Publish checksums and a reproducible benchmark table.
- [ ] Update the Hugging Face card with verified results.
- [ ] Publish derivative weights only after full validation and license review.
- [ ] Write the morning summary with failures, unknowns and next decisions.
