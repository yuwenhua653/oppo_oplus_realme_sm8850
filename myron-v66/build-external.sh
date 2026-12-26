#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/environment.sh"
kb="$base/out/kernel"
modules="$base/modules"
out="$base/out/external"
charge="$out/charging"
test -s "$kb/Module.symvers"
mkdir -p "$out" "$charge"
external() {
    local sub=$1 symbols=$2
    shift 2
    mkdir -p "$out/$sub"
    make -C "$kb" -j"${JOBS:-2}" M="$modules/qcom/opensource/$sub" MO="$out/$sub" \
        MYRON_DESKTOP_TEST=y MYRON_PRIMARY_DISPLAY=y MYRON_KGSL=y \
        KBUILD_EXTRA_SYMBOLS="$symbols" "$@"
}
external mm-drivers/msm_ext_display "" msm_ext_display.ko
external audio-kernel "$out/mm-drivers/msm_ext_display/Module.symvers" modules
external data-kernel/drivers/smem-mailbox "" modules
external wlan/platform "$out/data-kernel/drivers/smem-mailbox/Module.symvers" modules
external bt-kernel "$out/wlan/platform/Module.symvers $out/audio-kernel/Module.symvers" btpower.ko btfmcodec.ko bt_fm_swr.ko
external mm-drivers/hw_fence "" msm_hw_fence.ko
external synx-kernel "$out/mm-drivers/hw_fence/Module.symvers" modules
external mmrm-driver "" msm-mmrm.ko
external securemsm-kernel "" smmu_proxy_dlkm.ko
external camera-kernel "$out/mmrm-driver/Module.symvers $out/securemsm-kernel/Module.symvers $out/synx-kernel/Module.symvers" modules
external mm-drivers/hfi_core "" msm_hfi_core.ko
external mm-drivers/sync_fence "" sync_fence.ko
external display-drivers "$out/mm-drivers/hfi_core/Module.symvers" msm_drm.ko
external graphics-kernel "" msm_kgsl.ko
external dsp-kernel "" frpc-adsprpc.ko
external eva-kernel "$out/synx-kernel/Module.symvers $out/dsp-kernel/Module.symvers $out/mmrm-driver/Module.symvers $out/securemsm-kernel/Module.symvers" modules
external datarmnet-ext/mem "" modules
external dataipa "$out/datarmnet-ext/mem/Module.symvers" gsim.ko ipam.ko
external datarmnet "$out/datarmnet-ext/mem/Module.symvers $out/dataipa/Module.symvers" rmnet_ctl.ko rmnet_core.ko
for driver in shs perf offload; do
    external "datarmnet-ext/$driver" "$out/datarmnet/Module.symvers" RMNET_CORE_INC_DIR="$modules/qcom/opensource/datarmnet/core" modules
done
external wlan/qcacld-3.0 "$out/wlan/platform/Module.symvers $out/dataipa/Module.symvers" modules
mkdir -p "$out/nxp-nfc"
make -C "$kb" -j"${JOBS:-2}" M="$modules/nxp/opensource/driver" MO="$out/nxp-nfc" modules
echo 'PASS fresh NXP NFC driver using native QTEE and TLMM providers'

if [[ "$MYRON_PROFILE" == wired ]]; then
    echo 'PASS full external provider build. Use in-tree native PMIC, gauge and ADC providers.'
    exit 0
fi
mkdir -p "$charge/transport" "$charge/ucsi" "$charge/readonly"
ln -sfn "$base/kernel/drivers/soc/qcom/qti_pmic_glink.c" "$charge/transport/qti_pmic_glink.c"
ln -sfn "$base/kernel/drivers/usb/typec/ucsi/ucsi_qti_glink.c" "$charge/ucsi/ucsi_qti_glink.c"
ln -sfn "$base/kernel/drivers/power/supply/myron_mca_readonly/myron_mca_readonly.c" "$charge/readonly/myron_mca_readonly.c"
printf '%s\n' 'obj-m := qti_pmic_glink.o' 'ccflags-y += -DCONFIG_QTI_PMIC_GLINK_MODULE=1' > "$charge/transport/Makefile"
printf '%s\n' 'obj-m := ucsi_qti_glink.o' 'ccflags-y += -I$(srctree)/drivers/usb/typec/ucsi -DCONFIG_QTI_PMIC_GLINK_MODULE=1' > "$charge/ucsi/Makefile"
printf '%s\n' 'obj-m := myron_mca_readonly.o' 'ccflags-y += -DCONFIG_QTI_PMIC_GLINK_MODULE=1' > "$charge/readonly/Makefile"
make -C "$kb" -j"${JOBS:-2}" M="$charge/transport" modules
make -C "$kb" -j"${JOBS:-2}" M="$charge/ucsi" KBUILD_EXTRA_SYMBOLS="$charge/transport/Module.symvers" modules
make -C "$kb" -j"${JOBS:-2}" M="$charge/readonly" KBUILD_EXTRA_SYMBOLS="$charge/transport/Module.symvers" modules
make -C "$kb" -j"${JOBS:-2}" M="$base/kernel/drivers/iio/adc/myron-adc5" MO="$charge/adc" CONFIG_MYRON_PMIC_ADC5_GEN4=m modules
echo 'PASS fresh v66 external providers including camera and EVA; readonly charge retained'
