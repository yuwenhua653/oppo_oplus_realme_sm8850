# Myron v54 camera/DSP and WLAN standby batch

This build includes the paired native EVA memory interface, CDSP deferred
startup, DSP queue ownership/cleanup, NoC zero-ack polling corrections and
the CNSS MHI DRV capability fix. It builds 101 baseline modules plus camera
and msm_eva together, checks symbol CRCs/dependencies and signs all 103 with
the same kernel key. EVA links against the actual securemsm provider.

Host regressions run before graph export. Canoe and CanoeP QEMU guests must
load the signed graph and register EVA with unsafe manual unbind suppressed.
These tests do not emulate camera hardware or prove DSP firmware startup.
Source-level failure fixtures and ARM64 object checks passed locally;
full modpost/signatures and guest insertion are CI gates.

The output is a signed build handoff, not a flash package. Subsequent assembly
must include boot, vendor_boot, recovery, dtbo, system_dlkm and vendor_dlkm,
using devicetrees b1df0937d1f22256136ecafbf8646854e713da35, the reviewed r5
DTBO and schedutil DTBs. No raw build output is flashable. Physical preview,
open/close, CDSP startup and long standby remain handset tests.
