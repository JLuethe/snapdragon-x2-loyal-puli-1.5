# Trit and Spark • overnight engineering checklist

**Current decision — correctness work only.** CPU, DSP and GPU checks are limited to small fixtures. The separate local conversion streams slowly and the custom runtime builds one compiler job at a time. A forced shutdown interrupted the first throughput run. The previous kernel journal recorded display timeouts and a burst of correctable PCIe errors on the NVMe path. Causality is unresolved. No throughput claim is supported. Keep heavy stages off the unattended queue until a supervised smoke test succeeds.

Of the 102 numbered tasks, 40 have completed checks, 8 are underway and 54 remain open. Items 085 and 087 cover template rendering only. See [kernel results and limitations](X2.md).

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
- [ ] 006. **In progress** Check whether PCIe events recur without inference.
- [ ] 007. **In progress** Check for new display timeouts and correlate with idle transitions.
- [x] 008. Review Btrfs errors and NVMe controller resets.
- [x] 009. Distinguish FastRPC failures from GPU and display messages.
- [x] 010. Preserve logs privately and exclude device identifiers from public results.
- [x] 011. Check launcher help and shell syntax without loading weights.
- [x] 012. Audit the Git index for generated SDK files, weights and credentials.
- [x] 013. Verify the MIT code license and upstream model attribution.
- [x] 014. Verify GitHub and Hugging Face links and image rendering.
- [ ] 015. **In progress** Summarize observed hours and missing data in a morning report.

## First supervised session • stability gate

- [ ] 016. Confirm backups and inspect drive health and controller error logs.
- [x] 017. Compare current PCIe link state with the earlier A16 SSD investigation.
- [x] 018. Review the display-driver warning on boot.
- [ ] 019. Compare wall clock and monotonic time before correlating events.
- [ ] 020. **In progress** Recheck model integrity after the forced shutdown.
- [x] 021. Verify available memory and free storage before loading.
- [x] 022. Capture a no-model idle baseline for comparison.
- [ ] 023. Run one 4-thread, 4-token reference completion.
- [ ] 024. Check for new kernel warnings, UI lag and SSD errors immediately.
- [ ] 025. Repeat one small NEON completion only after the first passes.
- [ ] 026. Run a separate fused completion under the same conditions.
- [ ] 027. Verify process teardown and memory recovery after each run.
- [ ] 028. Require stable counters and a responsive desktop before increasing load.

Stop on any new storage errors, controller reset, persistent display lag, failed parity, severe memory pressure or lost power. Save the partial result. Do not automatically retry a hang, reset the DSP or change kernel settings.

## Correctness before speed

- [x] 029. Verify that the dynamic linker selects each requested library.
- [x] 030. Sweep trit boundary bytes 85, 86, 170 and 171.
- [x] 031. Exercise the four packed tail bytes independently.
- [x] 032. Test every gain position and both 128-weight scales.
- [x] 033. Compare all-zero, alternating and saturated signed activations.
- [x] 034. Check every observed projection width against the generic path.
- [ ] 035. Compare first-layer activations before and after rotation.
- [ ] 036. Isolate input scaling from FWHT normalization.
- [x] 037. Compare scalar and fused transforms on impulse vectors.
- [x] 038. Check FP16 inputs still take the upstream path.
- [ ] 039. Expand greedy logit checks to arithmetic, code, prose and Unicode.
- [x] 040. Save first divergent position, maximum error and top-two margin.
- [ ] 041. Compare batched prefill with sequential decoding.
- [ ] 042. Validate cache reuse across independent requests.

## CPU performance matrix

- [ ] 043. Start with a short 12-thread reference run and save the raw sample.
- [ ] 044. Compare reference, NEON and fused at equal prompt and decode lengths.
- [ ] 045. Randomize order across five repetitions.
- [ ] 046. Sweep 4, 6, 8, 10, 12, 14, 16 and 18 threads gradually.
- [ ] 047. Compare performance cores alone with mixed scheduling.
- [ ] 048. Separate prompt processing from generation.
- [ ] 049. Test prompt lengths 32, 128, 512 and 2,048.
- [ ] 050. Compare 32, 128 and 256 generated tokens.
- [ ] 051. Report time to first token and end-to-end latency.
- [ ] 052. Separate cold startup from warm startup without dropping system caches.
- [ ] 053. Measure peak resident memory and page faults.
- [ ] 054. Compare isolated dot-product time with full-model time.
- [ ] 055. Profile gain unpacking and horizontal reductions.
- [ ] 056. Evaluate paired-row reuse of Q8_K activations.
- [ ] 057. Check whether explicit rounding costs more than the fused passes save.
- [ ] 058. Compare medians, spread and temperature drift.
- [ ] 059. Retain the simplest variant that wins repeatably at matched accuracy.

## Quantization and memory

- [x] 060. Count exact bytes by GGUF tensor type.
- [x] 061. Estimate bytes streamed per generated token excluding unused embedding rows.
- [ ] 062. **In progress** Validate two-bit repacking across all 312 tensors in streaming chunks.
- [ ] 063. **In progress** Preserve the gain and scale bytes exactly.
- [x] 064. Compare the 70-byte block with a padded layout.
- [ ] 065. Benchmark unpacking overhead against the larger memory footprint.
- [x] 066. Keep activation quantization fixed during weight comparisons.
- [x] 067. Evaluate Q8_0 activations separately from Q8_K.
- [ ] 068. Compare official Q4_K_M and Q8_0 checkpoints after checking disk space.
- [ ] 069. Measure task quality and logit drift on a common prompt set.

## Hexagon v81 • inspired by HexEngine

- [x] 070. Expand replay fixtures to all observed shapes and layers.
- [x] 071. Apply gains and logarithmic scales on the DSP.
- [ ] 072. Compare final floating-point projections against the CPU reference.
- [x] 073. Add malformed descriptor and short-buffer tests.
- [x] 074. Compare scalar replay with an HVX implementation.
- [ ] 075. Measure host packing, FastRPC overhead and DSP execution separately.
- [ ] 076. Compare one request per projection with batched requests.
- [x] 077. Estimate VTCM use for double-buffered tiles.
- [ ] 078. Check mapping limits before testing resident weights.
- [ ] 079. Compare CPU-only and split FFN rows at fixed token counts.
- [ ] 080. Validate output stitching and synchronization at the split.
- [ ] 081. Check mapped buffer lifetime and cleanup on early exit.
- [ ] 082. Test a single layer before expanding offload.
- [ ] 083. Require matched end-to-end logits and a repeatable speedup before enabling hybrid mode.

## Application and release

- [ ] 084. Verify one-shot chat and multi-turn history.
- [x] 085. Exercise low, medium, high and xhigh reasoning settings.
- [ ] 086. Confirm server attribution on plain and streaming responses.
- [x] 087. Test a mock weather tool without executing external actions.
- [ ] 088. Validate tool arguments, malformed JSON and tool-result continuation.
- [ ] 089. Compare 512, 2K, 4K and 8K contexts before considering longer runs.
- [ ] 090. Compare FP16 and Q8 KV memory, latency and quality.
- [ ] 091. Check long-context retrieval with a known answer.
- [ ] 092. Verify DFlash 2 draft compatibility before enabling speculation.
- [ ] 093. Record acceptance rate, memory overhead and net decode improvement.
- [ ] 094. **In progress** Check a clean source build outside the primary workspace.
- [x] 095. Test interrupted downloads and checksum failures.
- [ ] 096. Build a relocatable ARM64 release with dependency notices.
- [ ] 097. Test the release without access to the build tree.
- [ ] 098. Publish checksums and a reproducible benchmark table.
- [x] 099. Update the Hugging Face card with verified results.
- [ ] 100. Publish derivative weights only after full validation and license review.
- [ ] 101. **In progress** Write the morning summary with failures, unknowns and next decisions.

## Thermal protection

- [x] 102. Validate the temperature decisions at 75°C and 80°C with synthetic inputs. Confirm power saver is active without heating the laptop.
