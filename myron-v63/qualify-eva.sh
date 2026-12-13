#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/environment.sh"
kb="$base/out/kernel"
out="$base/out/external"
test -s "$kb/Module.symvers"
for dep in synx-kernel dsp-kernel mmrm-driver securemsm-kernel; do
    test -s "$out/$dep/Module.symvers"
done
mkdir -p "$out/eva-kernel"
make -C "$kb" -j"${JOBS:-2}" \
    M="$base/modules/qcom/opensource/eva-kernel" MO="$out/eva-kernel" \
    MYRON_DESKTOP_TEST=y \
    KBUILD_EXTRA_SYMBOLS="$out/synx-kernel/Module.symvers $out/dsp-kernel/Module.symvers $out/mmrm-driver/Module.symvers $out/securemsm-kernel/Module.symvers" \
    modules
test -s "$out/eva-kernel/msm-eva.ko"
test "$(modinfo -F name "$out/eva-kernel/msm-eva.ko")" = msm_eva
test "$(modinfo -F vermagic "$out/eva-kernel/msm-eva.ko")" = "$(modinfo -F vermagic "$base/out/graph/camera.ko")"
echo 'PASS EVA compilation and modpost with matched kernel/providers; unsigned qualification only'
echo 'NOT QUALIFIED: physical CDSP firmware boot, probe, camera preview and standby'
