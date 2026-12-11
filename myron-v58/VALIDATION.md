# v58 validation gates

Local targeted fault injection passes: no MMIO with the parent link off,
paired channel lifecycle through 100 cycles and suspend aborts, preparation
failure, every allocation/queue failure position, balanced cleanup and retries.
The old v57 function fails the same powered-off register assertion.
Local ARM64 mhi.o compilation passed with Clang 19 and CFI enabled.
Production driver patch style check: 0 errors, 0 warnings.

CI runs the full existing host suite including qrtr_pm, exact production
configuration checks, pinned Android compilers, full kernel/103 module builds,
CRC/signature enforcement and Canoe/CanoeP guest loads. Existing reset, CDSP,
SCM, EVA, PM-pstore and CNSS regressions remain. QEMU does not emulate physical
PCIe power loss. Handset unplugged suspend/resume remains an open test gate.

Modules: b5a9a8d928e80eee465d60e28409e87e09bb0c86

Kernel: c0cf420719afa5e80429f76287de447ce005d3b0
