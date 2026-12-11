# v56 validation gates

Run the extracted production reset and CDSP hold tests, the existing host
regressions, and EVA/SCM/PM/CNSS fixtures before the full signed build.
Validate config drift exactly, rebuild every module, verify symbols/CRCs and
signatures, and load the entire graph in Canoe/CanoeP guests. QEMU does not
emulate the handset's DSP/power hardware. Physical stability remains unproven.

Local qualification: 91 host regression PASS groups, production reset and
CDSP hold fixtures, EVACC/SCM fixtures, and five AArch64 objects passed.
Kernel pin: 07d85f39e703f56f12661a7478cffeb2f4e98f3c.
Modules pin: b5a9a8d928e80eee465d60e28409e87e09bb0c86.
