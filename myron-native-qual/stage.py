from pathlib import Path
import json, shutil, subprocess, sys
B=Path.cwd();K=B/'out/kernel';G=B/'out/graph';G.mkdir()
sys.path.insert(0,str(B/'kernel/tools/testing/myron-android/tests'))
from test_vm import value, check_signed_module_crcs
norm=lambda x:x.replace('-','_')
roots=(B/'kernel/tools/testing/myron-android/profiles/native-wired/modules.add').read_text().split()
roots+=['qti_pmic_glink','ucsi_qti_glink','myron_adc5_gen4','i2c_msm_geni','msm_gpi']
objects={}
for path in K.rglob('*.ko'):
    name=norm(value(path,'name'));assert name not in objects,name
    objects[name]=path
omitted={'myron_bq27z561','myron_mca_readonly','sc96281_charger'}
assert not (omitted & objects.keys()),omitted & objects.keys()
order=[];visiting=set()
def visit(name):
    name=norm(name)
    if name in order:return
    assert name in objects and name not in visiting,('missing provider/cycle',name)
    visiting.add(name)
    deps=[norm(x) for x in value(objects[name],'depends').split(',') if x]
    mode=None
    for token in value(objects[name],'softdep').split():
        if token in ('pre:','post:'):mode=token
        elif mode=='pre:' and norm(token) in objects:deps.append(norm(token))
    for dep in deps:visit(dep)
    visiting.remove(name);order.append(name)
for name in roots:visit(name)
magic=None
for name in order:
    src=objects[name]
    if magic is None:magic=value(src,'vermagic')
    assert value(src,'vermagic')==magic
    dst=G/(name+'.ko');shutil.copyfile(src,dst)
    subprocess.run(['llvm-strip','--strip-debug',str(dst)],check=True)
    assert not value(dst,'signer'),name
assert {'mi_fp','bq27z561','sc8581','mca_strategy_quickchg','mca_buckchg_jeita','mca_connector_antiburn','mca_vbat_ovp_monitor','mca_ibat_ocp_monitor'} <= set(order)
(G/'modules.load').write_text('\n'.join(order)+'\n')
(G/'modules.options').write_text('')
check_signed_module_crcs(K/'Module.symvers',G,order)
print('PASS native wired and fingerprint graph:',len(order),'modules, dependency order, CRCs and no competing telemetry/gauge owners; not a handset image')
