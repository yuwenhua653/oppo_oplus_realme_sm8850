# Myron v57 screen-off wake path build

Build kernel d8475f6bca6e052270b762d5495af7c87f8f0b34 and the unchanged
103 matching external modules. Restore the retained Canoe PDC SPI edge/level
bank and stop RPMh sleep/wake flushes at their first error. These source fixes
address confirmed integration/error-handling defects; the cause of the reported
unplugged screen-off reset is not yet proven.

Retain v56 CDSP diagnostic hold and all release config/toolchain/signature
requirements. CDSP-dependent camera features remain unavailable. The same
retained DTBO and eight merged board DTBs apply. Signed outputs still require
six-image assembly, AVB readback and final module/QEMU checks before flashing.
