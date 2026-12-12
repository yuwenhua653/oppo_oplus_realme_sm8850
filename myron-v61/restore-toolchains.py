"""Restore pinned compilers; transient fetch failures never publish partial trees."""
from pathlib import Path
import concurrent.futures
import http.client
import tarfile
import tempfile
import time
import urllib.error
import urllib.request

B = Path.cwd() / 'toolchains'
sources = [
    ('clang', 'https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+archive/4a7d0a5e443c27d8f68fbd46abfab464e1355a69/clang-r584948c.tar.gz'),
    ('rust', 'https://android.googlesource.com/platform/prebuilts/rust-toolchain/linux-x86/+archive/16d555e47baf081415bdae348e9c86e7f63e57d7/1.93.1.tar.gz'),
]

def get(spec):
    name, url = spec
    dest = B / name
    B.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        marker = dest / 'RESTORED_FROM'
        if marker.is_file() and marker.read_text().strip() == url:
            print('PASS', name, 'already restored from pinned source', flush=True)
            return
        raise RuntimeError(f'{name}: refusing to reuse an incomplete compiler tree')
    for attempt in range(1, 7):
        try:
            with tempfile.TemporaryDirectory(prefix=f'.{name}-download-', dir=B) as tmp:
                stage = Path(tmp) / 'tree'
                stage.mkdir()
                total = 0
                next_report = 256 * 1024 * 1024
                with urllib.request.urlopen(url, timeout=120) as response:
                    with tarfile.open(fileobj=response, mode='r|gz') as archive:
                        for member in archive:
                            parts = Path(member.name).parts
                            if not parts or parts[0] not in ('bin', 'lib', 'lib64', 'include', 'VERSION', 'AndroidVersion.txt'):
                                continue
                            if '..' in parts or Path(member.name).is_absolute():
                                raise ValueError(member.name)
                            archive.extract(member, stage, filter='data')
                            total += member.size
                            if total >= next_report:
                                print(name, 'extracted MiB', total // 1048576, flush=True)
                                next_report += 256 * 1024 * 1024
                binary = stage / 'bin' / ('clang' if name == 'clang' else 'rustc')
                if not binary.is_file():
                    raise tarfile.ReadError(f'{name}: archive lacks compiler executable')
                (stage / 'RESTORED_FROM').write_text(url + '\n')
                stage.rename(dest)
                print('PASS', name, 'extracted bytes', total, flush=True)
                return
        except urllib.error.HTTPError as error:
            if error.code not in (408, 429, 500, 502, 503, 504):
                raise
            reason = f'HTTP {error.code}'
        except (urllib.error.URLError, TimeoutError, ConnectionError, EOFError, http.client.IncompleteRead, tarfile.ReadError) as error:
            reason = type(error).__name__
        if attempt == 6:
            raise RuntimeError(f'{name}: download failed after {attempt} attempts ({reason})')
        delay = min(5 * 2 ** (attempt - 1), 30)
        print(name, f'attempt {attempt} failed ({reason}); retry in {delay}s', flush=True)
        time.sleep(delay)

if __name__ == '__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(get, sources))
