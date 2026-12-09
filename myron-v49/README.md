# Myron 6.18 v49 camera qualification build

This job rebuilds the v48 enabled configuration with kernel `2fd996a1cda238ae13d83d4fa5bf03fad3819473`
and modules `ebc03b6955a4b0b6184f67c31915c54ba5911e76`. It retains the independent
gauge and readonly charging stack. Native fast-charge control and mi_fp are not
enabled in this first camera trial. The 101 existing provider names are retained;
`camera` is built as the one additional provider. All objects are freshly built.

The v48 Android Clang and Rust commits, bindgen 0.71.1 and pahole 1.30 are pinned.
Enabled config drift stops the build. Full Image/modules linkage, imported-symbol
CRCs, 75 host groups and two QEMU signed-load checks precede the output artifact.
The QEMU checks qualify module loading, not a physical camera or Android boot.

Artifacts are **build inputs, not flashable images**. The package contains Image,
102 stripped/signed modules, configuration, public certificate and verification
logs. It excludes the private signing key and stock firmware. Assembly must use
the retained v48 boot/recovery/DLKM images, preserve v48 metadata and r5 DTBO,
replace all modules with this same build, and verify final AVB/FEC/readback and
signature enforcement. The current v48 image set is the rollback baseline.

The workflow runs only for pushes to `codex/myron-v49-camera` touching this
recipe, or an explicit dispatch. It uses the existing build repository without
changing the 6.12 jobs. It does not flash devices or publish a release.
