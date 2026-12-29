---
base_model: LoyalAI/Loyal-Puli-1.5-30B-GGUF
tags:
- snapdragon
- arm64
- llama.cpp
- ternary
---
# Loyal Puli 1.5 30B on Snapdragon X2 Elite

![Trit riding a dragon](Trit-and-Spark.png)

Community runtime and benchmark companion for the ASUS Zenbook A16 running ARM64 Linux.
This repository currently hosts documentation and artwork only. CPU logit checks and sampled Hexagon replay passed. Throughput testing is paused following a system freeze. The launcher downloads the original
[7.60 GB TQ1_G GGUF](https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/tree/1942c4667ec1ac4ba2c64513739f3b99390ab983) from LoyalAI.
Use the patched runtime for this format.

[Build, run and reproduce the experiments on GitHub](https://github.com/JLuethe/snapdragon-x2-loyal-puli-1.5).

Powered by Loyal Puli 1.5 by [Loyal](https://loyal.ai).
Read the [NAL terms](https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/blob/main/LICENSE-NAL.txt)
and [base model usage policy](https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/blob/main/USAGE_POLICY.md)
before use. The MIT license on our runtime code does not cover the weights.
Independent community project, unaffiliated with Qualcomm, Meta or Loyal.

## Experimental Q2_X2

Based on Loyal Puli 1.5 by [Loyal](https://loyal.ai), with 256 ternary values repacked into four two-bit planes and the original gains and scales retained. The CPU kernel matched a complete sampled row in each of 312 tensors. Adreno X2-90 and physical Hexagon v81 independently matched 4,992 sums and 312 scaled blocks in standalone tests using synthetic activations. Adreno also matched twelve complete projection rows. A test-only llama.cpp integration sent all six ternary matrices in layer 0 to Hexagon. Layer output and final logits matched CPU-only execution. The hybrid decode step was slower, so regular inference stays on CPU.

Local Q2_X2 CPU generation matched all 8,890,112 NEON logits across thirteen short prompts. Seven of eight additional probes passed the expected prefix check. A Python completion included an extra prompt marker. Chat and streaming passed. The tested DFlash2 assistant accepted zero of fifteen proposals on each target for a short geography prompt and zero of fifteen on a second Q2_X2 counting prompt. [See checksums and test limits](https://github.com/JLuethe/snapdragon-x2-loyal-puli-1.5/blob/main/VALIDATION.md). The custom checkpoint is staged locally for review. No derivative checkpoint is hosted here.

[Read the test methods, limitations and HexEngine review](https://github.com/JLuethe/snapdragon-x2-loyal-puli-1.5/blob/main/X2.md).
