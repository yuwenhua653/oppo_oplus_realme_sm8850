Install this ZIP from KernelSU Next Manager, then reboot into Android.
Requires ro.product.device=myron and 6.12.118-gb5ed8bcc4a5a-yuzuli.
Keep the existing myron_thermal_vendor_check configuration module enabled.

Read /data/adb/modules/myron_thermal_modules_b5ed8bcc/load.log after boot.
Run /data/adb/modules/myron_thermal_vendor_check/verify.sh again as root.
Successful module loading alone does not establish working thermal control.

This package adds six omitted modules using standard insmod, without forcing
version/signature checks or replacing partitions. Dependencies supplied by
the ROM must already be loaded. Disable this module in KernelSU and reboot
to revert. No temperature thresholds or readings are overridden.

The newer PMIC LITE driver support and ROM BCL property label repair are
outside this package. They still require the matching kernel/ROM update.
