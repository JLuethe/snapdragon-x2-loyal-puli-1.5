#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sdk=${HEXAGON_SDK_ROOT:-$HOME/Code/qvac-a16/hexagon-sdk}
tools=${HEXAGON_TOOLS_ROOT:-$sdk/tools/HEXAGON_Tools/21.0.04}/Tools
export QEMU_LD_PREFIX=${QEMU_LD_PREFIX:-$HOME/Code/qvac-a16/x86-sysroot}
rpc=${FASTRPC_ROOT:-$HOME/local-ai/qwen4-cpu/accel-research/fastrpc-src}
out="$PWD/build/x2hex"
mkdir -p "$out"
q=$sdk/rtos/qurt/computev81/include
inc=(-I"$out" -Ibuild -I"$sdk/incs" -I"$sdk/incs/stddef")
hc=("$tools/bin/hexagon-clang" -mcpu=v81 -G0 -O2 "${inc[@]}")
sed -n 's/^static const float scales\[\]/const float scale_table[256]/p' build/x2fixture.h > "$out/scales.c"
"${hc[@]}" -fPIC -ffp-contract=off -mhvx=v81 -mhvx-length=128B -c x2/hvx.c -o "$out/hvx.o"
if [[ ${1:-sim} == sim ]]; then
    "${hc[@]}" -DSIM x2/replay.c "$out/hvx.o" "$out/scales.c" -o "$out/sim"
    if [[ -n ${SIM_LIBS:-} ]]; then exec qemu-x86_64-static -E "LD_LIBRARY_PATH=$SIM_LIBS" "$tools/bin/hexagon-sim" -mv81 --simulated_returnval "$out/sim"; fi
    exec "$tools/bin/hexagon-sim" -mv81 --simulated_returnval "$out/sim"
fi
[[ $1 == device ]]
"$sdk/ipc/fastrpc/qaic/bin/qaic" "${inc[@]}" -o "$out" x2/pulidsp.idl
"${hc[@]}" -I"$q" -I"$q/qurt" -I"$q/posix" -fPIC -shared -Wl,-Bsymbolic -Wl,--no-threads x2/service.c "$out/scales.c" "$out/hvx.o" "$out/pulidsp_skel.c" -o "$out/libpulidsp_skel.so"
cc -O1 -include stdint.h -Duint8=uint8_t -Dint32=int32_t -Duint32=uint32_t -I"$rpc/inc" "${inc[@]}" x2/replay.c "$out/pulidsp_stub.c" -L"$rpc/src/.libs" -lcdsprpc -o "$out/device"
export LD_LIBRARY_PATH="$rpc/src/.libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export ADSP_LIBRARY_PATH="$out;$tools/target/hexagon/lib/v81/G0/pic;${ADSP_LIBRARY_PATH:-}"
timeout 15 "$out/device"
