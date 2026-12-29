from pathlib import Path
import time,subprocess,datetime
def action(t):
    if t >= 80000: return "suspend"
    if t >= 75000: return "warn"
    return "ok"

def main():
    zones = list(Path('/sys/class/thermal').glob('thermal_zone*/temp'))
    zones += [p for p in Path('/sys/class/hwmon').glob('hwmon*/temp*_input') if (p.parent/'name').read_text().strip() in ('nvme','asus_glymur_ec')]
    end=time.time()+8*3600
    last=0
    report=0
    peak=0
    while time.time()<end:
        temps={}
        for p in zones:
            try: temps[p]=int(p.read_text())
            except (OSError,ValueError): pass
        if not temps: raise RuntimeError('No sensors')
        p=max(temps,key=temps.get)
        t=temps[p]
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
        time.sleep(2)
if __name__=='__main__': main()
