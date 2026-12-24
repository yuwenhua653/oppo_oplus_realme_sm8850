#!/usr/bin/env python3
"""Exercise staging with a complete graph and deliberately missing EVA inputs."""
from pathlib import Path
import contextlib
import io
import json
import os
import runpy
import sys
import tempfile
import types
from unittest.mock import patch

here = Path(__file__).resolve().parent
names = json.loads((here/'baseline-modules.json').read_text()) + ['camera', 'msm_eva', 'nxp_nci', 'qcom_stats']
required = ['smmu_proxy_dlkm','synx_driver','frpc_adsprpc','msm_mmrm']

for missing in (None, 'msm_eva', 'smmu_proxy_dlkm', 'nxp_nci', 'qcom_stats', 'qcom_aoss'):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base/'myron-v64').mkdir()
        (base/'myron-v64/baseline-modules.json').write_text((here/'baseline-modules.json').read_text())
        external = base/'out/external'
        external.mkdir(parents=True)
        for name in names:
            if name != missing:
                (external/(name+'.ko')).write_bytes(b'fixture')
        checked = []
        def value(path, field):
            name = path.stem
            if field == 'name': return name
            if field == 'vermagic': return 'fixture-vermagic'
            if field == 'depends' and name=='qcom_stats': return 'qcom_aoss'
            if field == 'depends': return ','.join(required) if name=='msm_eva' else ''
            if field == 'softdep': return 'pre: msm-mmrm synx-driver frpc-adsprpc' if name=='msm_eva' else ''
            if field == 'signer': return ''
            raise AssertionError(field)
        def crc_check(symvers, graph, order):
            assert len(order)==105 and all(order.index(d)<order.index('msm_eva') for d in required)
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
                assert len(order)==105 and 'msm_eva' in order
                assert order.index('qcom_aoss') < order.index('qcom_stats')
            else:
                assert not (base/'out/graph/modules.load').exists()
        finally:
            os.chdir(old)
print('PASS 105-module EVA graph, provider order and refusal of missing EVA, NFC, AOSS or stats')
