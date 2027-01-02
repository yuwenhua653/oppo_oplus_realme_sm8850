from pathlib import Path
import os, hashlib, json, shutil, subprocess, sys
profile = os.environ['MYRON_PROFILE']
assert profile in ('fp', 'wired')
B = Path.cwd(); K = B/'out/kernel'; graph = B/'out/graph'; dest = B/f'dist/myron-v66-{profile}-build'
sys.path.insert(0, str(B/'kernel/tools/testing/myron-android/tests'))
from test_vm import value, check_signed_module_crcs
(dest/'modules').mkdir(parents=True)
order = (graph/'modules.load').read_text().split()
assert len(order) == (106 if profile == "fp" else 154) and {'msm_drm', 'msm_eva', 'gpi', 'nxp_nci', 'mhi', 'cnss2', 'mi_fp', 'qcom_stats'} <= set(order)
assert ('myron_mca_readonly' in order) == ('myron_bq27z561' in order) == (profile == 'fp')
assert ('mca_strategy_quickchg' in order) == ('sc8581' in order) == (profile == 'wired')
if profile == 'wired':
    assert {'mca_qcom_subpmic_proxy','mca_adsp_glink','myron_adc5_gen4','mca_connector_antiburn',
            'mca_bmd','mca_buckchg_jeita','mca_vbat_ovp_monitor','mca_ibat_ocp_monitor',
            'mca_charger_thermal','mca_strategy_fg_comp','mca_pd_auth','mca_strategy_buckchg',
            'mca_platform_wireless_class','mca_wireless_revchg','mca_basic_wireless'} <= set(order)
    assert not {'myron_bq27z561','myron_mca_readonly','sc96281_charger','mca_quick_wireless'}.intersection(order)
    assert order.index('mca_qcom_subpmic_proxy') < order.index('mca_strategy_buckchg') < order.index('mca_strategy_quickchg')
assert order.index('mi_fp') < order.index('msm_drm')
if profile == 'wired':
    assert order.index('qcom_common') < order.index('qcom_hv_haptics') < order.index('swr_haptics_dlkm')
    hap = graph/'qcom_hv_haptics.ko'
    assert 'qcom,hv-haptics' in value(hap, 'alias')
    symbol = 'qcom_canoe_eva_clk_get_voltage'
    assert any(line.split()[1:4] == [symbol, 'vmlinux', 'EXPORT_SYMBOL_GPL'] for line in (K/'Module.symvers').read_text().splitlines())
    assert symbol.encode() in (graph/'camcc_canoe.ko').read_bytes()
    assert 'CONFIG_SM_VIDEOCC_CANOE=y' in (K/'.config').read_text().splitlines()
    video_symbol = 'qcom_canoe_video_clk_get_voltage'
    assert any(line.split()[1:4] == [video_symbol, 'vmlinux', 'EXPORT_SYMBOL_GPL'] for line in (K/'Module.symvers').read_text().splitlines())
    assert video_symbol.encode() in (graph/'camcc_canoe.ko').read_bytes()
    assert order.index('msm_mmrm') < order.index('msm_video')
    vidc = graph/'msm_video.ko'
    assert 'qcom,canoe-vidc' in value(vidc, 'alias')
    assert all(dev in vidc.read_bytes() for dev in (b'msm_vidc_decoder', b'msm_vidc_encoder'))
    assert b'Myron FF summary mode=' in hap.read_bytes()
    assert b'av stage=vote rc=' in (graph/'msm_eva.ko').read_bytes()
    assert b'run_us=%u end=%u gain=%u gain_rc=%d burst=%u fast_recheck=%u' in hap.read_bytes()
    camera = (graph/'camera.ko').read_bytes()
    for stage in 'crm_open schedule apply isp_start stream_on sensor_start csid_sof ife_sof done fence csid_fault ife_fault link_enter link isp_hw_enter isp_hw ife_acquire_enter ife_acquire isp_config_enter isp_config ife_prepare_enter ife_prepare icp_acquire_enter icp_acquire icp_start_enter icp_start icp_config_enter icp_config sensor_config_enter sensor_config isp_start_enter sensor_start_enter main_mode_enter main_mode sensor_packet_error isp_dev_ioctl icp_dev_ioctl hw_ioctl_enter hw_ioctl link_ioctl_enter link_ioctl crm_flush_enter crm_flush isp_flush_enter isp_flush icp_flush_enter icp_flush'.split():
        assert ('myron_camera: av stage=' + stage + ' rc=').encode() in camera, stage
    assert b'Myron FF ready' in hap.read_bytes()
    assert b'Myron FF PLAY_EN written' in hap.read_bytes()
    assert b'Myron FF profile ol_us=' in hap.read_bytes()
    assert b'Myron FF gain src=' in hap.read_bytes()
    assert b'av stage=pin rc=' in (graph/'msm_eva.ko').read_bytes()
    assert b'native system heap import accepted' in (graph/'smmu_proxy_dlkm.ko').read_bytes()
    assert b'owner=pinctrl' in (graph/'camera.ko').read_bytes()
    assert b'Myron tele GPIO MCLK3=' in (graph/'camera.ko').read_bytes()
signatures = set()
for name in order:
    out = dest/'modules'/(name+'.ko'); shutil.copyfile(graph/(name+'.ko'), out)
    subprocess.run([str(K/'scripts/sign-file'), 'sha1', str(K/'certs/signing_key.pem'), str(K/'certs/signing_key.x509'), str(out)], check=True)
    assert value(out, 'signer'), name
    signatures.add(value(out, 'sig_key'))
assert len(signatures) == 1
check_signed_module_crcs(K/'Module.symvers', dest/'modules', order)
for source, name in [('arch/arm64/boot/Image','Image'),('.config','kernel.config'),('Module.symvers','Module.symvers'),('certs/signing_key.x509','signing_key.x509')]:
    shutil.copyfile(K/source, dest/name)
shutil.copyfile(graph/'modules.load', dest/'graph-order.txt')
shutil.copyfile(graph/'modules.options', dest/'graph-options.txt')
(dest/'validation').mkdir()
# Do not transfer runner output, diagnostics or paths. Generate two fixed
# status markers after confirming the expected guest checks.
assert profile == 'wired'
for soc in ('canoe', 'canoep'):
    name = f'qemu-{soc}-check.txt'
    results = (B/'logs'/name).read_text().splitlines()
    assert 'PASS signed VIDC and VIDEOCC platform registration' in results
    assert 'PASS mi_fp PL061 probe, 3 devices, vendor ABI, netlink, HAL and IPC reopen ' + soc in results
    assert 'PASS QEMU virt: signed module insertion for 154 modules, unsigned negative control, QRTR and Android shared memory' in results
    (dest/'validation'/name).write_text('PASS mi_fp PL061\nPASS 154 modules\n')
config = (K/'.config').read_text().splitlines()
assert '# CONFIG_QCOM_MYRON_CDSP_DIAGNOSTIC_HOLD is not set' in config
assert 'CONFIG_QCOM_MYRON_PAS_CDSP=y' in config
assert 'CONFIG_QCOM_MYRON_FASTRPC=m' in config
assert order.index('qcom_q6v5_pas') < order.index('frpc_adsprpc') < order.index('camera')
assert b'cdsp diagnostic hold active' not in (graph/'qcom_q6v5_pas.ko').read_bytes()
assert b'dma_heap_is_system_buffer' in (graph/'frpc_adsprpc.ko').read_bytes()
host = (B/'logs/host-regressions.txt').read_text().splitlines()
assert 'PASS Canoe TFE CRM PLLs 3..5, cold, active, preloaded and regmap errors' in host
assert 'PASS CRM last-poll completion, timeouts, free-channel failure and retry' in host
manifest = {
    'build': 66,
    'build_profile': profile,
    'qrtr_max_lookups': 128,
    'cdsp_diagnostic_hold': False,
    'devicetrees_commit': 'b1df0937d1f22256136ecafbf8646854e713da35',
    'required_bootargs': {'cpufreq.default_governor': 'schedutil'},
    'kernel_commit': subprocess.check_output(['git', '-C', 'kernel', 'rev-parse', 'HEAD'], text=True).strip(),
    'modules_commit': subprocess.check_output(['git', '-C', 'modules', 'rev-parse', 'HEAD'], text=True).strip(),
    'revision': 'r12',
    'video_patch_sha256': hashlib.sha256((B/'myron-v66-review/r12-video.patch').read_bytes()).hexdigest(),
    'fastrpc_patch_sha256': hashlib.sha256((B/'myron-v66-review/r10-fastrpc.patch').read_bytes()).hexdigest(),
    'camera_ioctl_patch_sha256': hashlib.sha256((B/'myron-v66-review/r10-ioctl-path.patch').read_bytes()).hexdigest(),
    'icp_error_patch_sha256': hashlib.sha256((B/'myron-v66-review/r10-icp-errno.patch').read_bytes()).hexdigest(),
    'camera_path_patch_sha256': hashlib.sha256((B/'myron-v66-review/r9-camera-path.patch').read_bytes()).hexdigest(),
    'eva_route_patch_sha256': hashlib.sha256((B/'myron-v66-review/r8-eva-route.patch').read_bytes()).hexdigest(),
    'eva_patch_sha256': hashlib.sha256((B/'myron-v66-review/r7-native-system-eva.patch').read_bytes()).hexdigest(),
    'eva_stage_patch_sha256': hashlib.sha256((B/'myron-v66-review/r7-eva-stage.patch').read_bytes()).hexdigest(),
    'camera_pinctrl_patch_sha256': hashlib.sha256((B/'myron-v66-review/r6-camera.patch').read_bytes()).hexdigest(),
    'camera_patch_sha256': hashlib.sha256((B/'myron-v66-review/r5-camera.patch').read_bytes()).hexdigest(),
    'module_count': len(order),
    'profile': 'Myron 4.0.6 / mi_fp / ' + ('read-only Power Supply' if profile == 'fp' else 'native wired assembly inputs'),
    'flashable': False,
    'next_gate': ('Verify the six matched images against December 21 ROM and retain r11. Hardware validation pending.'
                  if profile == 'fp' else 'Requires matched wired overlay, verified power protections and signed complete image set. Not an installer.'),
}
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
allowed = {'Image', 'kernel.config', 'Module.symvers', 'signing_key.x509',
           'graph-order.txt', 'graph-options.txt', 'manifest.json',
           'validation/qemu-canoe-check.txt', 'validation/qemu-canoep-check.txt'}
allowed.update(f'modules/{n}.ko' for n in order)
assert {p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()} == allowed
assert not any(p.is_symlink() for p in dest.rglob('*'))
(dest/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(dest).as_posix()+'\n' for p in sorted(dest.rglob('*')) if p.is_file()))
subprocess.run(['tar','--owner=0','--group=0','--numeric-owner','--zstd','-cf',str(B/f'dist/myron-v66-{profile}-build.tar.zst'),'-C',str(dest.parent),dest.name],check=True)
print('PASS signed build handoff; no private signing key or stock firmware exported')
