# v57 validation gates

Local: 91 complete host regression PASS groups including production PDC SPI
and RPMh multi-batch fault injection; the previous RPMh implementation fails
the same runtime assertion. Both changed objects compile for ARM64. All eight
retained merged DTBs describe the same non-secure SPI bank and 24 valid ranges.

CI retains reset/CDSP/SCM/EVA/PM/CNSS fixtures, exact config drift checking,
full kernel/103 module compilation, CRC/signature enforcement and complete
Canoe/CanoeP guest loads. QEMU does not emulate physical sleep/wake hardware.

Kernel: d8475f6bca6e052270b762d5495af7c87f8f0b34
Modules: b5a9a8d928e80eee465d60e28409e87e09bb0c86
No hardware success is claimed before unplugged screen-off testing.
