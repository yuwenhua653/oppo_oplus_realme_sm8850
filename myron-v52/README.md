# Myron v52 standby foundation qualification

Based on the v51 camera kernel and matching f4baa91d129914b7641d6d8bdc09290c310bb1da module tree. The workflow pins kernel 5716a5373be0599fb8b6ce744ce0559285a2fde0. Paired source DT commit: b1df0937d1f22256136ecafbf8646854e713da35.

Changes: release CCF boot references before voltage handoff; freeze MCA GET and notification workers across suspend; add the downstream CPUCP v2 mailbox with shared RX mask isolation; initialize SCMI callback context before channel startup and unwind partial failures; add the native OCP/alarm notifier.

The only enabled configuration additions are QCOM_CPUCP_V2=y and REGULATOR_QTI_OCP_NOTIFIER=y. Rust, CFI, BTF, signatures and all existing v51 providers remain enabled. Rebuild the kernel and all 102 matched external providers, then validate symbol CRCs and signed Canoe/CanoeP guest loads.

Source DT boot arguments must use cpufreq.default_governor=schedutil. Assembly must patch/check every retained merged DTB accordingly; this workflow exports build inputs, not flashable images, and does not rebuild or replace private board DTBs. Do not flash raw artifacts or mix v51 signed modules with v52.

Remaining device dependency blockers, physical CPU frequency policy creation, OCP IRQ operation, screen-off suspend/resume and overnight drain require further validation. This build does not establish that all standby drain is fixed. Native fast charging and fingerprint remain outside the enabled profile.
