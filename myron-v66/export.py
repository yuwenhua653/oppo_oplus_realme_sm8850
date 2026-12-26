from pathlib import Path
import os, hashlib, json, shutil, subprocess, sys
profile = os.environ['MYRON_PROFILE']
assert profile in ('fp', 'wired')
B = Path.cwd(); K = B/'out/kernel'; graph = B/'out/graph'; dest = B/f'dist/myron-v66-{profile}-build'
sys.path.insert(0, str(B/'kernel/tools/testing/myron-android/tests'))
from test_vm import value, check_signed_module_crcs
(dest/'modules').mkdir(parents=True)
order = (graph/'modules.load').read_text().split()
assert len(order) == (106 if profile == "fp" else 150) and {'msm_drm', 'msm_eva', 'gpi', 'nxp_nci', 'mhi', 'cnss2', 'mi_fp', 'qcom_stats'} <= set(order)
assert ('myron_mca_readonly' in order) == ('myron_bq27z561' in order) == (profile == 'fp')
assert ('mca_strategy_quickchg' in order) == ('sc8581' in order) == (profile == 'wired')
signatures = set()
for name in order:
    out = dest/'modules'/(name+'.ko'); shutil.copyfile(graph/(name+'.ko'), out)
    subprocess.run([str(K/'scripts/sign-file'), 'sha1', str(K/'certs/signing_key.pem'), str(K/'certs/signing_key.x509'), str(out)], check=True)
    assert value(out, 'signer'), name
    signatures.add(value(out, 'sig_key'))
assert len(signatures) == 1
check_signed_module_crcs(K/'Module.symvers', dest/'modules', order)
for source, name in [('arch/arm64/boot/Image','Image'),('.config','kernel.config'),('Module.symvers','Module.symvers'),('System.map','System.map'),('certs/signing_key.x509','signing_key.x509'),('usr/gen_init_cpio','gen_init_cpio')]:
    shutil.copyfile(K/source, dest/name)
shutil.copyfile(graph/'modules.load', dest/'graph-order.txt')
shutil.copyfile(graph/'modules.options', dest/'graph-options.txt')
shutil.copytree(B/'logs', dest/'validation')
manifest = {
    'build': 66,
    'build_profile': profile,
    'qrtr_max_lookups': 128,
    'cdsp_diagnostic_hold': True,
    'devicetrees_commit': 'b1df0937d1f22256136ecafbf8646854e713da35',
    'required_bootargs': {'cpufreq.default_governor': 'schedutil'},
    'kernel_commit': subprocess.check_output(['git', '-C', 'kernel', 'rev-parse', 'HEAD'], text=True).strip(),
    'modules_commit': subprocess.check_output(['git', '-C', 'modules', 'rev-parse', 'HEAD'], text=True).strip(),
    'module_count': len(order),
    'profile': 'Myron 4.0.6 / mi_fp / ' + ('read-only Power Supply' if profile == 'fp' else 'native wired CI only'),
    'flashable': False,
    'next_gate': ('Verify the six matched images against December 21 ROM and retain r5. Hardware validation pending.'
                  if profile == 'fp' else 'Lab build only. No device release. Requires separate overlay and hardware protection review.'),
}
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
assert not list(dest.rglob('*.pem'))
(dest/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(dest).as_posix()+'\n' for p in sorted(dest.rglob('*')) if p.is_file()))
subprocess.run(['tar','--zstd','-cf',str(B/f'dist/myron-v66-{profile}-build.tar.zst'),'-C',str(dest.parent),dest.name],check=True)
print('PASS signed build handoff; no private signing key or stock firmware exported')
