#!/usr/bin/env python3
"""Move the USB 2.0 role graph in the pinned myron v66 R2 overlay.

Input is an R2 DTBO table (with or without AVB) or a single R2 overlay.
Output is always unsigned and must be passed to the existing packaging step.
No device access, flashing or AVB changes.
"""
import argparse
import ctypes as C
import hashlib
import struct
from pathlib import Path

SOURCE = 'dbcddeea2feb716a11b1397c2014dd2fd215eb3cb22568f6b578531754caae50'
FROM = '/fragment@13/__overlay__'
TO = '/fragment@310/__overlay__/dwc3@a600000'
UCSI = '/fragment@14/__overlay__'
PORT = '/port/endpoint'
FIX = '/__local_fixups__'
FLAG = 'qcom,myron-peripheral-only'


def check(ok, where):
    if not ok:
        raise ValueError(where)


def move_graph(src):
    check(hashlib.sha256(src).hexdigest() == SOURCE, 'Unexpected base overlay. Use unmodified myron v66 R2.')
    lib = C.CDLL('libfdt.so.1')
    lib.fdt_getprop.restype = C.c_void_p
    buf = C.create_string_buffer(len(src) + 4096)
    check(lib.fdt_open_into(src, buf, len(buf)) == 0, 'fdt_open_into')

    def node(path, create=False):
        off = lib.fdt_path_offset(buf, path.encode())
        if create and off == -1:
            parent, name = path.rsplit('/', 1)
            off = lib.fdt_add_subnode(buf, node(parent, True), name.encode())
        check(off >= 0, 'missing ' + path)
        return off

    def read(path, key):
        n = C.c_int(-1)
        ptr = lib.fdt_getprop(buf, node(path), key.encode(), C.byref(n))
        check(ptr and n.value >= 0, 'missing ' + path + ':' + key)
        return C.string_at(ptr, n.value)

    def write(path, key, data):
        check(lib.fdt_setprop(buf, node(path, True), key.encode(), data, len(data)) == 0,
              'cannot set ' + path + ':' + key)

    check(read(TO, 'dr_mode') == b'peripheral\0', 'unexpected controller mode')
    check(read('/__symbols__', 'usb_port0') == (FROM + PORT).encode() + b'\0', 'USB symbol')
    check(read(FROM, 'usb-role-switch') == b'', 'USB role flag')
    for prop in ('phandle', 'remote-endpoint'):
        write(TO + PORT, prop, read(FROM + PORT, prop))
    write(FIX + TO + PORT, 'remote-endpoint', read(FIX + FROM + PORT, 'remote-endpoint'))
    write(TO, 'usb-role-switch', b'')
    write(UCSI, FLAG, b'')
    write('/__symbols__', 'usb_port0', (TO + PORT).encode() + b'\0')
    check(lib.fdt_delprop(buf, node(FROM), b'usb-role-switch') == 0, 'old flag')
    check(lib.fdt_del_node(buf, node(FROM + '/port')) == 0, 'old endpoint')
    check(lib.fdt_del_node(buf, node(FIX + '/fragment@13')) == 0, 'old fixup')
    check(lib.fdt_pack(buf) == 0, 'fdt_pack')
    return buf.raw[:struct.unpack_from('>I', buf.raw, 4)[0]]


def transform(data):
    if data[:4] == bytes.fromhex('d00dfeed'):
        return move_graph(data)
    header = list(struct.unpack_from('>16I', data))
    check(header[:10] == [0xd7b7ab1e, 569140, 32, 32, 1, 32, 4096, 0, 569076, 64],
          'Unexpected table format')
    raw = move_graph(data[64:header[1]])
    header[1], header[8] = 64 + len(raw), len(raw)
    return struct.pack('>16I', *header) + raw


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    check(args.input.resolve() != args.output.resolve(), 'provide a new output path')
    new = transform(args.input.read_bytes())
    args.output.write_bytes(new)
    print(hashlib.sha256(new).hexdigest(), args.output, f'({len(new)} bytes, unsigned)')


if __name__ == '__main__':
    main()
