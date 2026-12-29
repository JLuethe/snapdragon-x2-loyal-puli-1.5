from pathlib import Path
import datetime, os, subprocess, time

SNAPSHOT = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) / "puli-thermal.sample"

def clock():
    return time.clock_gettime(time.CLOCK_BOOTTIME)

def read_sensors(paths):
    values = {}
    for path in paths:
        try:
            values[path] = int(path.read_text())
        except (OSError, ValueError):
            continue
    return values

def action(t):
    if t >= 80000: return "suspend"
    if t >= 75000: return "warn"
    return "ok"

def main():
    zones = list(Path('/sys/class/thermal').glob('thermal_zone*/temp'))
    drives = [p for p in Path('/sys/class/hwmon').glob('hwmon*/temp*_input') if (p.parent/'name').read_text().strip() == 'nvme']
    end=float(os.environ.get("PULI_END", time.time()+8*3600))
    next_tick=clock()
    next_drive=0
    temporary=SNAPSHOT.with_suffix(".tmp")
    last=0
    report=0
    peak=0
    while time.time()<end:
        tick=clock()
        temps=read_sensors(zones)
        if max(next_tick,tick)>=next_drive:
            storage=read_sensors(drives)
            next_drive=next_tick+5
        temps.update(storage)
        if not temps: raise RuntimeError('No sensors')
        p=max(temps,key=temps.get)
        t=temps[p]
        temporary.write_text(f"{tick} {len(temps)} {t}\n")
        temporary.replace(SNAPSHOT)
        peak=max(t,peak)
        now=time.time()
        a=action(t)
        if now>=report or a!='ok':
            print(datetime.datetime.now(),len(temps),p,t/1000,'peak',peak/1000,a,flush=True)
            report=now+60
        if a!='ok' and now-last>60:
            subprocess.Popen(['notify-send','-u','critical','Temperature warning',f'{t/1000:.1f}°C. Sleep requested at 80°C.'])
            last=now
        if a=='suspend':
            subprocess.run(['systemctl','suspend'],check=False)
            time.sleep(5)
        next_tick+=1
        if next_tick < clock():
            next_tick=clock()
        time.sleep(max(0,next_tick-clock()))
if __name__=='__main__': main()
