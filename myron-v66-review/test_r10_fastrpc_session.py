#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the driver's session allocator against different bank probe orders."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

dsp = Path('modules') / "qcom/opensource/dsp-kernel/dsp"
source = (dsp / 'fastrpc.c').read_text()
header = (dsp / 'fastrpc_shared.h').read_text()
pd_types = re.search(r'^enum fastrpc_cb_pd_types \{.*?^};', header, re.M | re.S)[0]
allocator = re.search(r'^static struct fastrpc_pool_ctx \*fastrpc_session_alloc\(.*?^}',
                      source, re.M | re.S)[0]

fixture = r"""
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#define DEFAULT_SMMU_IDX 0
struct fastrpc_pool_ctx {
    bool sharedcb, secure;
    int pd_type, usecount, smmucount;
    struct { bool valid; } smmucb[1];
};
struct fastrpc_channel_ctx {
    struct fastrpc_pool_ctx session[50];
    int sesscount, lock;
    bool dev, pd_type;
};
struct fastrpc_user {
    struct fastrpc_channel_ctx *cctx;
    struct fastrpc_pool_ctx *sctx;
    bool sharedcb;
};
static struct { bool is_trusted_vm; } g_frpc;
#define spin_lock_irqsave(p, f) do { (f) = *(p); assert(!*(p)); *(p) = 1; } while (0)
#define spin_unlock_irqrestore(p, f) do { assert(*(p)); *(p) = (f); } while (0)
/* DRIVER */

static struct fastrpc_pool_ctx bank(int pd, bool shared)
{
    return (struct fastrpc_pool_ctx){
        .pd_type = pd, .sharedcb = shared, .secure = pd == CPZ_USERPD,
        .smmucount = pd == USER_UNSIGNEDPD_POOL ? 4 : 1,
        .smmucb = {{ .valid = true }},
    };
}

int main(void)
{
    struct fastrpc_channel_ctx chan = { .dev = true, .pd_type = true };
    struct fastrpc_user fl = { .cctx = &chan };
    struct fastrpc_pool_ctx *s = chan.session;
    const int kinds[] = { ROOT_PD, USERPD, USER_UNSIGNEDPD_POOL, OIS_STATICPD };

    /* An extended pool can probe first, last, or be unavailable. */
    for (unsigned k = 0; k < sizeof(kinds) / sizeof(*kinds); k++) {
        for (int ext = 0; ext < 2; ext++) {
            for (int valid = 0; valid < 2; valid++) {
                chan.sesscount = 2;
                s[ext] = bank(EXT_MAP_PD_TYPE, true);
                s[ext].smmucb[0].valid = valid;
                s[1-ext] = bank(kinds[k], false);
                assert(fastrpc_session_alloc(&fl, false, kinds[k]) == &s[1-ext]);
                assert(s[ext].usecount == 0 && s[1-ext].usecount == 1);
                assert(fastrpc_session_alloc(&fl, false, EXT_MAP_PD_TYPE)
                       == (valid ? &s[ext] : NULL));
                assert(s[ext].usecount == valid && !chan.lock && !fl.sharedcb);
            }
        }
    }
    /* Invalid or busy banks must not satisfy a request. */
    chan.sesscount = 3;
    s[0] = bank(EXT_MAP_PD_TYPE, true);
    s[1] = bank(USERPD, false);
    s[1].usecount = 1;
    s[2] = bank(USERPD, false);
    s[2].smmucb[0].valid = false;
    assert(!fastrpc_session_alloc(&fl, false, USERPD));
    assert(!fastrpc_session_alloc(&fl, false, DEFAULT_UNUSED));
    assert(!fastrpc_session_alloc(&fl, true, ROOT_PD));
    assert(s[0].usecount == 0 && s[1].usecount == 1 && s[2].usecount == 0);
    s[2] = bank(USER_UNSIGNEDPD_POOL, false);
    s[2].usecount = 5;
    g_frpc.is_trusted_vm = true;
    assert(fastrpc_session_alloc(&fl, false, ROOT_PD) == &s[2]);
    assert(s[2].usecount == 6);
    g_frpc.is_trusted_vm = false;
    fl.sctx = &s[2];
    assert(fastrpc_session_alloc(&fl, false, USER_UNSIGNEDPD_POOL) == &s[2]);
    assert(s[2].usecount == 6);
    fl.sctx = NULL;

    /* Explicit sharing, secure selection and sensor paths keep their filters. */
    s[1] = bank(CPZ_USERPD, true);
    s[2] = bank(SENSORS_STATICPD, true);
    assert(!fastrpc_session_alloc(&fl, false, SENSORS_STATICPD));
    assert(!fastrpc_session_alloc(&fl, false, CPZ_USERPD));
    assert(fastrpc_session_alloc(&fl, true, USERPD) == &s[1]);
    fl.sharedcb = true;
    assert(fastrpc_session_alloc(&fl, false, SENSORS_STATICPD) == &s[2]);
    s[0] = bank(EXT_MAP_PD_TYPE, false);
    assert(!fastrpc_session_alloc(&fl, false, EXT_MAP_PD_TYPE));
    chan.dev = false;
    fl.sharedcb = false;
    assert(!fastrpc_session_alloc(&fl, false, EXT_MAP_PD_TYPE));
    assert(!chan.lock);
}
"""
with tempfile.TemporaryDirectory() as work:
    src = Path(work) / "session.c"
    exe = src.with_suffix("")
    src.write_text(fixture.replace("/* DRIVER */", pd_types + "\n" + allocator))
    subprocess.run([os.environ.get('CC', 'cc'), '-std=gnu11', '-Wall', '-Wextra',
                    '-Werror', '-fsanitize=undefined', '-fno-sanitize-recover=all',
                    str(src), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print("PASS FastRPC candidate order, extended mapping, pooled and secure sessions")
