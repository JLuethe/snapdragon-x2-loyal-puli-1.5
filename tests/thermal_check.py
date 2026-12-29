"""Validate monitor timing and stop thresholds without hardware or suspend."""
import tempfile
from pathlib import Path
from unittest.mock import patch
import guard
import thermal

with tempfile.TemporaryDirectory() as tmp:
    sample = Path(tmp)/"sample"
    tick = 0
    calls = []
    def advance(delay):
        global tick
        tick += delay
    def sensors(paths):
        calls.append((tick, paths))
        return {paths[0]: 39000}
    with patch.object(thermal, 'SNAPSHOT', sample), patch.object(thermal, 'clock', lambda: tick), \
         patch.object(thermal.time, 'time', lambda: tick), patch.object(thermal.time, 'sleep', advance), \
         patch.object(thermal, 'read_sensors', sensors), patch.dict(thermal.os.environ, PULI_END='11'), \
         patch.object(Path, 'glob', side_effect=[[Path('soc')], [Path('ssd')]]), patch.object(Path,'read_text',return_value='nvme'):
        thermal.main()
    assert [t for t,p in calls if p == [Path('soc')]] == list(range(11))
    assert [t for t,p in calls if p == [Path('ssd')]] == [0,5,10]
    with patch.object(guard,'SNAPSHOT',sample), patch.object(guard,'clock',lambda: 10):
        for data in ['10 105 70000','7 105 40000','10 1 40000']:
            sample.write_text(data)
            try:
                guard.check()
            except RuntimeError:
                continue
            raise AssertionError(data)
assert [thermal.action(t) for t in [74999,75000,79999,80000]] == ['ok','warn','warn','suspend']
print('Polling intervals, stale data and thermal thresholds passed')
