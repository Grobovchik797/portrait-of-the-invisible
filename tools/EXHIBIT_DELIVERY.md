# Комплект демонстрации экспоната

Название: **Портрет невидимки: Helicobacter pylori. Искусство выживания**.

Основной вариант — [открыть интерактивный экспонат](https://grobovchik797.github.io/portrait-of-the-invisible/). Адрес сохраняется; домен не покупается. До отдельного разрешения на выпуск и успешной проверки Pages по нему доступна предыдущая V0.13.1. QR-код ведёт на тот же адрес; не распространять как обновлённую версию до проверки публикации.

Офлайн-резерв: `Портрет невидимки - Helicobacter pylori.html`, 22567743 байт, SHA-256 `4f518b012c81a6c6deacd19bf7eef7758cabf420befd2ee36b8fc2edd019e74d`. Источник: [проверенный артефакт RC2](https://github.com/Grobovchik797/portrait-of-the-invisible/actions/runs/49038773756), ID 16643898752. Открывать сохранённый файл в Chrome/Edge. Исходные данные не изменять.

QR для слайдов: PNG 984×984, чёрный на белом, свободное поле 4 модуля; SVG для печати. Для воспроизведения локально установить qrcode с Pillow и выполнить:

```python
import qrcode
from qrcode.image.svg import SvgPathImage
qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                   box_size=24, border=4)
qr.add_data("https://grobovchik797.github.io/portrait-of-the-invisible/")
qr.make(fit=True)
qr.make_image(fill_color="black", back_color="white").save("QR-portrait-of-the-invisible.png")
qr.make_image(image_factory=SvgPathImage).save("QR-portrait-of-the-invisible.svg")
```

Перед отправкой преподавателю проверить опубликованный сайт и QR на физическом телефоне. В пакет входит автономный HTML, PNG/SVG и инструкция владельцу. Научные условности сохраняются. Ручной GLB не подтверждён, отдельное принятие концепции и разрешение публикации ожидаются. Не сливать PR и не обновлять Pages до явного подтверждения выпуска.
