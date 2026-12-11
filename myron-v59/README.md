# Myron v59 PCIe and WLAN PM retry repair

Kernel: bd2c28dca74ce0bf2add142870e0524b72e99efd
Modules: 78c4c76d7ed496fcc826a13bbc16443b340d88f2

Retain v58 QRTR powered-off-bus protection. Repair PCIe failed genpd references,
PHY rollback errors, client resume ownership, CNSS partial bus-resume retries,
saved-config lifetime, D-state errors and suspend unwind. The kernel audit is
at tools/testing/myron-android/v59-suspend-resume-audit.md.

New production-function regressions join the existing full suite. Keep the
pinned Android compilers, exact production config, signatures and 103-module
Canoe/CanoeP qualification. No DTB/DTBO or release-config change. CDSP diagnostic
hold remains active; camera and physical unplugged sleep/wake are unqualified.
Build output requires matched six-image assembly and final-image validation.
