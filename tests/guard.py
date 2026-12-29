"""Run one local validation at a time on the A16. Stop on heat or storage faults."""
from pathlib import Path
import contextlib,os,signal,subprocess,sys,time,resource,fcntl

from thermal import SNAPSHOT, clock

pci=list(Path('/sys/bus/pci/devices').glob('0005:*/aer_dev_*'))
fs=list(Path('/sys/fs/btrfs').glob('*/devinfo/*/error_stats'))
def check_pci():
    if len(pci)<6 or any(int(l.split()[-1]) for p in pci for l in p.read_text().splitlines() if l.startswith('TOTAL')): raise RuntimeError('PCIe error or missing telemetry')
def check():
    stamp,count,temperature=SNAPSHOT.read_text().split()
    if not 0<=clock()-float(stamp)<3 or int(count)<36:
        raise RuntimeError("Missing or stale temperature data")
    if int(temperature)>=70000:
        raise RuntimeError(f"thermal stop: {temperature}")
    if any(int(l.split()[-1]) for p in fs for l in p.read_text().splitlines()): raise RuntimeError('Btrfs error')
    if not any(p.read_text().strip()=='1' for p in Path('/sys/class/power_supply').glob('qcom-battmgr-*/online')): raise RuntimeError('AC disconnected')
    mem={l.split(':')[0]:int(l.split()[1]) for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith(('MemAvailable:','SwapFree:'))}
    if mem['MemAvailable']<8*1024**2: raise RuntimeError('memory stop')
    return int(temperature)/1000,mem
def check_bus(since):
    messages=subprocess.check_output(
        ['journalctl','-b','-k','-p','warning','--since',f'@{since}',
         '--no-pager','--quiet','-o','cat'],text=True,timeout=1)
    if 'a84000.i2c' in messages or 'a00000.dma-controller' in messages:
        raise RuntimeError('Embedded controller bus warning. Stop validation.')
def desktop():
    if subprocess.check_output(['powerprofilesctl','get'],text=True,timeout=2).strip()!='power-saver':
        raise RuntimeError('power saver required')
    subprocess.run(['hyprctl','monitors','-j'],stdout=subprocess.DEVNULL,timeout=2,check=True)
    subprocess.run(['systemctl','--user','is-active','--quiet','puli-thermal'],check=True)
if __name__=='__main__':
    Path('build').mkdir(exist_ok=True)
    publishing=len(sys.argv)>2 and sys.argv[2]=='scripts/publish-release.py'
    lock=open('build/publish.lock' if publishing else 'build/validation.lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    desktop()
    since=int(time.time())-60
    check_bus(since)
    next_bus_check=time.monotonic()+2
    check_pci()
    next_pci=clock()+5
    peak,mem=check()
    print('Before',peak,mem,file=sys.stderr,flush=True)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    os.nice(10)
    start=time.monotonic()
    p=subprocess.Popen(sys.argv[1:],start_new_session=True,env=dict(os.environ,OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='1'))
    try:
        while p.poll() is None:
            peak=max(peak,check()[0])
            if clock()>=next_pci:
                check_pci()
                next_pci=clock()+5
            if time.monotonic()>=next_bus_check:
                check_bus(since)
                next_bus_check=time.monotonic()+2
            if time.monotonic()-start>(14400 if publishing else 300): raise TimeoutError()
            time.sleep(.2)
    finally:
        if p.poll() is None:
            # Stop the whole group even if the launcher exits before its server.
            with contextlib.suppress(ProcessLookupError):
                os.killpg(p.pid,signal.SIGTERM)
                time.sleep(.25)
                os.killpg(p.pid,signal.SIGKILL)
            p.wait()
    desktop()
    check_bus(since)
    check_pci()
    after=check()
    peak=max(peak,after[0])
    usage=resource.getrusage(resource.RUSAGE_CHILDREN)
    print('minor_faults',usage.ru_minflt,'major_faults',usage.ru_majflt,file=sys.stderr)
    print('After',after,'peak C',peak,'peak RSS KiB',usage.ru_maxrss,file=sys.stderr)
    sys.exit(p.returncode)
