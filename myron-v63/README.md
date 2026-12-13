# Myron v63 for the OS4.0.6 vendor base

Build the Android 17 test kernel against the paired Myron module sources.
Keep v62 connected standby, gauge refresh, NFC transport and CDSP isolation.
This version addresses UFS device WLUN registration under the new firmware
command line and adds the P11U brightness identification attribute.

The build archive supplies the kernel and 104 signed modules for subsequent
image assembly. Never flash the build archive directly.
