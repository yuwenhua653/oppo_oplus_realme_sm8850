from pathlib import Path
import re, sys

def config(path):
    out={}
    for line in Path(path).read_text().splitlines():
        if line.startswith('CONFIG_'):
            key,value=line.split('=',1);out[key]=value
        elif (m:=re.fullmatch(r'# (CONFIG_\w+) is not set',line)):
            out[m[1]]='n'
    return out
base, actual, fragment=map(config,sys.argv[1:])
for key,value in fragment.items():
    assert actual.get(key,'n')==value,(key,value,actual.get(key))
for key,value in base.items():
    if key not in fragment:
        assert actual.get(key,'n')==value,('unexpected baseline change',key,value,actual.get(key))
for key in ('CONFIG_RUST','CONFIG_CFI_CLANG','CONFIG_MODVERSIONS','CONFIG_DEBUG_INFO_BTF','CONFIG_DEBUG_INFO_BTF_MODULES','CONFIG_MODULE_SIG'):
    assert actual.get(key)=='y',(key,actual.get(key))
assert actual.get('CONFIG_MYRON_IC_FIRMWARE_PROGRAMMING','n')=='n'
print('PASS all explicit wired choices and unchanged production Rust/CFI/modversions/BTF/signing; firmware programming disabled')
