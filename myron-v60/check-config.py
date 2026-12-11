from pathlib import Path
import sys

def enabled(path):
    return dict(line.split('=', 1) for line in Path(path).read_text().splitlines() if line.startswith('CONFIG_'))
a, b = map(enabled, sys.argv[1:])
expected = dict(a, CONFIG_QCOM_CPUCP_V2='y', CONFIG_REGULATOR_QTI_OCP_NOTIFIER='y', CONFIG_SM_EVACC_CANOE='y', CONFIG_QCOM_MYRON_CDSP_DIAGNOSTIC_HOLD='y')
diff = [(key, expected.get(key), b.get(key)) for key in sorted(expected.keys() | b.keys()) if expected.get(key) != b.get(key)]
if diff:
    raise SystemExit('Unexpected enabled config drift: ' + repr(diff))
print('PASS v51 configuration plus CPUCP v2, OCP, EVACC and diagnostic CDSP hold; Rust/CFI/signing unchanged')
