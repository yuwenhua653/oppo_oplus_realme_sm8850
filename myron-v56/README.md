# Myron v56 reboot isolation build

This diagnostic build keeps Canoe CDSP offline, including explicit boot
requests, while retaining the registered provider. It includes EVA runtime
reset protection and DSP entry markers from the reviewed kernel branch.

CDSP-dependent camera/compute features are unavailable. This is a controlled
reboot investigation, not a claim that camera or automatic reset is fixed.
ADSP, modem, system suspend and watchdog policies are unchanged.

Build the complete kernel and all 103 matching signed modules. Preserve the
v55 device-tree pin and schedutil bootargs. Outputs require paired six-image
assembly including DTBO, AVB and final module/QEMU checks before flashing.
