"""Exercise the 4K LZ4 full-index layouts with synthetic data and fsck.erofs."""
import hashlib
import random
import struct
import subprocess
import tempfile
from pathlib import Path

import lz4.block


B = 4096


def check(ok, label):
    if not ok:
        raise ValueError(label)


def align(n, unit=B):
    return (n + unit - 1) // unit * unit


def fix_super(image):
    check(len(image) % B == 0, 'whole EROFS blocks required')
    struct.pack_into('<I', image, 1060, len(image) // B)
    struct.pack_into('<I', image, 1028, 0)
    crc = 0xffffffff
    for v in image[1024:B]:
        crc ^= v
        for _ in range(8):
            crc = (crc >> 1) ^ (0x82f63b78 if crc & 1 else 0)
    struct.pack_into('<I', image, 1028, crc)


def add_payload(image, header, data):
    """Append standard 4K data blocks and return the corresponding inode bytes.

    The caller supplies the complete compact inode prefix, including its xattrs.
    Plain and compressed blocks begin at logical page boundaries. No fragments,
    shared data, tail packing or cross-block LZ4 streams are used.
    """
    check(len(image) % B == 0 and len(header) >= 32, 'invalid layout')
    check(len(data) < 1 << 32 and not (header[0] & 1), 'compact inode required')
    body = bytearray(header)
    struct.pack_into('<I', body, 8, len(data))
    cluster = len(image) // B
    indices = bytearray()
    count = align(len(data)) // B
    i = 0
    while i < count:
        pos = i * B
        span = 1
        block = data[pos:pos + B].ljust(B, b'\x00')
        for trial in range(min(count - i, 8), 1, -1):
            src = data[pos:pos + trial * B]
            encoded = lz4.block.compress(src, mode='high_compression', compression=5,
                                         store_size=False)
            if encoded and encoded[0] and len(encoded) <= B:
                span = trial
                block = encoded.rjust(B, b'\x00')
                break
        indices.extend(struct.pack('<HHI', int(span > 1), 0, len(image) // B))
        for j in range(1, span):
            indices.extend(struct.pack('<HHHH', 2, 0, j, span - j))
        image.extend(block)
        i += span
    used = len(image) // B - cluster
    if used == count:
        struct.pack_into('<H', body, 0, 0)
        struct.pack_into('<I', body, 16, cluster if count else 0)
    else:
        # Z_EROFS_FULL_INDEX_START = round_up(inode_end, 8) + 8 + 8.
        struct.pack_into('<H', body, 0, 2)
        struct.pack_into('<I', body, 16, used)
        body.extend(bytes(align(len(body), 8) - len(body) + 16))
        body.extend(indices)
    return body


def write_files(image, files):
    """Write block extents, then metadata aligned to 32-byte nid units."""
    records = {name: add_payload(image, prefix, data)
               for name, (prefix, data) in files.items()}
    slots = {}
    for name, record in records.items():
        if len(image) % B + len(files[name][0]) > B:
            image.extend(bytes(align(len(image)) - len(image)))
        slots[name] = len(image) // 32
        image.extend(record)
        image.extend(bytes(align(len(image), 32) - len(image)))
    image.extend(bytes(align(len(image)) - len(image)))
    return slots


def verify_layout():
    rng = random.Random(6618)
    content = {
        'a.bin': rng.randbytes(8193), 'b.bin': b'x' * 40500,
        'c.bin': rng.randbytes(B) + b'q' * (B * 16) + rng.randbytes(B * 2),
        'd.bin': b'', 'e.bin': bytes(B * 3), 'f.bin': b'hello',
    }
    for i in range(155):
        content['synthetic-%03d.ko' % i] = (rng.randbytes(445) * (4 + i)) + rng.randbytes(i)
    content['large.bin'] = rng.randbytes(2701) * 2555
    image = bytearray(B * 3)
    root = 40
    struct.pack_into('<III BBH Q', image, 1024, 0xe0f5e1e2, 0, 1, 12, 0, root,
                     1 + len(content))
    struct.pack_into('<I', image, 1104, 1)  # LZ4 zero padding
    names = {'.': root, '..': root}
    records = {}
    for i, (name, data) in enumerate(sorted(content.items()), 2):
        prefix = bytearray(32)
        struct.pack_into('<HHHH', prefix, 0, 0, 0, 0o100644, 1)
        struct.pack_into('<I', prefix, 20, i)
        records[name] = (prefix, data)
    names.update(write_files(image, records))
    entries = []
    for name, nid in names.items():
        key = name.encode()
        entries.append((nid, key, 2 if name in ('.', '..') else 1))
    chunks = []
    while entries:
        block = []
        used = 0
        while entries and used + 12 + len(entries[0][1]) <= B:
            used += 12 + len(entries[0][1])
            block.append(entries.pop(0))
        cursor = 12 * len(block)
        buf = bytearray()
        for nid, key, kind in block:
            buf.extend(struct.pack('<QHBB', nid, cursor, kind, 0))
            cursor += len(key)
        buf.extend(b''.join(k for _, k, _ in block))
        chunks.append(buf.ljust(B, b'\x00') if entries else buf)
    check(len(chunks) == 2, 'fixture must use both a full and an inline directory block')
    struct.pack_into('<HHHHIIII', image, 32 * root, 4, 0, 0o40755, 2, B + len(chunks[1]), 0, 1, 1)
    image[B:2*B] = chunks[0]
    off = 32 * root + 32
    check(off + len(chunks[1]) < B, 'inline tail overflow')
    image[off:off+len(chunks[1])] = chunks[1]
    fix_super(image)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'fixture.img'
        out = Path(tmp) / 'readback'
        path.write_bytes(image)
        subprocess.run(['fsck.erofs', '--extract=' + str(out), str(path)], check=True)
        check({p.name for p in out.iterdir()} == set(content), 'directory readback')
        for name, data in content.items():
            check((out / name).read_bytes() == data, 'mismatch in ' + name)
    print('PASS EROFS 4K LZ4 full-index image, %d synthetic files including inline directory tail, SHA-256 %s'
          % (len(content), hashlib.sha256(image).hexdigest()))


if __name__ == '__main__':
    verify_layout()
