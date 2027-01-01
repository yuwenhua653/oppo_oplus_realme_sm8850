#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise FastRPC import and the matched Canoe host ownership checks."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile

modules = Path('modules')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--kernel', type=Path, default=modules.parent / 'kernel')
kernel = parser.parse_args().kernel
source = (modules / 'qcom/opensource/dsp-kernel/dsp/fastrpc.c').read_text()
heaps = kernel / 'drivers/dma-buf/heaps'
wrap = (heaps / 'canoe_camera_heap.c').read_text()
system = (heaps / 'system_heap.c').read_text()
api = (kernel / 'include/linux/firmware/qcom/camera-dmabuf.h').read_text()


def extract(text, expr):
    return re.search('^' + expr, text, re.S | re.M)[0]


actual = '\n'.join([
    extract(api, r'enum qcom_camera_heap_op \{.*?};'),
    extract(api, r'typedef int \(\*qcom_camera_heap_fn\).*?;'),
    extract(wrap, r'struct canoe_heap_buffer \{.*?^};'),
    extract(wrap, r'bool qcom_camera_heap_host_buffer\(.*?^}'),
    extract(wrap, r'int qcom_camera_heap_transaction\(.*?^}'),
    extract(system, r'bool dma_heap_is_system_buffer\(.*?^}'),
    extract(source, r'static int get_buffer_attr\(.*?^}'),
    extract(source, r'static int set_buffer_secure_type\(.*?^}'),
])

fixture = r"""
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <limits.h>
#include <string.h>
#define CONFIG_QCOM_CANOE_SMCINVOKE 1
#define IS_ENABLED(v) (v)
#define dev_err(dev, ...) ((void)(dev))
struct mutex { bool taken; };
static void mutex_lock(struct mutex *m) { assert(!m->taken); m->taken = true; }
static void mutex_unlock(struct mutex *m) { assert(m->taken); m->taken = false; }
struct device { int unused; };
struct dma_buf { int *ops; const char *exp_name; void *priv; };
static int fastrpc_dma_buf_ops, system_heap_buf_ops, canoe_ops, other;
#define FASTRPC_NSP 1
struct domain { int type; };
struct channel { struct device *dev; struct domain *domain; };
struct user { struct channel *cctx; };
#define FASTRPC_ATTR_SECUREMAP 1
#define FASTRPC_ATTR_NOMAP 16
#define FASTRPC_MAP_FD_NOMAP 16
struct fastrpc_map { struct user *fl; struct dma_buf *buf; int fd, secure, attr, flags; };
static struct { bool is_trusted_vm; } g_frpc;
/* DRIVER */
static void check(int *ops, const char *name, void *priv, bool ok)
{
    struct dma_buf buf = { ops, name, priv };
    struct domain dom = { FASTRPC_NSP };
    struct channel ch = { NULL, &dom };
    struct user u = { &ch };
    struct fastrpc_map map = { &u, &buf, -1, -1, 0, 0 };
    bool exclusive = !ok;
    assert(get_buffer_attr(&buf, &exclusive) == (ok ? 0 : -EOPNOTSUPP));
    assert(exclusive == ok);
    assert(set_buffer_secure_type(&map) == (ok ? 0 : -EBADFD));
    assert(map.secure == (ok ? 0 : -1));
}
int main(void)
{
    struct dma_buf loan = { 0 };
    struct canoe_heap_buffer b = { 0 };
    struct dma_buf buf = { &canoe_ops, "qcom,system", &b };
    check(&system_heap_buf_ops, "system", NULL, true);
    check(&system_heap_buf_ops, "system-uncached", NULL, true);
    check(&fastrpc_dma_buf_ops, NULL, NULL, true);
    check(&other, NULL, NULL, false);
    check(&other, "qcom,system", NULL, false);
    check(&canoe_ops, "qcom,display", &b, false);
    check(&canoe_ops, "qcom,qseecom", &b, false);
    assert(!b.host_used);
    b.secure = &loan;
    check(&canoe_ops, "qcom,system", &b, false);
    assert(!b.host_used && !b.lock.taken);
    b.secure = NULL;
#if IS_ENABLED(CONFIG_QCOM_MYRON_FASTRPC)
    struct domain dom = { FASTRPC_NSP };
    struct channel ch = { NULL, &dom };
    struct user u = { &ch };
    struct fastrpc_map map = { &u, &buf, -1, -1, FASTRPC_ATTR_SECUREMAP, 0 };
    assert(set_buffer_secure_type(&map) == -EBADFD);
    map.attr = FASTRPC_ATTR_NOMAP;
    assert(set_buffer_secure_type(&map) == -EBADFD);
    map.attr = 0;
    map.flags = FASTRPC_MAP_FD_NOMAP;
    assert(set_buffer_secure_type(&map) == -EBADFD);
    map.flags = 0;
    dom.type = 0;
    assert(set_buffer_secure_type(&map) == -EBADFD);
    ch.domain = NULL;
    assert(set_buffer_secure_type(&map) == -EBADFD);
    assert(!b.host_used && !b.lock.taken && map.secure == -1);
    check(&canoe_ops, "qcom,system", &b, true);
    assert(b.host_used && !b.lock.taken);
    assert(qcom_camera_heap_transaction(&buf, QCOM_HEAP_LEND, NULL, NULL) == -EBUSY);
    check(&other, "system", NULL, false);
#else
    check(&canoe_ops, "qcom,system", &b, false);
    assert(!b.host_used);
    (void)buf;
#endif
}
"""
with tempfile.TemporaryDirectory() as work:
    src = Path(work) / "heap.c"
    exe = src.with_suffix("")
    src.write_text(fixture.replace("/* DRIVER */", actual))
    for enabled in (0, 1):
        subprocess.run([os.environ.get('CC', 'cc'), '-std=gnu11', '-Wall', '-Wextra',
                        '-Werror', '-fsanitize=undefined', '-fno-sanitize-recover=all',
                        '-DCONFIG_QCOM_MYRON_FASTRPC=' + str(enabled),
                        str(src), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
print("PASS FastRPC HLOS system exports, loan refusal and legacy selection")
