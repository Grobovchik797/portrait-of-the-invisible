#!/usr/bin/env python3
"""Stage 4 mobile polish, CSS only; preserve all renderer and model bytes."""
from pathlib import Path
import hashlib
p=Path('gallery.html')
raw=p.read_bytes()
def blob(b): return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
assert blob(raw)=='70c325d133cc8b9d4d353a5ebd4d7a8810ea8f3e'
lines=raw.splitlines(keepends=True)
assert len(lines)==20
anchor=b'</style></head><body>'
css=b'@media(max-width:850px),(max-height:460px){.motion-panel{display:flex;flex-direction:column}.motion-panel>.eyebrow{display:none}.motion-panel h2{order:-2;margin:0 0 6px;font-size:16px}.motion-actions{order:-1;margin:0 0 8px}}@media(max-width:430px){.stage{height:clamp(220px,42vh,480px)}}'
assert lines[1].count(anchor)==1
lines[1]=lines[1].replace(anchor,css+anchor)
out=b''.join(lines)
assert out.splitlines(keepends=True)[2:]==raw.splitlines(keepends=True)[2:]
p.write_bytes(out)
print('MOBILE_GALLERY_BLOB='+blob(out))
