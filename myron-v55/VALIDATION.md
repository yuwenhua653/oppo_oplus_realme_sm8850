# v55 local qualification

Kernel: 489245d009d81aac5676c9b1b1cefbbbe18bd364.
Module source: b5a9a8d928e80eee465d60e28409e87e09bb0c86.

Passed before dispatch:

- 89 existing kernel/module host checks and 21 EVA lifecycle/memory groups.
- EVACC handshake/runtime-PM, SCM four-slot ownership and persistent PM trace failure fixtures.
- ARM64 EVACC, SCM and pstore objects, plus the guest init executable, with Clang 19.
- 103-module dependency fixture, missing-provider negative controls, configuration guard, toolchain retry tests and workflow/Python syntax.
- Source checkpatch: zero errors; two advisory binding split warnings.

Local object configuration disables Rust, BTF, MODVERSIONS and automatic signing; the release workflow retains all of them with pinned Android tools. These local results are not a full release build or handset qualification.

The repository-wide fork Actions disablement prevented the initial v55 push from creating a run. Actions have been re-enabled; this reviewed validation record triggers the unchanged, pinned v55 recipe.

The automatic-reset cause remains unconfirmed. The new PM records preserve phase/device boundaries beyond console suspension. Assembly must wait for successful release CI and include all six matched images, including DTBO.
