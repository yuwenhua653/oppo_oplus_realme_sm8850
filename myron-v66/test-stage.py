#!/usr/bin/env python3
"""Exercise staging with a complete graph and deliberately missing EVA inputs."""
from pathlib import Path
import contextlib
import io
import json
import os
import runpy
import shutil
import sys
import tempfile
import types
from unittest.mock import patch

here = Path(__file__).resolve().parent
baseline = here.parent/'myron-v64/baseline-modules.json'
wired = Path('kernel/tools/testing/myron-android/profiles/native-wired').resolve()
names = json.loads(baseline.read_text()) + ['camera', 'msm_eva', 'nxp_nci', 'qcom_stats']
if os.environ['MYRON_PROFILE'] == 'fp':
    names.append('mi_fp')
    extra = 'myron_mca_readonly'
    count = 106
else:
    names = [n for n in names if n not in ('myron_bq27z561', 'myron_mca_readonly')]
    names += (wired/'modules.add').read_text().split()
    extra = 'mca_ibat_ocp_monitor'
    names += ['mca_wireless_revchg', 'mca_basic_wireless', 'mca_quick_wireless']
    count = 151
required = ['smmu_proxy_dlkm','synx_driver','frpc_adsprpc','msm_mmrm']

cases = [None,'msm_eva','smmu_proxy_dlkm','nxp_nci','qcom_stats','qcom_aoss','mi_fp',extra]
if os.environ['MYRON_PROFILE']=='wired':
    cases += ['mca_wireless_revchg','cycle','unapproved','forbidden']
for missing in cases:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base/'myron-v64').mkdir()
        (base/'myron-v64/baseline-modules.json').write_text(baseline.read_text())
        shutil.copytree(wired, base/'kernel/tools/testing/myron-android/profiles/native-wired')
        external = base/'out/external'
        external.mkdir(parents=True)
        for name in names:
            if name != missing:
                (external/(name+'.ko')).write_bytes(b'fixture')
        if missing=='forbidden':
            (external/'sc96281_charger.ko').write_bytes(b'fixture')
        checked = []
        def value(path, field):
            name = path.stem
            if field == 'name': return name
            if field == 'vermagic': return 'fixture-vermagic'
            if field == 'depends' and name=='mca_business_charger_comp':
                return 'mca-wireless-revchg'
            if field == 'depends' and name=='mca_wireless_revchg':
                if missing=='cycle': return 'mca_business_charger_comp'
                if missing=='unapproved': return 'some_unrelated_driver'
                return 'mca_platform_wireless_class'
            if field == 'depends' and name=='qcom_stats': return 'qcom_aoss'
            if field == 'depends': return ','.join(required) if name=='msm_eva' else ''
            if field == 'softdep': return 'pre: msm-mmrm synx-driver frpc-adsprpc' if name=='msm_eva' else ''
            if field == 'signer': return ''
            raise AssertionError(field)
        def crc_check(symvers, graph, order):
            assert len(order)==count and all(order.index(d)<order.index('msm_eva') for d in required)
            checked.append(True)
        module = types.SimpleNamespace(value=value,check_signed_module_crcs=crc_check)
        old = Path.cwd()
        try:
            os.chdir(base)
            with patch.dict(sys.modules, {'test_vm':module}), patch('subprocess.run') as run, contextlib.redirect_stdout(io.StringIO()):
                run.side_effect=lambda argv,**kw: None if argv[0]=='llvm-strip' else (_ for _ in ()).throw(AssertionError(argv))
                try:
                    runpy.run_path(str(here/'stage.py'),run_name='__main__')
                    assert missing is None
                except AssertionError:
                    if missing is None: raise
            assert bool(checked)==(missing is None)
            if missing is None:
                order=(base/'out/graph/modules.load').read_text().split()
                assert len(order)==count and 'msm_eva' in order
                if os.environ['MYRON_PROFILE']=='wired':
                    assert order.index('mca_platform_wireless_class') < order.index('mca_wireless_revchg') < order.index('mca_business_charger_comp')
                    assert not {'mca_basic_wireless','mca_quick_wireless'}.intersection(order)
                assert order.index('qcom_aoss') < order.index('qcom_stats')
            else:
                assert not (base/'out/graph/modules.load').exists()
        finally:
            os.chdir(old)
print('PASS complete graph and missing-provider tests', count)
