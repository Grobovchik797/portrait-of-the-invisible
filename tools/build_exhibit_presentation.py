#!/usr/bin/env python3
"""Standalone preview uses the actual stage-4 index, with a local srcdoc adapter."""
import hashlib,base64,json,sys
from pathlib import Path
out=Path(sys.argv[1])
science=b''.join(Path(f'research-data/part-{i}.txt').read_bytes() for i in range(8))
assert hashlib.sha256(science).hexdigest()=='201db8528e343adc6a3b98843d5a45e381f4022c0db0762f98c5e718a2a2c999'
labels=[('Портрет невидимки — H. pylori · 0.10', 'Портрет невидимки — H. pylori'), ('Конкурсная сборка · 0.10', 'Интерактивная модель'), (' · версия 0.10', ''), ('Паспорт экспоната / 0.10', 'Паспорт экспоната')]
for a,b in labels:
    assert science.count(a.encode())==1
    science=science.replace(a.encode(),b.encode(),1)
bridge="""<script>document.addEventListener('click',function(e){const a=e.target.closest('a');if(!a)return;const mode={'gallery.html':'art','flagella-motion.html':'motion','research.html':'science'}[a.getAttribute('href')];if(mode){e.preventDefault();parent.postMessage({previewMode:mode},'*')}},true);</script>"""
def embed(name):
    t=Path(name).read_text(encoding='utf-8')
    assert t.count('</body>')==1
    return t.replace('</body>',bridge+'</body>').encode()
pages={k:base64.b64encode(v).decode() for k,v in {'science':science,'art':embed('gallery.html'),'motion':embed('flagella-motion.html')}.items()}
s=Path('index.html').read_text(encoding='utf-8')
def replace(old,new):
    global s
    assert s.count(old)==1,old[:80]
    s=s.replace(old,new,1)

replace('src="gallery.html" title=','title=')
replace('let pending=null;','let pending=null,localMode=null;const PAGES='+json.dumps(pages,separators=(',',':'))+';')
start=s.index('function frameMode(){')
end=s.index('function renderMode(mode)',start)
s=s[:start]+"function frameMode(){return localMode==='motion'?null:localMode;}\n"+s[end:]
replace("frame.src=mode==='art'?'gallery.html':'research.html';","localMode=mode;frame.srcdoc=new TextDecoder().decode(Uint8Array.from(atob(PAGES[mode]),c=>c.charCodeAt(0)));")
replace("frame.addEventListener('load',syncFrame);syncFrame();","frame.addEventListener('load',syncFrame);syncFrame();")
# exact no-op anchor check above: use adapter for internal links
replace("document.addEventListener('keydown',onEscape,true);\n})();","""document.addEventListener('keydown',onEscape,true);
window.addEventListener('message',e=>{if(e.source!==frame.contentWindow||!e.data||typeof e.data.previewMode!=='string')return;const mode=e.data.previewMode;if(mode==='art'||mode==='science'){pending=null;show(mode)}else if(mode==='motion'){pending=null;localMode='motion';frame.title='Схема внутреннего филамента';frame.srcdoc=new TextDecoder().decode(Uint8Array.from(atob(PAGES.motion),c=>c.charCodeAt(0)))}});show('art');
})();""")
out.write_text(s,encoding='utf-8')
print('PREVIEW_SHA256='+hashlib.sha256(out.read_bytes()).hexdigest())
