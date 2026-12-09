# Myron v50 camera parent fix qualification

Rebuild the exact v48 configuration and all 102 v49 modules with kernel
`70bebd6f137169ee2bd26682311e69da30f12738` and modules
`ebc03b6955a4b0b6184f67c31915c54ba5911e76`.

v49 physical capture failed CPAS bind at the 200 MHz CAMNOC CRM vote. The clock
port omitted CCF parent selection from the firmware LUT. v50 restores that
parent and input-rate propagation before preparation/submission. Host tests
cover the parked XO -> PLL handoff and fail with the previous behavior.

Use the same pinned Android compiler, Rust, bindgen, configuration and full
provider rebuild as v49. Reuse the compiler cache; do not reuse kernel objects
or old signed modules. Run host regressions and signed Canoe/CanoeP QEMU checks.

Fast charging, fingerprint and DT are unchanged. Raw artifacts are not a
flashable package; paired image assembly and verification remain mandatory.
Physical camera recovery is unverified. No phone is flashed by this workflow.
