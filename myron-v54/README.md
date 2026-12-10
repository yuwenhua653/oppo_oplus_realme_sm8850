# Myron v54 WLAN standby paired build

Retains the v53 kernel and 102-module camera graph. The CNSS change gates
DRV negotiation on an implemented MHI fast-PM backend. It does not hide
suspend errors. KBUILD_BUILD_VERSION is 54. Physical sleep/resume and
firmware acceptance remain unverified.

The signed handoff requires six-image assembly including vendor_boot and
the r5 DTBO; it is not a flash package. The camera still requires EVA/CDSP
work. A final EVA compile qualification runs after exporting the validated
WLAN handoff, does not add EVA to the signed module set, and is allowed to
fail the workflow visibly. Even a compile pass is not a runtime/lifetime
qualification and does not claim camera recovery.
