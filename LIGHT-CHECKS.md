# Battery-safe validation session · December 29

The full-model suite is prepared and remains unrun in this session. The laptop was on battery. The only timed CPU work used a small synthetic input. No inference process, long benchmark or background queue was started. This report distinguishes the kernel measurements from the earlier [full-model smoke tests](VALIDATION.md).

## Project recovery and storage

A clean shallow clone of the public GitHub project passed Git object integrity and matched the pre-session source tree. Anonymous checks of the [published model](https://huggingface.co/Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF/tree/1fba5f75a3296c63e6a57abbe252b7a3546dd2f7) matched its LFS digest, size, endpoint byte ranges, release manifest and companion files. These checks cover project recovery. There is no verified backup of the whole laptop or untracked home directory. Snapper lists only the root subvolume and home is separate.

The machine had rebooted. The prior boot ended with panel self-refresh entry and video-ready timeouts. That timing alone does not establish why the machine rebooted. At about 55.6–55.8 seconds of kernel uptime the storage root port recorded three correctable physical-layer receiver errors. The endpoint, fatal, nonfatal and Btrfs counters were zero. The three errors remained stable through validation. UDisks reported no NVMe critical warnings, media errors or controller error-log entries. It reported 100% spare, 0% used, 520 power-on hours and 22 lifetime unsafe shutdowns. The sample does not rule out an intermittent link problem.

The guard normally expects zero PCIe errors. A reviewed local record in the ignored build directory may account for pre-existing corrected receiver errors on this boot's root port only. Its boot ID must match. Reject any changed total or receiver count, endpoint error, nonfatal or fatal error, or missing counter. No system counters were reset. Only the two bounded fixture scripts may start on battery, at 60% charge or above, with a 30-second limit. Normal inference requires AC. The monitor, thermal stop at 70°C, power saver, desktop response and memory checks remain in force.

## CPU kernel results

The fixture used 96 deterministic synthetic rows of 6,656 weights, one Q8_K activation vector and five randomized repetitions. Every row matched the original generic implementation. All 2,496 blocks unpacked to identical trits. The 512-point normalized Hadamard outputs matched byte for byte. Values below are nanoseconds per operation from the final mixed-affinity run. Samples were short and sensitive to scheduling.

| Operation | Min | Median | Max |
|---|---:|---:|---:|
| Generic TQ1_G row | 2,693 | 3,301 | 5,107 |
| NEON TQ1_G row | 404 | 482 | 812 |
| NEON Q2_X2 row | 326 | 388 | 615 |
| Separate normalization and transform | 905 | 1,080 | 1,731 |
| Fused transform with explicit rounding | 645 | 718 | 1,223 |
| TQ1_G unpack, 256 weights | 9.15 | 10.96 | 17.27 |
| Q2_X2 unpack, 256 weights | 3.73 | 3.78 | 7.15 |
| Sixteen gain indices and weighted checksum | 7.49 | 9.03 | 13.84 |
| Sixteen horizontal reductions | 3.45 | 4.76 | 6.51 |
| Sixteen dot operations with reductions | 6.82 | 7.39 | 12.90 |

Q2_X2 reads 70 bytes per block versus 58 for TQ1_G, a 20.7% increase. Its isolated unpack median was 65.5% lower. The rounded fused transform's median was 33.6% lower than the separate implementation. These timings include loop and call overhead. The component timings are independent probes and cannot be added to predict total time.

The isolated generic-to-NEON time ratio was 6.84. Earlier four-thread model timings for the three post-prefill choices gave a ratio of 5.95. The NEON-to-Q2_X2 ratios were 1.24 and 1.22 respectively. The kernel and model sessions had different cache, power and scheduling conditions. No launcher defaults changed.

The parallel check distributed only 96 rows across workers. For the 0–17 CPU mask, the five-sample medians after initial worker startup were 310, 318, 420, 425, 551, 532, 600 and 712 µs for 4, 6, 8, 10, 12, 14, 16 and 18 workers. With CPUs 6–17, the higher-frequency set, the 12-worker median was 358 µs versus 551 µs with mixed scheduling. The widest 18-worker range was 575–2,397 µs. This tiny workload is dominated by scheduling. Neither the worker count nor the affinity result should be extrapolated to full-model inference.

The final fixture started at 37.0°C, peaked at 37.8°C and ended at 37.0°C. The highest observed sample across fixture iterations was 38.6°C. [Mixed raw samples](results/fixture-0-17.csv) and [higher-frequency raw samples](results/fixture-6-17.csv) retain measurement order. In each file, ns records contain the operation, repetition and time in nanoseconds. Worker records give the worker count and elapsed microseconds, including the first pool setup sample.

## Official weights and FastRPC lifetime

The [pinned Q4_K_M and Q8_0 checkpoints](https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/tree/1942c4667ec1ac4ba2c64513739f3b99390ab983) occupy 16,935,315,872 and 29,612,982,240 bytes. Free space was 107 GiB. Bounded HTTP range requests read the headers and the first twelve rows of all six layer-zero projection matrices. Dequantizing 608,256 paired weights gave a relative L2 difference of 0.056897 with Q8_0 as the denominator. The Q4_K_M checkpoint stores FFN down in Q6_K and the other five sampled tensors in Q4_K. [Per-matrix results](results/official-rows.txt) measure sampled weight differences. No complete official model was downloaded, hashed or used for inference.

Eight FastRPC host DMA allocations passed lifetime checks. The test verified each descriptor and mapping while live, then confirmed EBADF and ENOMEM after cleanup. Four tests took an early exit. This complements the [DSP cache teardown and injected failure checks](FOLLOWUP.md). No resident full-model mapping was attempted.

## Reproducibility

On the configured A16, run the small checks separately with the thermal monitor active. The official comparison uses network range requests. The host DMA check requires the FastRPC library.

```sh
python tests/thermal_check.py
python tests/guard_check.py
python tests/guard.py tests/fixture.sh
python tests/fixture_report.py build/day
python tests/guard.py tests/mapped.sh
python tests/official.py
python tests/matrix_check.py
python tests/matrix.py
```

The last command **only lists** 14 groups containing 56 invocations. The scheduling checks use mocked processes and verify parsing, matched-prefix KV comparison, cold/warm page checks and stop behavior. No automatic benchmark starts after plugging in. The full suite remains for a separate supervised session.

| Group | Planned measurement |
|---|---|
| startup | Untouched then warm Q2_X2, checked with fincore, no cache eviction |
| reference | Two choices with the 12-thread original reference |
| random | Five randomized rounds across reference, NEON, fused and Q2_X2 |
| threads | Eight worker counts, ascending from 4 to 18 |
| affinity | Five mixed versus higher-frequency pairs at 12 threads |
| prompt-32, prompt-128, prompt-512, prompt-2048 | Exact input token lengths, prefill chunks of at most 128 |
| decode-32, decode-128, decode-256 | Fixed greedy output steps for a common prompt |
| kv | Matched FP16 and Q8_0 cache probes for arithmetic and geography |
| retrieve | Known word near the start of 2,048 tokens, tested with both cache types |

The explicit interface is `python tests/matrix.py --run GROUP`. Run startup first if the model is cold. Use one group at a time. Each invocation has a 300-second ceiling. Logs and JSON lines go under a fresh build directory. Review any failures before resuming. The harness checks exact logit hashes at matched settings and measures KV logit differences only through the first differing token. Retrieval uses a case-insensitive substring check. Do not enable hybrid inference without a repeatable speedup.
