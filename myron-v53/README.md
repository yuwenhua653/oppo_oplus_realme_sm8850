# Myron v53 stable PM qualification

Kernel: 6caad00972f3998dd2c01c8e979ac6e9c2c96289, based on v52 and retaining
v51 camera fixes. Modules: f4baa91d129914b7641d6d8bdc09290c310bb1da.
Source DT: b1df0937d1f22256136ecafbf8646854e713da35.

Selected Android Common 6.18.67 fixes cover ARM64 suspend context, cpufreq
cache ownership, RPMh PM callback teardown and ICC failed-path cleanup.
See kernel/tools/testing/myron-android/v53-standby.md for upstream commits,
applicability and remaining hardware gaps. 89 host checks and four changed
ARM64 objects passed locally; the workflow performs full build qualification.

Configuration is identical to v52: exact v51 baseline plus CPUCP v2 and OCP.
Rust, CFI, BTF and signatures remain enabled. Rebuild all 102 matching module
providers, verify CRCs and perform signed Canoe/CanoeP guest loads.

The v53 workflow runs on the existing standby validation branch to reuse its
pinned compiler cache. Its path filter and concurrency group are separate
from v52, so this update does not cancel or retrigger the v52 run.

Artifacts are non-flashable build inputs. Assembly must update and verify the
schedutil argument in all retained merged DTBs and produce matched boot,
recovery, system_dlkm and vendor_dlkm images. Do not mix signed module sets.
No handset power measurement has been performed. SPSS/video/QUP/statistics
integration remains incomplete; this is not a claim of fixed overnight drain.
