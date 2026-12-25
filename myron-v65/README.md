# Redmi K90 Pro Max (myron) v65

Compare QRTR registration on the v64 kernel with a 128-entry bound.
The host test checks lookup results, terminators, capacity and reclamation.
A separate ARM64 guest sends QRTR control datagrams through the built kernel.
It requires 128 replies per round, a missing reply at 129 with the matching
capacity error, and recovery after deletion and socket close.

The guest runs against virtual hardware. Its serial trace cannot establish
which services a phone requests. Check the first MYRON65 threshold message,
audio service registration and Android boot completion on the device.

Reuse the v64 module graph, configuration checks, hardware drivers, clock
handoff and CDSP hold. The kernel, module source and tools are pinned
in the workflow. CI exports signed build inputs only. A matching recovery,
boot, device trees and DLKM images must be assembled and checked separately.
