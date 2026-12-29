"""Exercise launcher selection with a stubbed server and tiny local files."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import runpy
import tempfile
from unittest.mock import patch

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
    home=Path(td)
    server=home/'x2-runtime/build/bin/llama-server'
    server.parent.mkdir(parents=True)
    server.touch()
    f=home/'Loyal-Puli-1.5-30B-Q2_X2.gguf'
    f.write_bytes(b'test')
    meta={'bytes':4,'sha256':hashlib.sha256(b'test').hexdigest(),'tensors':312}
    f.with_suffix('.json').write_text(json.dumps(meta))
    for good in [True, False]:
        if not good: f.write_bytes(b'bad!')
        with patch.dict('os.environ',{'PULI_HOME':td}), patch('sys.argv',['puli','--mode','x2','--serve']), \
             patch('os.execve',side_effect=SystemExit(0)) as execve, contextlib.redirect_stderr(io.StringIO()):
            try: runpy.run_path(str(root/'puli'),run_name='__main__')
            except SystemExit as e: assert e.code==(0 if good else 2)
            assert execve.called==good
            if good:
                file,cmd,env=execve.call_args.args
                assert file==server and f in cmd and env['LD_LIBRARY_PATH']==str(server.parent)
print('Launcher selected private runtime and refused corrupt model')
