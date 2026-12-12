#!/usr/bin/env python3
"""Build a no-server visual preview; never modify the release candidate."""
import hashlib
from pathlib import Path
import sys

root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=False)
def blob(b):
    return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
expected={'gallery.html':'1bb785bd1527f3d5718031e71239e56e6f5f96d6','flagella-motion.html':'fb775210277f1303eee3f2e89a5e23aafc87c2aa'}
for name,h in expected.items():
    b=(root/name).read_bytes()
    if blob(b)!=h: raise ValueError(f'Unexpected RC1 {name}')
    (out/name).write_bytes(b)
science=b''.join((root/'research-data'/f'part-{i}.txt').read_bytes() for i in range(8))
assert len(science.decode('utf-8'))==4893307 and science.endswith(b'</script></body></html>\n')
(out/'research.html').write_bytes(science)
(out/'START.html').write_text("""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Портрет невидимки · RC1 предпросмотр</title><style>
*{box-sizing:border-box}body{margin:0;background:#0a1119;color:#edf6f5;font:16px/1.55 system-ui,sans-serif}main{max-width:760px;margin:0 auto;padding:clamp(18px,5vw,40px)}h1{font-size:clamp(28px,6vw,48px);line-height:1.12;margin:12px 0}small{color:#94d9cb;letter-spacing:.08em}.link{display:block;border:1px solid #38545b;border-radius:12px;background:#142730;color:#e6f5f2;text-decoration:none;padding:17px 20px;margin:12px 0}.link:hover,.link:focus-visible{border-color:#8ce3d6;outline:2px solid #8ce3d6}strong{display:block;font-size:19px}.hint{color:#b4c6ca;font-size:14px}</style></head><body><main><small>V0.14-RC1 · ЛОКАЛЬНЫЙ ПРЕДПРОСМОТР</small><h1>Портрет невидимки</h1><p><i>Helicobacter pylori</i> · Искусство выживания</p><p>Открывайте разделы в отдельных вкладках. Сервер и Python не нужны для этого визуального варианта.</p><a class="link" href="research.html" target="_blank" rel="noopener"><strong>1. Строение и функции</strong>Четыре главы, анатомия, экскурсия</a><a class="link" href="gallery.html" target="_blank" rel="noopener"><strong>2. Внешний вид и среда</strong>Освещение, портрет, среда и экспорт GLB</a><a class="link" href="flagella-motion.html" target="_blank" rel="noopener"><strong>3. Схема вращения филамента</strong>Запуск, пауза, сброс</a><p class="hint">Это визуальная копия RC1 без исходной HTTP-оболочки и сетевого загрузчика: научная страница собрана из исходных восьми частей, галерея и схема сохранены побайтово. Навигация единого экспоната, retry, режим показа оболочки и сетевые ошибки проверяются в полном HTTP-архиве. Основной сайт не обновлён.</p></main></body></html>
""",encoding='utf-8')
(out/'README.txt').write_text('Распакуйте ВСЕ файлы в одну папку. Откройте START.html в Chrome или Edge на компьютере. Разделы открываются в новых вкладках. Это визуальный предпросмотр, не полная HTTP-сборка; на мобильных локальные файлы могут ограничиваться браузером. Для проверки оболочки используйте исходный RC1 архив.\\n'.replace('\\n','\n'),encoding='utf-8')
print('OFFLINE_SHA256='+hashlib.sha256(science).hexdigest())
