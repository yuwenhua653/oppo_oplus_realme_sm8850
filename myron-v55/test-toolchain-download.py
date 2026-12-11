from pathlib import Path
import importlib.util, io, tarfile, tempfile, urllib.error
from unittest.mock import patch
spec = importlib.util.spec_from_file_location('restore', Path(__file__).with_name('restore-toolchains.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
b = io.BytesIO()
with tarfile.open(fileobj=b, mode='w:gz') as t:
    info=tarfile.TarInfo('bin/clang'); info.size=4; t.addfile(info, io.BytesIO(b'test'))
archive=b.getvalue()
with tempfile.TemporaryDirectory() as tmp:
    m.B=Path(tmp)
    with patch.object(m.urllib.request,'urlopen',side_effect=[urllib.error.HTTPError('url',503,'unavailable',{},None),io.BytesIO(archive)]), patch.object(m.time,'sleep') as sleep:
        m.get(('clang','pinned-url'))
        assert sleep.call_count==1
    assert (m.B/'clang/bin/clang').read_bytes()==b'test'
    assert (m.B/'clang/RESTORED_FROM').read_text()=='pinned-url\n'
    assert not list(m.B.glob('.clang-download-*'))
    with patch.object(m.urllib.request,'urlopen') as open_url:
        m.get(('clang','pinned-url'));open_url.assert_not_called()
    with patch.object(m.urllib.request,'urlopen',side_effect=urllib.error.HTTPError('url',404,'missing',{},None)), patch.object(m.time,'sleep') as sleep:
        try:m.get(('rust','missing-url'))
        except urllib.error.HTTPError:pass
        else:raise AssertionError('404 was accepted')
        sleep.assert_not_called()
    assert not (m.B/'rust').exists()
    assert not list(m.B.glob('.rust-download-*'))
    m.B=m.B/'retry'
    with patch.object(m.urllib.request,'urlopen',side_effect=[io.BytesIO(b'bad archive'),io.BytesIO(archive)]), patch.object(m.time,'sleep'):
        m.get(('clang','retry-url'))
    assert (m.B/'clang/bin/clang').is_file()
    assert not list(m.B.glob('.clang-download-*'))
print('PASS compiler HTTP 503 retry, corrupt archive retry, atomic publication, cache identity and permanent HTTP error cleanup')
