# v59 validation gates

Local: nine targeted host suites pass, including three new production-function
PCIe/CNSS fault-injection suites. Old v58 implementations fail the corresponding
runtime assertions. Tests cover 100 sleep cycles, partial PCI/config/MHI resume,
failed allocation/save/D-state/link operations, cleanup errors, reference counts,
endpoint lists and lock ownership. PCIe and CNSS objects compile for ARM64 with
CFI; CNSS also compiles with CONFIG_NOT_SET_PCI_DSTATE. Both driver patches pass
checkpatch with zero errors and warnings.

CI must still pass the complete host suite, exact config drift check, full kernel
and all 103 modules, symbol CRC/signature graph, and Canoe/CanoeP guest loads.
Mock/QEMU success does not qualify physical PCIe power sequencing, interrupt
wake delivery, firmware recovery or MHI late state transitions. The handset
acceptance gate remains unplugged screen-off for 15 minutes, repeated wake,
unchanged boot ID, continuous uptime and working Wi-Fi traffic.

Kernel: bd2c28dca74ce0bf2add142870e0524b72e99efd
Modules: 78c4c76d7ed496fcc826a13bbc16443b340d88f2
