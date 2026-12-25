#!/usr/bin/env python3
"""Offline QEMU virt QRTR regression. Requires Python 3, clang, lld and qemu-system-aarch64."""
from pathlib import Path
import argparse
import gzip
import hashlib
import os
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent

def cpio(init):
    out = bytearray()
    for n, (path, mode, data, major, minor) in enumerate([
            ('dev', 0o40755, b'', 0, 0),
            ('dev/console', 0o20600, b'', 5, 1),
            ('dev/ttyAMA0', 0o20600, b'', 204, 64),
            ('init', 0o100755, init, 0, 0),
            ('TRAILER!!!', 0, b'', 0, 0)], 1):
        fields = [n, mode, 0, 0, 1, 0, len(data), 0, 0, major, minor, len(path)+1, 0]
        out.extend(('070701'+''.join('%08x' % x for x in fields)+path+'\0').encode())
        out.extend(bytes(-len(out)%4))
        out.extend(data)
        out.extend(bytes(-len(out)%4))
    out.extend(bytes(-len(out)%512))
    return gzip.compress(out, mtime=0)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--image', type=Path, required=True, help='raw arm64 Linux Image')
    ap.add_argument('--expect', type=int, choices=(64,128), required=True, help='lookup count')
    ap.add_argument('--log', type=Path, help='save serial log in a new file')
    ap.add_argument('--qemu-data', type=Path, help='custom QEMU data directory')
    args = ap.parse_args()
    if args.log and args.log.exists():
        raise SystemExit('Choose a new output file')
    image = args.image.resolve()
    print('Image SHA256', hashlib.sha256(image.read_bytes()).hexdigest(), flush=True)
    with tempfile.TemporaryDirectory(prefix='qrtr-arm64-',dir='/tmp') as work:
        tmp = Path(work)
        subprocess.run(['clang','--target=aarch64-linux-gnu','-Os','-Wall','-Wextra','-Werror',
                        '-fno-builtin','-ffreestanding','-nostdlib','-static','-fuse-ld=lld',
                        '-Wl,-e,_start',HERE/'init.c','-o',tmp/'init'], check=True,
                       env=dict(os.environ, TMPDIR=work), timeout=30)
        (tmp/'root.gz').write_bytes(cpio((tmp/'init').read_bytes()))
        cmd=['qemu-system-aarch64','-M','virt,gic-version=3','-cpu','max','-m','768',
             '-smp','2','-nodefaults','-display','none','-monitor','none','-serial','stdio',
             '-no-reboot','-kernel',image,'-initrd',tmp/'root.gz','-append',
             'console=ttyAMA0 earlycon=pl011,0x9000000 rdinit=/init module.sig_enforce=1 '
             'panic=-1 initcall_blacklist=ufshcd_core_init']
        if args.qemu_data:
            cmd.extend(['-L',args.qemu_data])
        try:
            run = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, timeout=70)
            data, status = run.stdout, run.returncode
        except subprocess.TimeoutExpired as exc:
            data, status = exc.stdout or b'', 124
    if args.log:
        with args.log.open('xb') as fp:
            fp.write(data)
    text = data.decode('utf-8', errors='replace')
    print('\n'.join(x for x in text.splitlines() if re.search(
          'QRTEST|[Qq][Rr][Tt][Rr]|Linux version|BUG:|Oops:|WARNING: CPU:|Kernel panic', x)))
    lim = args.expect
    errors = r'BUG:|Oops:|Kernel panic|WARNING: CPU:|QRTEST FAIL|failed to send lookup notification'
    wanted = [f'QRTEST round={i} empty={lim} first_missing={lim+1}' for i in (1,2)]
    wanted += ['QRTEST delete-one and retry PASS', f'QRTEST release and refill PASS limit={lim}',
               'QRTR client node exceeds max lookup limit']
    if status or re.search(errors,text) or any(x not in text for x in wanted):
        print('FAIL unexpected QRTR outcome, QEMU exit',status,file=sys.stderr)
        print(text[-1600:], file=sys.stderr)
        return 1
    print('PASS local QRTR control socket, empty completion, delete and client close')
    return 0

if __name__=='__main__':
    sys.exit(main())
