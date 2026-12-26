"""Read local cover art and draw the default sunset sleeve."""
import math
import random
from functools import lru_cache

from mutagen import MutagenError
from mutagen.mp3 import MP3
from PySide6.QtCore import QBuffer, QIODevice, QPointF, Qt
from PySide6.QtGui import QColor, QImage, QImageReader, QLinearGradient, QPainter, QPolygonF


@lru_cache(maxsize=1)
def sunset():
    rng = random.Random(12)
    image = QImage(800, 800, QImage.Format.Format_RGB32)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    sky = QLinearGradient(0, 0, 0, 800)
    for pos, color in [(0, "#362361"), (.29, "#b56296"), (.53, "#ffa06e"),
                       (.63, "#ffcb81"), (1, "#482b68")]:
        sky.setColorAt(pos, QColor(color))
    p.fillRect(image.rect(), sky)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(160):
        r = rng.uniform(.5, 2)
        p.setBrush(QColor(255, 227, 210, rng.randint(55, 215)))
        p.drawEllipse(QPointF(rng.randrange(800), rng.randrange(330)), r, r)
    p.setBrush(QColor("#ffe3a3"))
    p.drawEllipse(QPointF(486, 354), 115, 115)
    for i, color in enumerate(["#d16b78", "#a24a71", "#703665", "#422452", "#241940"]):
        points = [QPointF(0, 510)]
        for x in range(801):
            y = 405 + 31*i - abs(x-470)*(.18 + i*.04)
            for freq, amp in [(62, 24), (21, 8), (9, 3), (3, 2)]:
                y += amp*math.sin(x/freq + i*7.7)
            points.append(QPointF(x, min(510, y + rng.uniform(-2, 2))))
        p.setBrush(QColor(color))
        p.drawPolygon(QPolygonF(points + [QPointF(800, 510)]))
    for _ in range(1200):
        y = rng.randrange(511, 800)
        x = rng.randrange(800)
        light = abs(x-486) < rng.uniform(5, 100)
        color = QColor("#fff2ac" if light else "#552556")
        color.setAlpha(rng.randrange(30, 180 if light else 65))
        p.fillRect(x, y, rng.randrange(4, 65), rng.randrange(1, 4), color)
    for side in (0, 1):
        p.setBrush(QColor("#18132e"))
        for x in range(0, 680, 2):
            y = int(560 + x*.49 + 22*math.sin(x/70))
            h = int(rng.uniform(.1, 1)*max(8, 160-x*.45))
            p.fillRect(x, y, 3, 800-y, QColor("#18132e"))
            for k in range(5):
                w = h*(.04+k*.015)
                top = y-h+k*h*.16
                p.drawPolygon(QPolygonF([QPointF(x, top), QPointF(x-w, top+h*.38),
                                         QPointF(x+w, top+h*.38)]))
        p.translate(800, 70)
        p.scale(-1, 1)
    p.end()
    return image


def decode(source):
    if isinstance(source, bytes):
        buffer = QBuffer()
        buffer.setData(source)
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        reader = QImageReader(buffer)
    else:
        reader = QImageReader(str(source))
    size = reader.size()
    if not size.isValid() or size.width() * size.height() > 32000000:
        return QImage()
    reader.setAutoTransform(True)
    if max(size.width(), size.height()) > 900:
        reader.setScaledSize(size.scaled(900, 900, Qt.AspectRatioMode.KeepAspectRatio))
    return reader.read()


def metadata(path, song=None):
    artist, _, title = path.stem.partition(" - ")
    title, artist = (title, artist) if title else (artist, "")
    image = QImage()
    duration = 0
    try:
        song = song if song is not None else MP3(path)
        duration = round(song.info.length * 1000)
        if song.tags:
            title = str(song.tags.get("TIT2", title))
            artist = str(song.tags.get("TPE1", artist))
            for frame in sorted(song.tags.getall("APIC"), key=lambda f: f.type != 3):
                image = decode(frame.data)
                if not image.isNull():
                    break
    except (OSError, MutagenError):
        pass
    if image.isNull():
        for name in ("cover.jpg", "cover.png", "folder.jpg", "folder.png"):
            image = decode(path.with_name(name))
            if not image.isNull():
                break
    return title, artist, duration, image


def palette(image):
    if image.isNull():
        return "#492d51", "#ffb18e"
    sample = image.scaled(12, 12, Qt.AspectRatioMode.IgnoreAspectRatio,
                          Qt.TransformationMode.SmoothTransformation)
    colors = [sample.pixelColor(x, y) for x in range(12) for y in range(12)]
    color = max(colors, key=lambda c: c.saturation()*c.value()*c.alpha())
    if color.saturation() < 30:
        return "#353647", "#cecaff"
    hue = color.hue()
    return QColor.fromHsv(hue, 132, 76).name(), QColor.fromHsv(hue, 108, 255).name()
