"""Package six standard Kbuild outputs as a kernel-pinned KernelSU test module."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

release = "6.12.118-gb5ed8bcc4a5a-yuzuli"
names = ["mi_thermal_interface", "qcom-spmi-temp-alarm", "qti_dynamic_hw_trip",
         "qti_cpufreq_cdev", "qti_devfreq_cdev", "qti_userspace_cdev"]
out = Path("out")
stage = Path("thermal-module")
stage.mkdir()
for path in Path(".github/myron-thermal").iterdir():
    if path.name != "package.py":
        shutil.copy2(path, stage / path.name)
(stage / "skip_mount").touch()
(stage / "modules").mkdir()
entries = {}
for name in names:
    matches = list(out.rglob(name + ".ko"))
    assert len(matches) == 1, (name, matches)
    path = matches[0]
    def field(key):
        return subprocess.check_output(["modinfo", "-F", key, str(path)], text=True).strip()
    assert field("vermagic").split()[0] == release, (name, field("vermagic"))
    assert field("name") == name.replace("-", "_"), (name, field("name"))
    deps = [d.replace("-", "_") for d in field("depends").split(",") if d]
    entries[field("name")] = (path.name, deps)
    shutil.copy2(path, stage / "modules" / path.name)
ordered = []
pending = dict(entries)
while pending:
    ready = [name for name, (_, deps) in pending.items() if not set(deps) & pending.keys()]
    assert ready, "Thermal module dependency cycle"
    for name in ready:
        file, deps = pending.pop(name)
        ordered.append(f"{file}|{name}|{' '.join(deps)}\n")
(stage / "module-order.txt").write_text("".join(ordered))
(stage / "build-info.json").write_text(json.dumps({
    "kernel_commit": os.environ["KERNEL_COMMIT"],
    "ksu_commit": os.environ["KSU_COMMIT"],
    "workflow_commit": os.environ["GITHUB_SHA"],
    "run_id": os.environ["GITHUB_RUN_ID"],
    "kernel_release": release,
    "config_sha256": hashlib.sha256((out / ".config").read_bytes()).hexdigest(),
    "scope": "Missing modules only; no PMIC LITE source update or ROM SELinux fix",
}, indent=2) + "\n")
# KernelSU removes customize.sh after installation. Only retained files belong
# in the runtime manifest; otherwise the first boot rejects its own payload.
files = sorted(p for p in stage.rglob("*") if p.is_file() and p.name != "customize.sh")
(stage / "SHA256SUMS").write_text("".join(
    f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(stage)}\n" for p in files))
target = Path("dist/myron-thermal-modules-b5ed8bcc-v1.zip")
target.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(stage.rglob("*")):
        if path.is_file():
            archive.write(path, path.relative_to(stage))
with zipfile.ZipFile(target) as archive:
    assert archive.testzip() is None
    assert sum(n.endswith(".ko") for n in archive.namelist()) == 6
print("".join(ordered))
print(hashlib.sha256(target.read_bytes()).hexdigest(), target)
