# Loyal Puli 1.5 on Snapdragon X2 Elite

[![Trit rides Spark above a whiteboard showing the Q2_X2 repack, ARM NEON validation, Adreno layer 0 replay and Hexagon weight reuse](assets/Trit-and-Spark.png?v=2b9d8fb)](assets/Trit-and-Spark.png?v=2b9d8fb)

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

## Download the Q2_X2 release

**Based on Loyal Puli 1.5 by [Loyal](https://loyal.ai), repacked to Q2_X2 by JLuethe.**
[Hugging Face release](https://huggingface.co/Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF/tree/1fba5f75a3296c63e6a57abbe252b7a3546dd2f7) ·
[Model file](https://huggingface.co/Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF/resolve/1fba5f75a3296c63e6a57abbe252b7a3546dd2f7/Loyal-Puli-1.5-30B-Q2_X2.gguf) ·
[Manifest](https://huggingface.co/Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF/resolve/1fba5f75a3296c63e6a57abbe252b7a3546dd2f7/Loyal-Puli-1.5-30B-Q2_X2.json)

The published file is 8,774,824,672 bytes. It needs this project's [custom ARM64 llama.cpp build](X2.md).
It uses private GGUF type 145. Standard llama.cpp builds may reject or misinterpret it.
Use a fresh directory so an earlier local conversion and its manifest remain paired.

```sh
export PULI_HOME="$HOME/local-ai/puli-release"
mkdir -p "$PULI_HOME"
x2/build.sh
(
    cd "$PULI_HOME" || exit 1
    set -e
    base=https://huggingface.co/Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF/resolve/1fba5f75a3296c63e6a57abbe252b7a3546dd2f7
    for file in LICENSE LICENSE-NAL.txt USAGE_POLICY.md NOTICE README.md SHA256SUMS Loyal-Puli-1.5-30B-Q2_X2.json Loyal-Puli-1.5-30B-Q2_X2.gguf; do
        curl -fL --retry 3 -C - "$base/$file" -o "$file"
    done
    sha256sum -c SHA256SUMS
)
```

After all files verify, run `./puli --mode x2 --threads 4 --ctx 512 --tokens 96 'What is the capital of France?'` in the same shell.
The runtime defaults to CPU. Keep tests supervised.

## Q2_X2 kernel results

[See the layout, validation and build steps](X2.md). The new ARM64 CPU type matched all 312 sampled projection rows. Adreno X2-90 and Hexagon v81 each reproduced 4,992 integer sums and 312 scaled blocks. These are small correctness tests. The Adreno replay runs independently. The Hexagon integration is limited to a test executable.

[Read the light CPU checks, official weight comparison and full-suite plan](LIGHT-CHECKS.md).

## Experimental status

**Throughput testing is paused after a system freeze during the first benchmark.**
The interrupted run yielded no usable throughput result. The previous boot logged PCIe storage errors and display timeouts.
The cause is unresolved. Review [the stability checklist](OVERNIGHT.md) before testing.

The CPU reference, NEON and fused variants produced identical logits across 16 greedy
steps for one prompt, “The capital of Australia is”. The fused path combines normalization
and the first two FWHT stages. The dot kernel matched 1,024 synthetic comparisons.
The v81 simulator and physical CDSP each matched 1,024 integer sums from 64 real
blocks with synthetic signed activations. This checks decoding before gain application.
The local Q2_X2 conversion matched NEON on 8,890,112 logits across thirteen short prompts.
Live chat, streaming and prompt reuse passed. Adreno matched 61,440 rows across all six ternary matrices in layer 0.
Hexagon computed all six ternary projections in layer 0 and matched the CPU layer output and logits.
The hybrid step was slower. DFlash2 accepted zero of fifteen proposals on a short test for each target. Full DSP inference and sustained speed remain open.
[Read the validation report and checksums](VALIDATION.md).

The [follow-up report](FOLLOWUP.md) covers persistent weights on physical Hexagon,
matrix replay on Adreno, and a greedy Puli decoder that uses recent tokens to
propose continuations. The second Hexagon step reused 131,389,440 bytes of weights.
The normal server stays on CPU. The speculative decoder is a standalone experiment.

## Source build

On ARM64 Linux with dot product support, use GCC 16, CMake, Make, Git, Bash,
Python 3, curl, tar, coreutils and util-linux. Allow at least 12 GB of free space.
The build uses native CPU features. Files go under ~/local-ai/puli-x2.
Start with a supervised short test on a stable machine.

```sh
JOBS=1 ./setup.sh
./puli --threads 4 --mode reference --ctx 512 --tokens 96 'What is the capital of Australia?'
```

Run ./puli --help for mode, context and reasoning options. The optional --serve mode
binds localhost on port 8080. The chat endpoint /v1/chat/completions carries the
X-Model-Credit header with “Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai)”.
Tools are declared by the client. No external tools are executed by the launcher.

## Validation

After setup, run tests/parity.sh to compare logits. Use python tests/blocks.py
~/local-ai/puli-x2/model.gguf to prepare replay fixtures. With Qualcomm's SDK,
set HEXAGON_SDK_ROOT, HEXAGON_TOOLS_ROOT and FASTRPC_ROOT to your local installations.
Use dsp/run.sh sim for simulation and dsp/run.sh for physical replay. On ARM with
x86 tools, configure QEMU_LD_PREFIX and SIM_LIBS for the simulator dependencies.
The launcher defaults to the original file. The optional x2 mode requires a local conversion.

[HexEngine](https://github.com/JLuethe/hexengine) inspired the plan for batched RPC
and split projections. [HexEngine Lab](https://github.com/JLuethe/snapdragon-x2-hexengine-lab)
informed replay validation. Meet [Spark](assets/Spark.png) and [Trit](assets/Trit.png).
