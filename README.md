# Loyal Puli 1.5 on Snapdragon X2 Elite

![Trit riding a crimson dragon](assets/Trit-Snapdragon.png)

Run Loyal's 30B ternary model on ARM64 Linux using its original 7.60 GB TQ1_G checkpoint.
This community project targets the ASUS Zenbook A16. The first experiment replaces the
generic CPU dot product with ARM NEON SDOT while keeping Q8_K activations and the original
per-group gains and scales.

[Hugging Face project](https://huggingface.co/Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF) ·
[Publisher's files](https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF) ·
[Previous Loyal 6GB experiments](https://github.com/JLuethe/snapdragon-x2-loyal-6gb)

## Terms

Powered by Loyal Puli 1.5 by [Loyal](https://loyal.ai).
Original project code is MIT licensed. The model is downloaded separately and is subject to
[Loyal's NAL](https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/blob/main/LICENSE-NAL.txt),
including attribution and Anthropic restrictions, and the
[base model terms](https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/blob/main/LICENSE).
See the [usage policy](https://huggingface.co/LoyalAI/Loyal-Puli-1.5-30B-GGUF/blob/main/USAGE_POLICY.md).
This project is independent of Qualcomm, Meta and Loyal.
