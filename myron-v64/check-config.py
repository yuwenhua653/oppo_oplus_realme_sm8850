from pathlib import Path
import sys

def enabled(path):
    return dict(line.split('=', 1) for line in Path(path).read_text().splitlines() if line.startswith('CONFIG_'))
a, b = map(enabled, sys.argv[1:])
expected = dict(a, CONFIG_QCOM_STATS='m', CONFIG_QCOM_CPUCP_V2='y', CONFIG_REGULATOR_QTI_OCP_NOTIFIER='y', CONFIG_SM_EVACC_CANOE='y', CONFIG_QCOM_MYRON_CDSP_DIAGNOSTIC_HOLD='y',
                CONFIG_I2C_QCOM_GENI='y', CONFIG_I2C_MYRON_QUP4_NFC='y')
diff = [(key, expected.get(key), b.get(key)) for key in sorted(expected.keys() | b.keys()) if expected.get(key) != b.get(key)]
if diff:
    raise SystemExit('Unexpected enabled config drift: ' + repr(diff))
assert b['CONFIG_QCOM_GPI_DMA'] == 'm' and 'CONFIG_I2C_CHARDEV' not in b
for key in ('CONFIG_TARGET_PRODUCT_MYRON', 'CONFIG_SCSI_UFSHCD', 'CONFIG_KALLSYMS',
            'CONFIG_CMDLINE_EXTEND', 'CONFIG_I2C_MYRON_QUP4_NFC'):
    if b.get(key) != 'y':
        raise SystemExit(f'{key} must be built in')
print('PASS v64 baseline plus modular RPMh statistics, built-in Myron UFS and QUP4 NFC')
