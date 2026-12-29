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
