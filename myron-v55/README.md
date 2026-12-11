# Myron v55 EVACC, CDSP and suspend diagnostics

The v54 handset reaches Android but may reset after several minutes even
without camera use. Its archived last-kmsg reaches s2idle at about 315 seconds
and stops when consoles are suspended. There is no retained panic or failing
PM callback in that record. The reset cause is not established.

This batch adds the missing Canoe EVACC clock/reset/GDSC provider required by
EVA, including its inverted memory handshake, voltage votes and runtime PM.
It reserves independent early PAS metadata buffers for CDSP image and DTB,
matching the existing ADSP policy, and reports allocation versus secure-call
failures. A missing early reserve is a fallback condition, not a forged success.

Myron's built-in pstore records system PM phase and device callback begin/end
markers directly to ramoops even after console suspension. It neither bypasses
suspend nor keeps display or serial consoles powered. Registration is
transactional, limited to ramoops, and drained before backend removal.
These traces change suspend timing; they are diagnostics, not a power benchmark.

The v54 module source is retained: 101 baseline modules plus camera and EVA,
103 total, built and signed with the same kernel key. EVACC is built in.
Host failure fixtures run before compilation. Full modpost, symbol CRCs,
signatures and Canoe/CanoeP signed guest insertion are release build gates;
the guests also require the EVACC platform driver to be registered. They do
not emulate EVACC registers, DSP firmware, camera or handset suspend.

This output is a build handoff, not a flash package. Assembly must include
boot, vendor_boot, recovery, dtbo, system_dlkm and vendor_dlkm together, using
devicetrees b1df0937d1f22256136ecafbf8646854e713da35, reviewed r5 DTBO and
schedutil DTBs. No raw build output is flashable. Physical preview, CDSP
startup, suspend/resume and automatic-reset regression remain handset gates.
