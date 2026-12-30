# Trit and Spark • overnight engineering checklist

**91 of 102 numbered tasks complete.** Of the 11 still open, six have partial evidence. See [the December 29 report](VALIDATION.md) for checksums, observations and the unresolved crash. The earlier 12 unnumbered checks are separate.

See [the follow-up report](FOLLOWUP.md) for the display timing comparison and the session-owned DSP cache. See [the light checks and full-suite plan](LIGHT-CHECKS.md). Task 016 covers remote project recovery, with no whole-machine backup verified. Tasks 054–055, 057–058 and 065 use isolated kernel timings and prior short model samples. Task 068 uses paired official weight samples. Task 081 covers FastRPC host allocations and DSP session cleanup. Full-model scheduling checks 043 and 045–047 remain open despite the successful small fixtures. Keep sustained performance work paused. Checks 044, 048, 051 and 053 use short correctness runs only. Checks 072, 076, 079 and 080 cover a single traced token and a sample of twelve FFN rows. Check 056 covers correctness only. Check 069 compares original NEON and Q2_X2. Check 082 covers a hybrid layer with all six ternary projections on DSP. Check 092 tested a single Stock 309 draft. Check 093 measures server peak memory on a short counting prompt. Check 078 identifies an address-space ceiling. Check 098 publishes the short validation table only. Check 089 covers configured capacity with a short prompt. Checks 085 and 087 cover template rendering.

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

## Low-impact checks

- [x] 001. Preserve the prior boot ID and the incident timeline locally.
- [x] 002. Record root-port and NVMe endpoint error counters separately.
- [x] 003. Track corrected, nonfatal and fatal errors independently.
- [x] 004. Sample available memory, swap, CPU temperature and power state.
- [x] 005. Detect gaps caused by sleep, shutdown or clock changes.
- [x] 006. Check whether PCIe events recur without inference.
- [x] 007. Check for new display timeouts and correlate with idle transitions.
- [x] 008. Review Btrfs errors and NVMe controller resets.
- [x] 009. Distinguish FastRPC failures from GPU and display messages.
- [x] 010. Preserve logs privately and exclude device identifiers from public results.
- [x] 011. Check launcher help and shell syntax without loading weights.
- [x] 012. Audit the Git index for generated SDK files, weights and credentials.
- [x] 013. Verify the MIT code license and upstream model attribution.
- [x] 014. Verify GitHub and Hugging Face links and image rendering.
- [x] 015. Summarize observed hours and missing data in a morning report.

## First supervised session • stability gate

- [x] 016. Confirm backups and inspect drive health and controller error logs.
- [x] 017. Compare current PCIe link state with the earlier A16 SSD investigation.
- [x] 018. Review the display-driver warning on boot.
- [x] 019. Compare wall clock and monotonic time before correlating events.
- [x] 020. Recheck model integrity after the forced shutdown.
- [x] 021. Verify available memory and free storage before loading.
- [x] 022. Capture a no-model idle baseline for comparison.
- [x] 023. Run one 4-thread, 4-token reference completion.
- [x] 024. Check for new kernel warnings, UI lag and SSD errors immediately.
- [x] 025. Repeat one small NEON completion only after the first passes.
- [x] 026. Run a separate fused completion under the same conditions.
- [x] 027. Verify process teardown and memory recovery after each run.
- [x] 028. Require stable counters and a responsive desktop before increasing load.

Stop on any new storage errors, controller reset, persistent display lag, failed parity, severe memory pressure or lost power. Save the partial result. Do not automatically retry a hang, reset the DSP or change kernel settings.

## Correctness before speed

- [x] 029. Verify that the dynamic linker selects each requested library.
- [x] 030. Sweep trit boundary bytes 85, 86, 170 and 171.
- [x] 031. Exercise the four packed tail bytes independently.
- [x] 032. Test every gain position and both 128-weight scales.
- [x] 033. Compare all-zero, alternating and saturated signed activations.
- [x] 034. Check every observed projection width against the generic path.
- [x] 035. Compare first-layer activations before and after rotation.
- [x] 036. Isolate input scaling from FWHT normalization.
- [x] 037. Compare scalar and fused transforms on impulse vectors.
- [x] 038. Check FP16 inputs still take the upstream path.
- [x] 039. Expand greedy logit checks to arithmetic, code, prose and Unicode.
- [x] 040. Save first divergent position, maximum error and top-two margin.
- [x] 041. Compare batched prefill with sequential decoding.
- [x] 042. Validate cache reuse across independent requests.

## CPU performance matrix

- [ ] 043. **Partial** Start with a short 12-thread reference run and save the raw sample.
- [x] 044. Compare reference, NEON and fused at equal prompt and decode lengths.
- [ ] 045. **Partial** Randomize order across five repetitions.
- [ ] 046. **Partial** Sweep 4, 6, 8, 10, 12, 14, 16 and 18 threads gradually.
- [ ] 047. **Partial** Compare performance cores alone with mixed scheduling.
- [x] 048. Separate prompt processing from generation.
- [ ] 049. Test prompt lengths 32, 128, 512 and 2,048.
- [ ] 050. Compare 32, 128 and 256 generated tokens.
- [x] 051. Report time to first token and end-to-end latency.
- [ ] 052. Separate cold startup from warm startup without dropping system caches.
- [x] 053. Measure peak resident memory and page faults.
- [x] 054. Compare isolated dot-product time with full-model time.
- [x] 055. Profile gain unpacking and horizontal reductions.
- [x] 056. Evaluate paired-row reuse of Q8_K activations.
- [x] 057. Check whether explicit rounding costs more than the fused passes save.
- [x] 058. Compare medians, spread and temperature drift.
- [ ] 059. Retain the simplest variant that wins repeatably at matched accuracy.

## Quantization and memory

- [x] 060. Count exact bytes by GGUF tensor type.
- [x] 061. Estimate bytes streamed per generated token excluding unused embedding rows.
- [x] 062. Validate two-bit repacking across all 312 tensors in streaming chunks.
- [x] 063. Preserve the gain and scale bytes exactly.
- [x] 064. Compare the 70-byte block with a padded layout.
- [x] 065. Benchmark unpacking overhead against the larger memory footprint.
- [x] 066. Keep activation quantization fixed during weight comparisons.
- [x] 067. Evaluate Q8_0 activations separately from Q8_K.
- [x] 068. Compare official Q4_K_M and Q8_0 checkpoints after checking disk space.
- [x] 069. Measure task quality and logit drift on a common prompt set.

## Hexagon v81 • inspired by HexEngine

- [x] 070. Expand replay fixtures to all observed shapes and layers.
- [x] 071. Apply gains and logarithmic scales on the DSP.
- [x] 072. Compare final floating-point projections against the CPU reference.
- [x] 073. Add malformed descriptor and short-buffer tests.
- [x] 074. Compare scalar replay with an HVX implementation.
- [x] 075. Measure host packing, FastRPC overhead and DSP execution separately.
- [x] 076. Compare one request per projection with batched requests.
- [x] 077. Estimate VTCM use for double-buffered tiles.
- [x] 078. Check mapping limits before testing resident weights.
- [x] 079. Compare CPU-only and split FFN rows at fixed token counts.
- [x] 080. Validate output stitching and synchronization at the split.
- [x] 081. Check mapped buffer lifetime and cleanup on early exit.
- [x] 082. Test a single layer before expanding offload.
- [ ] 083. **Partial** Require matched end-to-end logits and a repeatable speedup before enabling hybrid mode.

## Application and release

- [x] 084. Verify one-shot chat and multi-turn history.
- [x] 085. Exercise low, medium, high and xhigh reasoning settings.
- [x] 086. Confirm server attribution on plain and streaming responses.
- [x] 087. Test a mock weather tool without executing external actions.
- [x] 088. Validate tool arguments, malformed JSON and tool-result continuation.
- [x] 089. Compare 512, 2K, 4K and 8K contexts before considering longer runs.
- [ ] 090. **Partial** Compare FP16 and Q8 KV memory, latency and quality.
- [ ] 091. Check long-context retrieval with a known answer.
- [x] 092. Verify DFlash 2 draft compatibility before enabling speculation.
- [x] 093. Record acceptance rate, memory overhead and net decode improvement.
- [x] 094. Check a clean source build outside the primary workspace.
- [x] 095. Test interrupted downloads and checksum failures.
- [x] 096. Build a relocatable ARM64 release with dependency notices.
- [x] 097. Test the release without access to the build tree.
- [x] 098. Publish checksums and a reproducible benchmark table.
- [x] 099. Update the Hugging Face card with verified results.
- [x] 100. Publish derivative weights only after full validation and license review.
- [x] 101. Write the morning summary with failures, unknowns and next decisions.

## Thermal protection

- [x] 102. Validate the temperature decisions at 75°C and 80°C with synthetic inputs. Confirm power saver is active without heating the laptop.
