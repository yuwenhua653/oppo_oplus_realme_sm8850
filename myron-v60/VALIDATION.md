# Gates

Run all host driver regressions, including native NFC credential/ABI and lifetime faults, GPIO/CLKREQ initialization failures, BOB1 invalid/empty reads and wake-IRQ retry tests. Compile kernel and all 104 modules with release CFI, BTF, symbol versions and signing. Reject missing nxp_nci in graph staging. Boot Canoe/CanoeP guests and load the complete graph before export. QEMU cannot establish real NFC ownership, radio firmware residency or standby power.
