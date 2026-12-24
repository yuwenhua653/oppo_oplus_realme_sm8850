#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only paired standby snapshots for Redmi K90 Pro Max / myron."""
import argparse, datetime, hashlib, json, pathlib, re, shutil, subprocess, sys, zipfile
P = pathlib.Path
BASE = P(__file__).resolve().parent
REMOTE = r'''
mark() { printf '\n@%s\n' "$1"; }
val() { mark "$1"; if test -r "$2"; then cat "$2" 2>/dev/null; fi; }
prop() { mark "$1"; getprop "$2"; }
prop device ro.product.device
prop vendor_device ro.product.vendor.device
prop slot ro.boot.slot_suffix
prop build ro.build.version.incremental
prop complete sys.boot_completed
prop reboot ro.boot.bootreason
mark kernel
uname -r
mark release
uname -v | cut -d' ' -f1
mark root
id -u
val session /proc/sys/kernel/random/boot_id
mark boots
settings get global boot_count 2>/dev/null
val uptime /proc/uptime
mark wifi
settings get global wifi_on 2>/dev/null
val wlan /sys/class/net/wlan0/operstate
val selector /sys/module/msm_drm/parameters/dsi_display0
val use_mcq /sys/module/ufshcd_core/parameters/use_mcq_mode
mark flags
cat /proc/cmdline 2>/dev/null | tr ' ' '\n' | grep -E '^(fw_devlink|cpufreq.default_governor|msm_drm.dsi_display0|ufshcd_core.use_mcq_mode)='
mark panels
for f in /sys/class/drm/card*-DSI-*/panel_info /sys/class/mi_display/disp-*/panel_info /sys/class/mi_display/disp-*/panel_name; do
  test -r "$f" && head -c 192 "$f"
done
mark modules
cut -d' ' -f1 /proc/modules 2>/dev/null | grep -E '^(msm_drm|cnss2|qca_cld3_peach_v2|qcom_stats|qcom_aoss|myron_bq27z561|nxp_nci|msm_eva|myron_mca_readonly)$'
for f in capacity charge_counter charge_full voltage_now current_now temp status; do val "battery_$f" "/sys/class/power_supply/battery/$f"; done
mark android_battery
dumpsys -t 4 battery 2>/dev/null | grep -Ei '^[[:space:]]*(level|temperature|voltage|charge counter|AC powered|USB powered|wireless powered|status):'
val suspend_time /sys/power/suspend_stats/total_hw_sleep
for f in success fail failed_freeze failed_suspend failed_suspend_late failed_suspend_noirq failed_resume failed_resume_early failed_resume_noirq last_failed_dev last_failed_step last_failed_errno; do
  val "s_$f" "/sys/power/suspend_stats/$f"
done
val suspend_summary /sys/kernel/debug/suspend_stats
val mem_sleep /sys/power/mem_sleep
val last_wake /sys/power/pm_wakeup_irq
mark genpd
cat /sys/kernel/debug/pm_genpd/pm_genpd_summary 2>/dev/null | grep -Ei 'gcc_(ufs|usb|pcie)|disp_cc_mdss' | head -n 14
for t in aosd cxsd ddr apss adsp cdsp modem; do
  mark "rpm_$t"
  for f in /sys/kernel/debug/qcom_stats/"$t" /d/qcom_stats/"$t"; do
    if test -r "$f"; then head -n 5 "$f"; break; fi
  done
done
mark log
dmesg 2>/dev/null | grep -Ei 'MYRON64 (gauge|GDSC)|MYRON29 gauge unavailable|invalid IOVA translation|ufshcd.*(reset|timeout|MCQ|abort|error)|PM: suspend (entry|exit)|PM:.*failed|qdss already disabled|MYRON.*(DISARMED|DT_MISMATCH)|MI_PMU|PMU_ERR|Freezing of tasks failed' | tail -n 100
mark end
echo MYRON_CAPTURE_OK
'''
def num(s):
    try: return int(str(s).strip())
    except (TypeError, ValueError): return None
def pick(s, key):
    m = re.search(r"^\s*"+re.escape(key)+r"\s*:\s*(-?\d+)\s*$",s or "",re.M|re.I)
    return int(m[1]) if m else None
def parse(raw):
    fields = re.split(r"^@([A-Za-z0-9_]+)\s*$",raw.replace('\r',''),flags=re.M)
    x = {k:v.strip() for k,v in zip(fields[1::2],fields[2::2])}
    if x.pop("end",None)!="MYRON_CAPTURE_OK": raise ValueError("采集不完整。请检查 ADB 或 su 授权。")
    if 'myron' not in (x.get('device'),x.get('vendor_device')): raise ValueError("设备代号不是 myron，未保存。")
    boot=x.pop("session","")
    count=num(x.pop("boots",""))
    if not boot and count is not None and count>0:
        boot="android-boot:"+str(count)
    x["session_hash"]=hashlib.sha256(boot.encode()).hexdigest()[:16] if boot else None
    x['captured_at']=datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    try: x['elapsed_s']=float(x.get('uptime','').split()[0])
    except (ValueError,IndexError): x['elapsed_s']=None
    x['numbers']={}
    for k,field in (("capacity","level"),("charge_counter","Charge counter"),("temp","temperature")):
        n=num(x.get('battery_'+k))
        if n is None: n=pick(x.get("android_battery"),field)
        x['numbers'][k]=n
    for f in ('success','fail','failed_freeze','failed_suspend','failed_suspend_late','failed_suspend_noirq','failed_resume','failed_resume_early','failed_resume_noirq'):
        n=num(x.get('s_'+f))
        x['numbers'][f]=pick(x.get("suspend_summary"),f) if n is None else n
    for t in ('aosd','cxsd','ddr','apss','modem','adsp','cdsp'):
        x['numbers'][t]=pick(x.get('rpm_'+t),'Count')
        x['numbers'][t+'_ticks']=pick(x.get('rpm_'+t),'Accumulated Duration')
    return x
def compare(a,b):
    if not a.get("session_hash") or not b.get("session_hash"):
        return ["无法确认同一次开机，跳过所有差值。"]
    if a["session_hash"]!=b["session_hash"] or a.get('kernel')!=b.get('kernel'):
        return ["两次采样之间发生重启或内核变化，跳过差值。请保留 pstore。"]
    if a.get('elapsed_s') is None or b.get('elapsed_s') is None:
        return ["无法确认采样顺序，跳过差值。"]
    dt=b["elapsed_s"]-a["elapsed_s"]
    if dt<=0: return ["采样时间异常，跳过差值。"]
    result=[f"内核 {a['kernel']} {a.get('release','')}",f"同次开机，采样间隔 {dt/60:.1f} 分钟（含插拔线、解锁时间）。"]
    def delta(k, counter=True):
        p,q=a['numbers'].get(k),b['numbers'].get(k)
        if p is None or q is None: return "缺数据"
        if counter and q<p: return "计数回退"
        return f"{q-p:+d}"
    result.append(f"Wi-Fi 开关 {a.get('wifi') or '?'} → {b.get('wifi') or '?'}，wlan0 {a.get('wlan') or '?'} → {b.get('wlan') or '?'}")
    result.append(f"电量变化 {delta('capacity',False)} 个百分点，剩余电荷变化 {delta('charge_counter',False)} µAh。")
    result.append(f"系统挂起成功 {delta('success')}，失败 {delta('fail')}，冻结失败 {delta('failed_freeze')}。")
    for t in ('aosd','cxsd','ddr'):
        result.append(f"{t.upper()} 进入次数变化 {delta(t)}，累计时长变化 {delta(t+'_ticks')} ticks。")
    result.append("只比较同一轮的前后快照。无权限或缺少节点时不按零次计算。")
    return result
def check():
    example = "\n@device\nmyron\n@kernel\n6.18.32-myron-android\n@session\nabc\n@uptime\n100.1 88\n@s_success\n22\n@s_fail\n1\n@rpm_aosd\nCount: 12\nAccumulated Duration: 10000\n@battery_capacity\n82\n@android_battery\n   Charge counter: 5600000\n@log\nline\n@end\nMYRON_CAPTURE_OK\n"
    a=parse(example)
    b=parse(example.replace("100.1","1000.1").replace("22\n","26\n").replace("Count: 12","Count: 15").replace("10000\n","12400\n").replace("\n82\n","\n81\n"))
    assert a['numbers']['charge_counter']==5600000 and a['numbers']['capacity']==82
    assert a['numbers']['ddr'] is None and 'session' not in a
    alt=parse(example.replace("@session\nabc","@boots\n25"))
    assert alt["session_hash"] and alt["session_hash"]!=a["session_hash"]
    out='\n'.join(compare(a,b))
    assert 'AOSD 进入次数变化 +3' in out and '+2400 ticks' in out and 'DDR 进入次数变化 缺数据' in out
    assert '成功 +4' in out and '15.0 分钟' in out and '-1 个百分点' in out
    assert '重启' in compare(a,dict(b,session_hash="changed"))[0]
    assert '跳过' in compare(a,dict(b,session_hash=None))[0]
    b['numbers']['aosd']=2
    assert '计数回退' in '\n'.join(compare(a,b))
    for bad in (example.replace("myron\n@kernel","other\n@kernel"),example[:40]):
        try: parse(bad)
        except ValueError: pass
        else: raise AssertionError()
    print("PASS identity, incomplete capture, missing counters, reboot, rollback and deltas")
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--su',action='store_true',help='使用已授权的 su 读取调试统计')
    ap.add_argument('--self-test',action='store_true',help='仅运行离线测试')
    ap.add_argument('--serial',help='多台设备连接时指定 adb 序列号')
    args=ap.parse_args()
    if args.self_test: return check()
    adb=shutil.which('adb') or next((str(x) for x in [BASE/'adb.exe',P.home()/'platform-tools-latest-windows'/'platform-tools'/'adb.exe'] if x.is_file()),None)
    if not adb: raise OSError("未找到 adb，请将脚本放到 platform-tools 目录运行。")
    cmd=[adb]+(['-s',args.serial] if args.serial else [])
    def run(argv,stdin=None):
        r=subprocess.run(cmd+argv,input=stdin,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=35)
        if r.returncode!=0: raise OSError("ADB 命令失败。请确认 USB 调试已授权、只连接一台手机，使用 --su 时确认允许访问。")
        return r.stdout.decode('utf-8',errors='replace').replace('\r','').strip()
    def capture():
        if run(['shell','getprop','ro.product.device'])!='myron' and run(['shell','getprop','ro.product.vendor.device'])!='myron':
            raise ValueError("当前连接的设备代号不符。")
        raw=run(['shell','-T']+(['su','-c','sh'] if args.su else ['sh']),REMOTE.encode())
        return parse(raw)
    print("请先选好 Wi-Fi 开关状态。本程序只读，不改手机设置，不写入分区。")
    a=capture()
    here=BASE/("myron-standby-"+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    here.mkdir(exist_ok=False)
    def save(n,v): (here/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    save('before.json',a)
    print(a.get('kernel','?'),a.get('release',''),"第一份快照已保存。")
    if a['numbers']['aosd'] is None: print("当前未读到 AOSD。其他可用计数仍会保存。")
    print("拔掉 USB，熄屏至少 15 分钟。测试中无需连接电脑。")
    while True:
        input("重新连接原手机、确认 ADB 可用后按回车采集第二份快照。")
        try: b=capture()
        except (ValueError,OSError,subprocess.TimeoutExpired) as e:
            print("读取失败，可重新连接后再试。",type(e).__name__)
            continue
        break
    save('after.json',b)
    summary='\n'.join(compare(a,b))+'\n'
    (here/'summary.txt').write_text(summary,encoding='utf-8-sig')
    dest=here.with_suffix(".zip")
    with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED) as z:
        for name in ['before.json','after.json','summary.txt']: z.write(here/name,name)
    print(summary,"结果已保存到",dest)
if __name__=='__main__':
    try: main()
    except (OSError,ValueError,subprocess.TimeoutExpired,EOFError,KeyboardInterrupt) as e:
        print("采集未完成。",e)
        sys.exit(1)
