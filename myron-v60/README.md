# Myron v60 NFC native transport and power lifecycle

The v59 image omitted nxp-nci although the board exposes qcom,sn-nci. NFC startup loops because its device node is absent. Add a freshly built NFC module and a scoped native QTEE hardware ownership query. Retain v59 PCIe/WLAN retry fixes and CDSP diagnostic hold.

Includes CLKREQ routing through the controller-relative TLMM API, per-device initialization and failure cleanup, BOB1 read error handling and balanced wake-IRQ setup. Build 104 signed modules from matching sources; no old NFC binary or secure-world bypass.

The WiFi PF58 wake storm is still unresolved. This build must not be described as a verified standby-power fix. Test NFC node/probe/service registration, suspend and wake stability, and unplugged WiFi-on/off battery statistics after six-image assembly. The build artifact is not directly flashable.
