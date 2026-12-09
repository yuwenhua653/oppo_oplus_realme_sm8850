from pathlib import Path
import concurrent.futures,tarfile,urllib.request
B=Path.cwd()/'toolchains'
sources=[('clang','https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+archive/4a7d0a5e443c27d8f68fbd46abfab464e1355a69/clang-r584948c.tar.gz'),('rust','https://android.googlesource.com/platform/prebuilts/rust-toolchain/linux-x86/+archive/16d555e47baf081415bdae348e9c86e7f63e57d7/1.93.1.tar.gz')]
def get(spec):
 name,url=spec;dest=B/name;dest.mkdir(parents=True,exist_ok=True)
 total=0;next_report=256*1024*1024
 with urllib.request.urlopen(url,timeout=60) as r:
  with tarfile.open(fileobj=r,mode='r|gz') as t:
   for member in t:
    parts=Path(member.name).parts
    if not parts or parts[0] not in ['bin','lib','lib64','include','VERSION','AndroidVersion.txt']:continue
    if '..' in parts or Path(member.name).is_absolute():raise ValueError(member.name)
    t.extract(member,dest,filter='data');total+=member.size
    if total>=next_report:
     print(name,'extracted MiB',total//1048576,flush=True);next_report+=256*1024*1024
 (dest/'RESTORED_FROM').write_text(url+'\n')
 print('PASS',name,'extracted bytes',total,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(get,sources))
