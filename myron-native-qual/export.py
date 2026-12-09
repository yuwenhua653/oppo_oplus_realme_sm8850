from pathlib import Path
import hashlib,json,shutil,subprocess
B=Path.cwd();K=B/'out/kernel';G=B/'out/graph';D=B/'dist/myron-native-wired-qualification'
D.mkdir();shutil.copytree(B/'logs',D/'validation')
for src,dst in [(K/'.config',D/'kernel.config'),(K/'Module.symvers',D/'Module.symvers'),(G/'modules.load',D/'modules.load')]:shutil.copyfile(src,dst)
manifest={'profile':'native wired plus mi_fp qualification','kernel_commit':subprocess.check_output(['git','-C','kernel','rev-parse','HEAD'],text=True).strip(),'build':51,'module_count':len((G/'modules.load').read_text().split()),'flashable':False,'physical_charging':'unverified','physical_fingerprint':'unverified','next_gate':'full hardware provider and final image rebuild, retained r5 DTBO plus wired overlay validation, then handset protection and charging tests'}
(D/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(D/'README.txt').write_text('Production-configuration compile/link/CRC/QEMU evidence only. No flashable images or standalone module replacements. No physical charging, thermal protection, fingerprint enrollment or authentication is established by QEMU.\n')
(D/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(D).as_posix()+'\n' for p in sorted(D.rglob('*')) if p.is_file()))
subprocess.run(['tar','--zstd','-cf',str(B/'dist/myron-native-wired-qualification.tar.zst'),'-C',str(D.parent),D.name],check=True)
print('PASS exported native qualification evidence; no flashable images or private signing keys')
