#!/usr/bin/env python3
"""Check the camera probes against the pinned Xiaomi driver, then race the header."""
from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

base = Path(sys.argv[1]) / 'qcom/opensource/camera-kernel/drivers'
expected = {
    'crm_open': 1, 'schedule': 3, 'apply': 2, 'isp_start': 2, 'stream_on': 2,
    'sensor_start': 1, 'csid_sof': 1, 'ife_sof': 1, 'done': 1, 'fence': 4,
    'csid_fault': 1, 'ife_fault': 1,
    'link_enter': 2,
    'link': 2,
    'isp_hw_enter': 2,
    'isp_hw': 2,
    'ife_acquire_enter': 3,
    'ife_acquire': 3,
    'isp_config_enter': 1,
    'isp_config': 1,
    'ife_prepare_enter': 1,
    'ife_prepare': 1,
    'icp_acquire_enter': 1,
    'icp_acquire': 1,
    'icp_start_enter': 1,
    'icp_start': 1,
    'icp_config_enter': 1,
    'icp_config': 1,
    'sensor_config_enter': 1,
    'sensor_config': 1,
    'isp_start_enter': 2,
    'sensor_start_enter': 1,
}
# Removing only the instrumentation must reproduce the pinned module sources.
pristine = {
    'cam_core/cam_node.c':
        '7da09428db45f58ebc56126183ef253a93ff89098d5cda3860af87d9e79bf034',
    'cam_req_mgr/cam_req_mgr_dev.c':
        'd83f78cab7032c80659846638b2e0d8fd9370580c94c861957a2f514ed816674',
    'cam_req_mgr/cam_req_mgr_core.c':
        '4ee16cc4f54c1a1cacf07758a8a29ee4578156596a53c78f8ec0f4e1229f40ec',
    'cam_sensor_module/cam_sensor/cam_sensor_core.c':
        '0b7b7f53327c585f36e67c853d5f09e23ec86645160fbd160948e2dfafae84de',
    'cam_isp/isp_hw_mgr/cam_ife_hw_mgr.c':
        '5278507fc79b96554d62725d0b33be35265d7fba2e76945274e159e500271de9',
    'cam_isp/cam_isp_context.c':
        '54e2d7291295ac251560cfb4920cd192de50b461b139819588904052ca32bbf5',
}
markers = Counter()
for path, digest in pristine.items():
    src = (base / path).read_text()
    assert src.count('#include "cam_myron_av.h"') == 1, path
    src = src.replace('#include "cam_myron_av.h"\n', '')
    if path.endswith('/cam_req_mgr_dev.c'):
        assert 'cam_mem_mgr_init();\n\tWRITE_ONCE(cam_myron_av_seen[0], 0UL);\n\tWRITE_ONCE(cam_myron_av_seen[1], 0UL);\n\tCAM_MYRON_AV(crm_open, rc);' in src
        src = src.replace('unsigned long cam_myron_av_seen[2];\n\n', '')
        src = src.replace('\tWRITE_ONCE(cam_myron_av_seen[0], 0UL);\n\tWRITE_ONCE(cam_myron_av_seen[1], 0UL);\n', '')
    if path.endswith('/cam_ife_hw_mgr.c'):
        for stage, handler in [('csid_sof', 'csid_camif_sof'), ('ife_sof', 'hw_sof'),
                               ('csid_fault', 'csid_error'), ('ife_fault', 'hw_err')]:
            assert ('cam_ife_hw_mgr_handle_' + handler + '(ctx, event_info);\n\t\t'
                    'CAM_MYRON_AV(' + stage + ', rc);') in src, stage
    if path.endswith('/cam_node.c'):
        for dev in ('ISP', 'ICP'):
            guard = r'^\tif \(ctx->dev_id == CAM_' + dev + r'\)\n(?=\t\tCAM_MYRON_AV\(' + dev.lower() + '_)'
            src, n = re.subn(guard, '', src, flags=re.M)
            assert n == 6, (path, dev, n)
    if path.endswith('/cam_sensor_core.c'):
        assert ('CAM_MYRON_AV(sensor_config_enter, 0);\n\t\t\trc = cam_sensor_apply_settings(s_ctrl, 0,\n'
                '\t\t\t\tCAM_SENSOR_PACKET_OPCODE_SENSOR_CONFIG);\n\t\t\tCAM_MYRON_AV(sensor_config, rc);') in src
        src = src.replace('\n\n\t\tCAM_MYRON_AV(sensor_start_enter, 0);', '\n\t\tCAM_MYRON_AV(sensor_start_enter, 0);')
    for guard, stage in [('cmd->op_code == CAM_START_DEV', 'sensor_start'),
                         ('status == CAM_SYNC_STATE_SIGNALED_SUCCESS', 'fence'),
                         ('!done->is_early_done', 'done')]:
        if 'CAM_MYRON_AV(' + stage + ', rc);' in src:
            pattern = r'^\t+if \(' + re.escape(guard) + r'\)\n(?=\t+CAM_MYRON_AV\(' + stage + ', rc\\);)'
            src, n = re.subn(pattern, '', src, flags=re.M)
            assert n == 1, (path, stage)
    if path.endswith('/cam_isp_context.c'):
        assert len(re.findall(r'CAM_SYNC_COMMON_EVENT_SUCCESS\);\s+CAM_MYRON_AV\(fence, rc\);', src)) == 3
    assert not re.search(r'CAM_MYRON_AV\(\w+_enter, rc\)', src), path
    pattern = r'^\t+CAM_MYRON_AV\((\w+), (?:rc|0)\);\n'
    markers.update(re.findall(pattern, src, re.M))
    src = re.sub(pattern, '', src, flags=re.M)
    assert hashlib.sha256(src.encode()).hexdigest() == digest, path
assert markers == expected, markers

header = (base / 'cam_req_mgr/cam_myron_av.h').read_text()
assert re.findall(r'^\s*CAM_AV_(\w+),$', header, re.M) == list(expected)
header = re.sub(r'^#include <linux/(?:bitops|printk)\.h>$', '', header, flags=re.M)
mock = r"""
#include <assert.h>
#include <stdbool.h>
#include <pthread.h>
#include <string.h>
#define IS_ENABLED(x) (x)
#define test_bit(bit, p) (__atomic_load_n((p), __ATOMIC_RELAXED) & (1UL << (bit)))
#define test_and_set_bit(bit, p) (__atomic_fetch_or((p), 1UL << (bit), __ATOMIC_RELAXED) & (1UL << (bit)))
#define pr_info(fmt, rc) capture(fmt, rc)
static void capture(const char *fmt, int rc);
unsigned long cam_myron_av_seen[2];
"""
test = r"""
static const char *const labels[] = { LABELS };
#define COUNT (sizeof(labels) / sizeof(*labels))
_Static_assert(COUNT <= 8 * sizeof(unsigned long), "stage overflow");
static unsigned int observed[COUNT][2];
static void capture(const char *fmt, int rc)
{
    unsigned int i;
    for (i = 0; i < COUNT; ++i)
        if (!strcmp(fmt, labels[i]))
            break;
    assert(i < COUNT && (rc == 0 || rc == -22));
    __atomic_fetch_add(&observed[i][!!rc], 1, __ATOMIC_RELAXED);
}
static void *race(void *p)
{
    (void)p;
    for (unsigned int n = 0; n < 1000; ++n) {
        CALLS
    }
    return NULL;
}
int main(void)
{
    pthread_t tasks[8];
    for (unsigned int run = 1; run <= 2; ++run) {
        memset(cam_myron_av_seen, 0, sizeof(cam_myron_av_seen));
        for (unsigned int j = 0; j < 8; ++j)
            assert(!pthread_create(&tasks[j], NULL, race, NULL));
        for (unsigned int j = 0; j < 8; ++j)
            assert(!pthread_join(tasks[j], NULL));
        for (unsigned int k = 0; k < COUNT; ++k)
            for (unsigned int m = 0; m < 2; ++m)
                assert(observed[k][m] == run * CONFIG_TARGET_PRODUCT_MYRON);
    }
    return 0;
}
"""
test = test.replace('LABELS', ','.join('"myron_camera: av stage=' + s + ' rc=%d\\n"' for s in expected))
test = test.replace('CALLS', '\n'.join(f'CAM_MYRON_AV({s}, {rc});' for s in expected for rc in (0, -22, 0, -5)))
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    (path / 'probe.c').write_text(mock + header + test)
    for enabled in (0, 1):
        cmd = shlex.split(os.environ.get('HOSTCC', 'cc'))
        cmd += ['-std=gnu11', '-Wall', '-Wextra', '-Werror', '-pthread', '-O2',
                '-fsanitize=undefined', '-fno-sanitize-recover=all',
                f'-DCONFIG_TARGET_PRODUCT_MYRON={enabled}', 'probe.c', '-o', 'probe']
        subprocess.run(cmd, cwd=tmp, check=True)
        subprocess.run(['./probe'], cwd=tmp, check=True)
print('PASS camera insertion-only diff, callback coverage, concurrent event limits and reset')
