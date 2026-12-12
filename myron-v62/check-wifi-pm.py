"""Reject a successful build that selected stub CNSS fast suspend methods."""
from pathlib import Path
import subprocess
import sys

provider, client = map(Path, sys.argv[1:])
for obj, option in ((provider, '--defined-only'), (client, '--undefined-only')):
    symbols = subprocess.check_output(['llvm-nm', option, str(obj)], text=True)
    names = {line.split()[-1] for line in symbols.splitlines() if line.strip()}
    for required in ('mhi_pm_drv_suspend', 'mhi_pm_drv_resume',
                     'mhi_device_get_active_atomic', 'mhi_device_put_no_access'):
        if required not in names:
            raise SystemExit(f'{obj} {option} missing {required}')
print('PASS native WiFi DRV suspend and resume defined by MHI and imported by CNSS')
print('PASS active wake and no-access release defined by MHI and imported by CNSS')
