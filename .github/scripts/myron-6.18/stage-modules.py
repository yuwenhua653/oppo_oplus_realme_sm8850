"""Stage the Android module manifest and its complete loadable dependency closure."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess


def modinfo(module, field):
    return subprocess.check_output(["modinfo", "-F", field, str(module)], text=True).strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("installed", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("release")
    args = parser.parse_args()
    src = args.installed / "lib/modules" / args.release
    flat = args.output / "lib/modules"
    flat.mkdir(parents=True)
    available = {p.stem.replace("-", "_"): p for p in src.rglob("*.ko")}
    included = {}
    visiting = set()

    def include(name):
        name = name.replace("-", "_")
        if name in included:
            return
        if name in visiting:
            raise ValueError(f"dependency cycle at {name}")
        visiting.add(name)
        module = available[name]
        if not modinfo(module, "vermagic").startswith(args.release + " "):
            raise ValueError(f"incorrect release on {module.name}")
        if not modinfo(module, "signer"):
            raise ValueError(f"unsigned {module.name}")
        deps = [d for d in modinfo(module, "depends").split(",") if d]
        for dependency in deps:
            include(dependency)
        visiting.remove(name)
        shutil.copyfile(module, flat / module.name)
        included[name] = module

    for name in ("socinfo", "zram"):
        include(name)
    # Android does not use depmod's version-directory prefix. Keep flat relative paths.
    dep = []
    aliases = []
    soft = []
    for name, module in included.items():
        deps = [included[d.replace("-", "_")].name for d in modinfo(module, "depends").split(",") if d]
        dep.append(f"{module.name}: " + " ".join(deps))
        aliases.extend(f"alias {alias} {name}" for alias in modinfo(module, "alias").splitlines())
        soft.extend(f"softdep {name} {value}" for value in modinfo(module, "softdep").splitlines())
        print(module.name, hashlib.sha256(module.read_bytes()).hexdigest(), "deps", deps, flush=True)
    for filename, lines in (("modules.load", [p.stem for p in included.values()]), ("modules.dep", dep),
                            ("modules.alias", aliases), ("modules.softdep", soft),
                            ("modules.options", [])):
        (flat / filename).write_text("".join(line.rstrip() + "\n" for line in lines))


if __name__ == "__main__":
    main()
