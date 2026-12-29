#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
sdk=${HEXAGON_SDK_ROOT:-$HOME/Code/qvac-a16/hexagon-sdk}
tools=${HEXAGON_TOOLS_ROOT:-$sdk/tools/HEXAGON_Tools/21.0.04}/Tools
export QEMU_LD_PREFIX=${QEMU_LD_PREFIX:-$HOME/Code/qvac-a16/x86-sysroot}
rpc=${FASTRPC_ROOT:-$HOME/local-ai/qwen4-cpu/accel-research/fastrpc-src}
mkdir -p build
inc=(-Ibuild -I"$sdk/incs" -I"$sdk/incs/stddef")
"$sdk/ipc/fastrpc/qaic/bin/qaic" "${inc[@]}" -o build dsp/pulidsp.idl
hc=("$tools/bin/hexagon-clang" -mcpu=v81 -G0 -O2 "${inc[@]}")
if [[ ${1:-} == sim ]]; then
    "${hc[@]}" -DSIM dsp/test.c -o build/sim
    if [[ -n ${SIM_LIBS:-} ]]; then exec qemu-x86_64-static -E "LD_LIBRARY_PATH=$SIM_LIBS" "$tools/bin/hexagon-sim" -mv81 --simulated_returnval build/sim; fi
    exec "$tools/bin/hexagon-sim" -mv81 --simulated_returnval build/sim
fi
"${hc[@]}" -fpic -shared -Wl,-Bsymbolic -Wl,--no-threads dsp/service.c build/pulidsp_skel.c -o build/libpulidsp_skel.so
cc -O2 -include stdint.h -Duint8=uint8_t -Dint32=int32_t -I"$rpc/inc" "${inc[@]}" dsp/test.c build/pulidsp_stub.c -L"$rpc/src/.libs" -lcdsprpc -o build/device
export LD_LIBRARY_PATH="$rpc/src/.libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export ADSP_LIBRARY_PATH="$PWD/build;$tools/target/hexagon/lib/v81/G0/pic;${ADSP_LIBRARY_PATH:-}"
timeout 20 build/device
