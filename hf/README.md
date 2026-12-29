---
license: other
license_name: no-anthropic-license-v1.0
license_link: https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/blob/1942c4667ec1ac4ba2c64513739f3b99390ab983/LICENSE-NAL.txt
base_model: LoyalAI/Loyal-Puli-1.5-30B-GGUF
base_model_relation: quantized
pipeline_tag: text-generation
tags:
- gguf
- snapdragon
- experimental
---

# Loyal Puli 1.5 30B • Q2_X2 for ARM64 Linux

![Trit and Spark](Trit-and-Spark.png)

**Based on Loyal Puli 1.5 by [Loyal](https://loyal.ai), repacked to Q2_X2 by JLuethe.**

This experimental GGUF needs the [custom llama.cpp b13449 runtime](https://github.com/JLuethe/snapdragon-x2-loyal-puli-1.5/blob/main/X2.md).
Private tensor type 145 is specific to this build. Stock GGUF applications can reject or misinterpret it.
The 312 ternary matrices use four two-bit planes per 256 weights. Original gains and scales are preserved.
The extra space simplifies unpacking. The model has no additional training or fine-tuning.

## Verification and launch

Use a compatible ARM64 Linux CPU with dot product support. Follow the repository build instructions for
`x2/build.sh`. Set `PULI_HOME` to the directory containing the resulting x2-runtime link.
Place the GGUF and same-stem JSON manifest together there. Verify the downloaded files against
`SHA256SUMS` before use. From the source repository run `./puli --mode x2 --threads 4 --ctx 512 --tokens 96 'What is the capital of France?'`.
The launcher runs CPU inference. The Hexagon and Adreno experiments require separate tools.

## Evaluation and limitations

The local repack matched the original NEON runtime across 13 short prompts and 8,890,112 FP32 logits.
Seven of eight additional continuation probes met strict prefix rules. The Python response included an
extra prompt marker. These small tests do not establish general quality, full-context reliability,
or sustained speed. A prior benchmark froze the development machine. Use short supervised checks.
See [test conditions and limitations](https://github.com/JLuethe/snapdragon-x2-loyal-puli-1.5/blob/main/VALIDATION.md).

## Terms

See [NOTICE](NOTICE), the [Loyal license](LICENSE-NAL.txt), [Apache 2.0](LICENSE) and
[Meta usage policy](USAGE_POLICY.md). Preserve the modified-model credit in user interfaces,
CLI output, API responses and documentation as applicable. The Loyal license restricts use
by Anthropic, integration with Anthropic products and use of the model or its outputs to
improve those products. Review sections 10 and 11 before use. The runtime's MIT license
applies to original project code. This community build has no official endorsement.
