from pathlib import Path
import os, sys

def enabled(path):
    return dict(line.split('=', 1) for line in Path(path).read_text().splitlines() if line.startswith('CONFIG_'))
a, b = map(enabled, sys.argv[1:])
expected = dict(a, CONFIG_QCOM_STATS='m', CONFIG_QCOM_CPUCP_V2='y', CONFIG_REGULATOR_QTI_OCP_NOTIFIER='y', CONFIG_SM_EVACC_CANOE='y',
                CONFIG_I2C_QCOM_GENI='y', CONFIG_I2C_MYRON_QUP4_NFC='y')
# Use the deferred CDSP profile for the camera build only.
expected.pop('CONFIG_QCOM_MYRON_CDSP_DIAGNOSTIC_HOLD', None)
assert 'CONFIG_QCOM_MYRON_CDSP_DIAGNOSTIC_HOLD' not in b
assert b['CONFIG_QCOM_MYRON_PAS_CDSP'] == 'y'
assert b['CONFIG_QCOM_Q6V5_PAS'] == b['CONFIG_QCOM_MYRON_FASTRPC'] == 'm'
expected['CONFIG_FINGERPRINT_MI_FP'] = 'm'
profile = os.environ['MYRON_PROFILE']
assert profile in ('fp','wired')
if profile == 'wired':
    frag = Path('kernel/arch/arm64/configs/vendor/myron_6_18_native-wired.config')
    expected.update(enabled(frag))
    for line in frag.read_text().splitlines():
        if line.startswith('# CONFIG_') and line.endswith(' is not set'):
            key = line.split()[1]
            expected.pop(key, None)
            assert key not in b, key
    # Check even explicitly disabled baseline items, including visible defaults.
    # Newly visible symbols depend on the native MCA choices.
    for line in Path(sys.argv[1]).read_text().splitlines():
        if line.startswith('# CONFIG_') and line.endswith(' is not set'):
            key = line.split()[1]
            if key not in expected:
                assert key not in b, key
    print('Implicit native selections', sorted(b.keys() - expected.keys()))
    keys = expected.keys()
else:
    keys = expected.keys() | b.keys()
for key in ('CONFIG_MODULE_SIG','CONFIG_MODVERSIONS','CONFIG_CFI','CONFIG_RUST','CONFIG_DEBUG_INFO_BTF','CONFIG_DEBUG_INFO_BTF_MODULES'):
    assert b.get(key) == 'y', key
assert 'CONFIG_MYRON_IC_FIRMWARE_PROGRAMMING' not in b
assert 'CONFIG_MYRON_MCA_WIRELESS_I2C' not in b
diff = [(key, expected.get(key), b.get(key)) for key in sorted(keys) if expected.get(key) != b.get(key)]
if diff:
    raise SystemExit('Unexpected enabled config drift: ' + repr(diff))
assert b['CONFIG_QCOM_GPI_DMA'] == 'm' and 'CONFIG_I2C_CHARDEV' not in b
for key in ('CONFIG_TARGET_PRODUCT_MYRON', 'CONFIG_SCSI_UFSHCD', 'CONFIG_KALLSYMS',
            'CONFIG_CMDLINE_EXTEND', 'CONFIG_I2C_MYRON_QUP4_NFC'):
    if b.get(key) != 'y':
        raise SystemExit(f'{key} must be built in')
print('PASS v66 baseline, fingerprint, UFS, QUP4 NFC and charging profile', profile)
