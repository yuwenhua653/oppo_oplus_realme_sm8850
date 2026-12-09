# Myron v50 camera parent fix qualification

Rebuild the exact v48 configuration and all 102 v49 modules with kernel
`5c333842784d5895fce8701a335744176e2e3f70` and modules
`f4baa91d129914b7641d6d8bdc09290c310bb1da`.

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

Follow-up revision: adapt camera DMA-domain SMMU notifications for 6.18 with
atomic fault snapshots, deferred queue draining and master-component start/stop
ownership. The first v50 run failed on HTTP 503 before compilation; downloads
now retry transient failures in isolated staging directories, and publish only
complete compiler trees. Regression coverage includes HTTP and corrupt-stream
failures without requiring an external download.
