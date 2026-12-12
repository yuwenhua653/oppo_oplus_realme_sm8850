# Qualification

Run the driver regressions before building. Verify the two new I2C options,
the GPI revision and all four MHI wake and suspend symbols. Check module
dependencies, CRCs and signatures in the Canoe and CanoeP guests.

On the phone check Wi-Fi traffic after wake, actual DRV handoff, PF58, PCIe
aborts, screen-off uptime and charge counter changes across one boot.
Check touch, NFC adapter 21 and HAL registration. Verify expired gauge samples
update after wake. The VM only covers module loading and registration.
