# Myron v51 camera preview qualification

Rebuild the exact v48 configuration and all 102 matched camera/hardware
providers with kernel `63d9dd3bd7cb225f7b04f106b3f114b6aa91708b`
and modules `f4baa91d129914b7641d6d8bdc09290c310bb1da`.

The v50 handset now enumerates five camera devices and acquires its main
sensor. Preview fails at IFE2's RSC start (ENODEV), with repeated Lucid PLL
latch errors and later CESTA channel errors. v51 aligns the verified Canoe
hardware-channel layout with native RSC handling and skips Lucid/Taycan's
impossible latch ACK only in RESET. Per-channel TCS capacity, full bank bounds, real timeouts, live PLL
ACK/lock errors and original Trion behavior remain enforced.

Use the same pinned Android compiler, Rust, bindgen and enabled configuration
as v50. Reuse only compiler caches, not kernel objects or signed modules.
Run driver regressions, complete CRC/dependency checks and signed Canoe and
Canoep guest loads. Raw build outputs need matched image assembly/readback
and final-image checks before a manual handset test.

This profile retains v48 readonly charging and does not enable native fast
charging or fingerprint. DT is unchanged. No phone is flashed automatically,
and successful build/guest loading does not establish physical preview.
