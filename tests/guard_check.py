"""Non-heating fault injection for the local PCIe and power checks."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import guard

def rejected(fn):
    try:
        fn()
    except RuntimeError:
        return
    raise AssertionError('expected validation stop')

with TemporaryDirectory() as tmp:
    root=Path(tmp)
    files=[]
    for device in ('0005:00:00.0','0005:01:00.0'):
        folder=root/device
        folder.mkdir()
        for name,counter in [('correctable','COR'),('fatal','FATAL'),('nonfatal','NONFATAL')]:
            p=folder/('aer_dev_'+name)
            files.append(p)
            p.write_text(f'TOTAL_ERR_{counter} 0\n')
    with patch.object(guard,'pci',files),patch.object(guard,'rx',0):
        guard.check_pci()
        for file in files:
            old=file.read_text()
            file.write_text(old.replace(' 0',' 1'))
            rejected(guard.check_pci)
            file.write_text(old)
        files[0].write_text('RxErr 3\nTOTAL_ERR_COR 3\n')
        rejected(guard.check_pci)
        with patch.object(guard,'rx',3):
            guard.check_pci()
            for rx,total in [(3,4),(4,4),(2,3),(0,0)]:
                files[0].write_text(f'RxErr {rx}\nTOTAL_ERR_COR {total}\n')
                rejected(guard.check_pci)
        files[0].write_text('TOTAL_ERR_COR 0\n')
        files.pop()
        rejected(guard.check_pci)
    stamp=root/'sample'
    stamp.write_text('1 105 40000')
    with patch.object(guard,'SNAPSHOT',stamp),patch.object(guard,'clock',lambda:1), \
         patch.object(guard,'plugged',lambda:False),patch.object(guard,'fs',[]):
        rejected(guard.check)
print('PCIe counter changes, missing files and unplugged inference rejected')
