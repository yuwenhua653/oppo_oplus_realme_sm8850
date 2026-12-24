# Redmi K90 Pro Max (myron) v64

This build targets the Android 17 test ROM using the OS4.0.6 vendor base.
It keeps v63 WLUN registration, the P11U brightness identity, Wi-Fi CESTA,
NFC and the diagnostic CDSP hold. The baseline config and compiler fetch
helpers live under myron-v63. Verify using the revision pinned in the workflow.

The build contains the Image and 105 matching signed modules. It is a build
input, not a flashable ZIP. Package qcom_stats after qcom_aoss. Keep the ROM's
init_boot. Check the boot headers, the recovery module set, both DLKM
filesystems and all eight merged 6.18 trees with the r5 overlay. Do not
inject 6.12 modules, D2 parameters, reset ownership or display overlays.
Check for a single P11U selector when one is present. ABL can supply it at boot.

## Validation

The host suite checks the actual clock release callbacks, UFS retention
mask, IOVA failure handling, three fixed sleep counter offsets and the BQ
worker. The kernel build checks the config delta and both WLUN command
lines. The staged modules must pass the ABI and dependency checks and
load under signature enforcement on Canoe and CanoeP QEMU guests.

On the device, first verify boot, storage, recovery, display, manual
brightness, touch and reconnect. Check the kernel build number and
P11U identity. Test unplugged screen-off for 15 minutes with Wi-Fi off
and again with Wi-Fi associated. Compare the same boot ID, suspend
success/failure counters, AOSS/CX/DDR counts and charge counter before
and after each run. A missing counter is unknown. Do not interpret it
as zero. Confirm Wi-Fi traffic after resume. Preserve pstore on reboot.

The gauge trace logs a jump and the next regular sample. It does not
clamp charge readings. Physical validation and D2 integration are pending.
