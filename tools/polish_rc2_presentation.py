#!/usr/bin/env python3
"""Presentation copy only. Do not modify the scientific data or renderer."""
import hashlib,json
from pathlib import Path
def blob(b): return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def patch(path,expected,edits):
    p=Path(path);raw=p.read_bytes()
    assert blob(raw)==expected,path
    s=raw.decode()
    for a,b in edits:
        assert s.count(a)==1,(path,a[:80])
        s=s.replace(a,b,1)
    p.write_bytes(s.encode())
    print(path,blob(p.read_bytes()))
    return raw,p.read_bytes()
science_edits=[
 ('Портрет невидимки — H. pylori · 0.10','Портрет невидимки — H. pylori'),
 ('Конкурсная сборка · 0.10','Интерактивная модель'),
 (' · версия 0.10',''),
 ('Паспорт экспоната / 0.10','Паспорт экспоната')]
patch('index.html','edf5e233457fae51f84e1b0d2379c8837bccb8cb',[
 ('V0.14-RC2 · кандидат на выпуск','Интерактивный экспонат')])
old,new=patch('gallery.html','6d0f39b95c89aa3703131fd650d4267aa0d1c18b',[
 ('V0.14-RC2 · этап 4','Интерактивная модель'),
 ('художественного рельефа и анимации RC2.','художественного рельефа и анимации.'),
 ("' RC2: рельеф поверхности и толщина жгутиков условны; геометрия исходного GLB не изменена. Исходный GLB и исходный рендер не содержат художественной доработки. Движение жгутиков — условная обратимая волна, не биофизическая симуляция.'","' Цвет, рельеф, толщина и движение жгутиков условны; исходный GLB остаётся статическим.'"),
 ('Научная модель сохранена. Художественная реконструкция не является измеренной микрофотографией.','Художественная реконструкция не является микрофотографией.')])
assert old.splitlines(keepends=True)[3]==new.splitlines(keepends=True)[3]
assert all(a==b for i,(a,b) in enumerate(zip(old.splitlines(),new.splitlines())) if i not in (1,16))
patch('flagella-motion.html','fb775210277f1303eee3f2e89a5e23aafc87c2aa',[
 ('Трёхмерная модель и скачиваемые GLB остаются статическими.','В галерее движение оболочек показано отдельно, условной волной. Скачиваемые исходные GLB остаются статическими.')])
# Source research data stays byte-identical. Only four known text labels are
# transformed after the existing HTTP completeness check.
literal=json.dumps(science_edits,ensure_ascii=False,separators=(',',':'))
patch('research.html','0f7a20d245397d585e8add19a91926864e10b21b',[
 ('document.open();document.write(html);document.close();',
  'const labels='+literal+';\nlet presentation=html;\nfor(const [a,b] of labels){if(presentation.split(a).length!==2)throw Error("Несовместимые подписи модели");presentation=presentation.replace(a,b);}\ndocument.open();document.write(presentation);document.close();')])
# Make the offline adapter use the same presentation edits, after SHA verification.
p=Path('tools/build_rc2_final_preview.py')
s=p.read_text()
assert s.count("replace('V0.14-RC2 · кандидат на выпуск','V0.14-RC2 · кандидат на выпуск · локальный файл')")==1
s=s.replace("replace('V0.14-RC2 · кандидат на выпуск','V0.14-RC2 · кандидат на выпуск · локальный файл')","")
anchor="bridge="
assert s.count(anchor)==1
s=s.replace(anchor,"labels="+repr(science_edits)+"\nfor a,b in labels:\n    assert science.count(a.encode())==1\n    science=science.replace(a.encode(),b.encode(),1)\n"+anchor,1)
Path('tools/build_exhibit_presentation.py').write_text(s,encoding='utf-8')
