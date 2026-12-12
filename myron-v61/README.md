# Myron v61 WiFi standby

Keep the v60 release configuration, 104-module inventory and NFC changes.
Enable host-only M3 for Peach on CESTA-capable Canoe/CanoeP boards.
Retain normal M3 for unsupported hardware and keep CDSP diagnostic hold.
No WiFi event masks, recovery policy, wake IRQs or firmware files change.

The handoff archive must be assembled into six matched images including DTBO.
The kernel and modules from earlier builds have different signing keys.
