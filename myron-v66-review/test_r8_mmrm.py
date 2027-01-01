#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the pinned MMRM level query with separately compiled Canoe drivers."""
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

kernel = Path(sys.argv[1] if len(sys.argv) > 1 else "kernel").resolve()
modules = Path(sys.argv[2] if len(sys.argv) > 2 else "modules").resolve()
test = runpy.run_path(str(kernel / "tools/testing/myron-android/tests/test_eva_voltage.py"))
extract = test["extract"]
src = modules / "qcom/opensource/mmrm-driver/driver/src"
header = (src / "mmrm_clk_rsrc_mgr.h").read_text()
driver = (src / "mmrm_clk_rsrc_mgr_sw.c").read_text()
levels = extract(header, r"^enum mmrm_sw_vdd_levels \{.*?^\};")
levels += extract(header, r"^static int mmrm_sw_vdd_corner\[\] = \{.*?^\};")
query = extract(driver, r"^static int mmrm_sw_get_req_level\(.*?^\}")
guard = extract(driver, r"^\s*if \(rc \|\| req_level >= MMRM_VDD_LEVEL_MAX\) \{.*?goto err_invalid_clk_val;\s*\}")
assert "rc = -EINVAL;" in guard
stubs = r"""
typedef unsigned int u32;
struct mmrm_sw_clk_client_tbl_entry { struct clk *clk; u32 clk_src_id; };
#define d_mpr_h(...) ((void)0)
#define d_mpr_e(...) ((void)0)
/* Each test input is an exact Fmax table rate. No CCF hardware is simulated. */
#define clk_round_rate(clk, hz) (hz)
int qcom_clk_get_voltage(struct clk *, unsigned long);
struct clk_hw *eva_source(void);
"""
main = r"""
static int client(struct mmrm_sw_clk_client_tbl_entry *tbl_entry, unsigned long hz, int expected)
{
    u32 req_level = UINT_MAX;
    int rc = mmrm_sw_get_req_level(tbl_entry, hz, &req_level);
    assert(rc == expected);
    CLIENT_GUARD
    return req_level;
err_invalid_clk_val:
    return rc;
}
int main(void)
{
    struct clk_hw missing = {.name = "eva_cc_mvs0_clk_src"};
    struct clk clk = {eva_source()};
    struct mmrm_sw_clk_client_tbl_entry entry = {&clk, 0x20003};
    int levels[] = {MMRM_VDD_LEVEL_LOW_SVS, MMRM_VDD_LEVEL_LOW_SVS,
                    MMRM_VDD_LEVEL_SVS, MMRM_VDD_LEVEL_SVS_L1, MMRM_VDD_LEVEL_NOM};
    for (unsigned int i = 0; i < ARRAY_SIZE(levels); ++i) {
        unsigned long hz = (350 + 50*i) * 3000000UL;
        assert(client(&entry, hz, LEGACY ? -EOPNOTSUPP : 0) == (LEGACY ? -EINVAL : levels[i]));
    }
    clk.hw = &missing;
    assert(client(&entry, 1050000000UL, -EOPNOTSUPP) == -EINVAL);
    return 0;
}
""".replace("CLIENT_GUARD", guard)


def run(root, legacy):
    path = root / "drivers/clk/qcom"
    with tempfile.TemporaryDirectory() as tmp:
        for kind in ("cam", "eva"):
            source = test["controller"](path, kind, legacy)
            if kind == "cam":
                source = source.removesuffix(test["CHECKS"])
            (Path(tmp) / (kind + ".c")).write_text(source)
        (Path(tmp) / "mmrm.c").write_text(test["STUBS"] + stubs + levels + query + main)
        subprocess.run(["cc", "-std=gnu11", "-Wall", "-Werror", "-fsanitize=undefined",
                        "-fno-sanitize-recover=all", "-iquote", str(root / "include"),
                        "-DBUILD_MODULE=1", "-DCONFIG_SM_EVACC_CANOE=1", f"-DLEGACY={int(legacy)}",
                        "eva.c", "cam.c", "mmrm.c", "-o", "test"], cwd=tmp, check=True)
        subprocess.run(["./test"], cwd=tmp, check=True)
    print("PASS MMRM 0x20003", "baseline 5/5 -95 to -22" if legacy else "5/5 accepted, missing source rejected")


if len(sys.argv) > 3:
    run(Path(sys.argv[3]).resolve(), True)
run(kernel, False)
