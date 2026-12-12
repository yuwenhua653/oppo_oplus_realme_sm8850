# Qualification

Run the MHI and QRTR PM tests, the CESTA power and rollback fixtures, the CNSS
capability matrix and the prior driver regressions. Require a real symbol pair
on both sides of the staged MHI/CNSS link. Qualify CRCs, signatures and the
complete graph in both QEMU guests before export.

Physical validation requires an associated WiFi station. Check for the DRV WoW
flag and CNSS handoff, then compare PF58, PCIe aborts, suspends and discharge
over an unplugged interval with continuous boot ID. Confirm traffic after wake.
Neither VM can establish physical paging, wake timing or battery drain.
