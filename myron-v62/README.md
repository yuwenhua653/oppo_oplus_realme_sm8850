# Myron v62 connected standby

Build the paired v62 kernel and external modules for the existing myron test ROM.
Preserve the v61 CESTA path and CDSP hold. Enable the built-in QUP4 SE2 NFC
transport alongside the existing touch DMA channel. The native MHI host handles
active PCIe wake requests and a software-only release after device failure.
The battery gauge reschedules stale samples when the system resumes.

Keep all 104 signed modules together. Assemble and verify all six matching
images, including DTBO, before testing on hardware.
