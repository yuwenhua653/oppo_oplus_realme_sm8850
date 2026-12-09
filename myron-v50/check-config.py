from pathlib import Path
import sys

def enabled(path):
    return dict(line.split('=', 1) for line in Path(path).read_text().splitlines() if line.startswith('CONFIG_'))
a, b = map(enabled, sys.argv[1:])
diff = [(key, a.get(key), b.get(key)) for key in sorted(a.keys() | b.keys()) if a.get(key) != b.get(key)]
if diff:
    raise SystemExit('Enabled v48 configuration changed: ' + repr(diff))
print('PASS exact v48 enabled configuration, including Rust/CFI/modversions/BTF/signing')
