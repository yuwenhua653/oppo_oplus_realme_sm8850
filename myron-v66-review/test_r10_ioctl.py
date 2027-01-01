#!/usr/bin/env python3
"""Check myron-only traces after the r9 coverage test and r10 ioctl patch."""
import hashlib
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

base = Path(sys.argv[1]) / 'qcom/opensource/camera-kernel/drivers'
for rel, expect in {
    'cam_req_mgr/cam_myron_av.h': '20a4155ef71098564368d3586f236e7b97d0e63115a9043caa2924e645c6af30',
    'cam_sensor_module/cam_sensor/cam_sensor_core.c': '3b31e67993e3513e301f17a2a11a6cc7848315af01e32f95e317cfda7b01ad8c',
    'cam_core/cam_node.c': 'aa9456e550604c68f4babd4d443ead0f33b9da6a1e66cc7510d2741d87d3639d',
    'cam_req_mgr/cam_req_mgr_dev.c': '2d95b003c95ef46d8edc4eb6d6ef796e65d8931c7bdd4a8aa7933d3165ff3a62',
}.items():
    assert hashlib.sha256((base / rel).read_bytes()).hexdigest() == expect, rel
header = (base / 'cam_req_mgr/cam_myron_av.h').read_text()
stages = re.findall(r'^\s*CAM_AV_(\w+),$', header, re.M)
assert len(stages) == len(set(stages)) == 47
header = re.sub(r'^#include <linux/(?:bitops|printk)\.h>$', '', header, flags=re.M)
src = (base / 'cam_req_mgr/cam_req_mgr_dev.c').read_text()
wrapper = src[src.index('static long cam_private_ioctl('):src.index('static const struct v4l2_ioctl_ops g_cam_ioctl_ops = {')]
stub = r"""
#include <stdbool.h>
#include <assert.h>
#include <string.h>
#define IS_ENABLED(x) (x)
#define test_bit(bit, p) (__atomic_load_n((p), __ATOMIC_RELAXED) & (1UL << (bit)))
#define test_and_set_bit(bit, p) (__atomic_fetch_or((p), 1UL << (bit), __ATOMIC_RELAXED) & (1UL << (bit)))
#define pr_info(fmt, rc) capture(fmt, rc)
static void capture(const char *fmt, int rc);
unsigned long cam_myron_av_seen[2];
struct file { int opaque; };
struct cam_control { unsigned int op_code; };
enum { VIDIOC_CAM_CONTROL = 100, CAM_REQ_MGR_LINK = 1, CAM_REQ_MGR_LINK_V2,
       CAM_REQ_MGR_FLUSH_REQ, OTHER };
static long result;
static int calls;
static long cam_private_ioctl_impl(struct file *f, void *fh, bool prio, unsigned int cmd, void *arg)
{
    (void)f; (void)fh; (void)prio; (void)cmd; (void)arg;
    calls++;
    return result;
}
"""
checks = r"""
static int events;
static void capture(const char *fmt, int rc)
{
    assert(strstr(fmt, "myron_camera: av stage=") == fmt);
    assert(rc == 0 || rc == result);
    events++;
}
static void run(struct cam_control *ctl, unsigned int cmd, long expect, int event_count)
{
    int count = calls;
    result = expect;
    events = 0;
    assert(cam_private_ioctl(NULL, NULL, true, cmd, ctl) == expect);
    assert(calls == count + 1);
    assert(events == ((CONFIG_TARGET_PRODUCT_MYRON && BITS_PER_LONG == 64) ? event_count : 0));
}
int main(void)
{
    struct cam_control cmd = { CAM_REQ_MGR_LINK };
    run(NULL, VIDIOC_CAM_CONTROL, -22, 0);
    run(&cmd, 0, -22, 0);
    run(&cmd, VIDIOC_CAM_CONTROL, -22, 2);
    run(&cmd, VIDIOC_CAM_CONTROL, -14, 0);
    cmd.op_code = CAM_REQ_MGR_LINK_V2;
    run(&cmd, VIDIOC_CAM_CONTROL, 0, 1);
    run(&cmd, VIDIOC_CAM_CONTROL, 0, 0);
    cmd.op_code = CAM_REQ_MGR_FLUSH_REQ;
    run(&cmd, VIDIOC_CAM_CONTROL, 0, 2);
    run(&cmd, VIDIOC_CAM_CONTROL, -110, 1);
    cmd.op_code = OTHER;
    run(&cmd, VIDIOC_CAM_CONTROL, -22, 0);
    memset(cam_myron_av_seen, 0, sizeof(cam_myron_av_seen));
    events = 0;
    for (int i = 0; i < 2; i++) {
        TEST_STAGES
    }
    assert(events == BITS_PER_LONG_EXPECTED * CONFIG_TARGET_PRODUCT_MYRON);
    return 0;
}
"""
checks = checks.replace('TEST_STAGES', '\n'.join(f'CAM_MYRON_AV({s}, 0);' for s in stages))
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / 'outer.c').write_text(stub + header + wrapper + checks)
    for enabled in (0, 1):
        for bits in (32, 64):
            cmd = shlex.split(os.environ.get('HOSTCC', 'cc'))
            cmd += ['-std=gnu11', '-Wall', '-Wextra', '-Werror', '-O2',
                    '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    f'-DCONFIG_TARGET_PRODUCT_MYRON={enabled}', f'-DBITS_PER_LONG={bits}',
                    f'-DBITS_PER_LONG_EXPECTED={min(bits, len(stages))}', 'outer.c', '-o', 'outer']
            subprocess.run(cmd, cwd=tmp, check=True)
            subprocess.run(['./outer'], cwd=tmp, check=True)
print('PASS myron ioctl dispatch, errno, link/flush event limits, slot-0 camera and copyout patch integrity')
