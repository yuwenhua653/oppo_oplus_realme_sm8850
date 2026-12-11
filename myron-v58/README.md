# Myron v58 QRTR MHI suspend repair

Build the reviewed v58 kernel and the unchanged 103 matching external modules.
The v57 reboot capture stops in QRTR late suspend after CNSS has taken PCIe
down. Replace its register-based MHI state decision with the cached MHI state;
pair channel restoration with actual teardown, and clean up failed receive
buffer population. See kernel tools/testing/myron-android/v58-qrtr-suspend.md.

Keep the v57 release configuration, CDSP diagnostic hold, compiler pins,
signatures, DTBO and eight merged board DTBs. Physical unplugged sleep/wake
success is not yet established. Signed outputs require six-image assembly,
AVB readback and final module/QEMU checks before flashing.

Kernel: c0cf420719afa5e80429f76287de447ce005d3b0
