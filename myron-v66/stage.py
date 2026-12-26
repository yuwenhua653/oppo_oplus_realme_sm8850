from pathlib import Path
import os, json, shutil, subprocess, sys
B = Path.cwd()
K, E = B/'out/kernel', B/'out/external'
sys.path.insert(0, str(B/'kernel/tools/testing/myron-android/tests'))
from test_vm import value, check_signed_module_crcs
norm = lambda x: x.replace('-', '_')
names = json.loads((B/'myron-v64/baseline-modules.json').read_text())
assert len(names) == len(set(names)) == 101 and 'camera' not in names
names += ['camera', 'msm_eva', 'nxp_nci', 'qcom_stats']
profile = os.environ['MYRON_PROFILE']
if profile == 'fp':
    names.append('mi_fp')
elif profile == 'wired':
    wired = B/'kernel/tools/testing/myron-android/profiles/native-wired'
    drop = (wired/'modules.remove').read_text().split()
    assert set(drop) == {'myron_bq27z561', 'myron_mca_readonly'}
    for name in drop:
        names.remove(name)
    names += (wired/'modules.add').read_text().split()
    assert not set(names).intersection(drop)
    assert {'sc8581', 'bq27z561', 'mca_buckchg_jeita', 'mca_ibat_ocp_monitor', 'mca_connector_antiburn', 'mca_vbat_ovp_monitor'} <= set(names)
else:
    raise SystemExit(profile)
assert 'mi_fp' in names and len(set(names)) == len(names) == (106 if profile == 'fp' else 150)
built = {}
for root in (K, E):
    for obj in root.rglob('*.ko'):
        built.setdefault(norm(obj.stem), []).append(obj)
graph = B/'out/graph'
graph.mkdir()
magic = None
for name in names:
    candidates = built.get(name, [])
    assert len(candidates) == 1, (name, candidates)
    source = candidates[0]
    assert norm(value(source, 'name')) == name
    if magic is None: magic = value(source, 'vermagic')
    assert value(source, 'vermagic') == magic, name
    output = graph/(name+'.ko')
    shutil.copyfile(source, output)
    subprocess.run(['llvm-strip', '--strip-debug', str(output)], check=True)
    assert not value(output, 'signer'), name
order, visiting = [], set()
def visit(name):
    if name in order: return
    assert name in names and name not in visiting, ('missing dependency or cycle', name)
    visiting.add(name)
    obj = graph/(name+'.ko')
    deps = [norm(x) for x in value(obj, 'depends').split(',') if x]
    mode = None
    for token in value(obj, 'softdep').split():
        if token in ('pre:', 'post:'): mode = token
        elif mode == 'pre:' and norm(token) in names: deps.append(norm(token))
    for dep in deps: visit(dep)
    visiting.remove(name)
    order.append(name)
for name in names: visit(name)
assert set(order) == set(names) and len(order) == len(names)
assert order.index('qcom_aoss') < order.index('qcom_stats')
for dep in ('smmu_proxy_dlkm', 'synx_driver', 'frpc_adsprpc', 'msm_mmrm'):
    assert dep in order and order.index(dep) < order.index('msm_eva'), ('EVA dependency order', dep)
check_signed_module_crcs(K/'Module.symvers', graph, order)
(graph/'modules.load').write_text('\n'.join(order)+'\n')
options = 'options machine_dlkm myron_tfa_links=1\n'
if profile == 'fp':
    options += 'options myron_mca_readonly enable_readonly=1 enable_power_supply=1\n'
(graph/'modules.options').write_text(options)
print('PASS dependency and CRC graph', profile, len(order))
