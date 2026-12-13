# Validation

Run the ARM64 kernel twice with QEMU through device init. Both the default
case and the OS4 firmware command line must register the WLUN driver once.
Check the P11U attribute in the module source and in the staged display
driver. Keep the complete dependency, symbol, WLAN, Canoe and CanoeP tests.

During assembly keep the OS4.0.6 ROM boot metadata and matching init_boot.
Check both DLKM images, recovery module signatures, vendor_boot, r5 DTBO,
and all eight merged device trees. Preserve a matching OS4 rollback set.

On hardware check storage detection, first-stage mounts, recovery,
fastbootd, touch and manual brightness before screen-off testing. Confirm
Wi-Fi remains usable after resume, battery readings refresh and the NFC
adapter probes. Virtual machines do not exercise the physical peripherals.
