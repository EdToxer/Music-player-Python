from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QSizePolicy,
                               QSlider, QVBoxLayout, QWidget)

from .artwork import palette, sunset

PATHS = {
    "settings": "M3 6H8 M12 6H21 M3 12H14 M18 12H21 M3 18H6 M10 18H21 M8 4H12V8H8Z M14 10H18V14H14Z M6 16H10V20H6Z",
    "library": "M3 4v16 M8 4v16 M13 4v16 M17 5l4 14",
    "wave": "M2 10v4 M7 5v14 M12 2v20 M17 7v10 M22 9v6",
    "folder": "M2 6Q2 4 4 4H9L12 7H20Q22 7 22 9V18Q22 20 20 20H4Q2 20 2 18Z M3 10H21",
    "play": "M6 4Q6 2 8 3L21 11Q22 12 21 13L8 21Q6 22 6 20Z",
    "pause": "M6 4H10V20H6Z M14 4H18V20H14Z",
    "next": "M4 5L15 12L4 19Z M18 5H19V19H18Z",
    "back": "M20 5L9 12L20 19Z M6 5H5V19H6Z",
    "shuffle": "M3 6H5C11 6 12 18 18 18H21 M18 15L21 18L18 21 M3 18H5Q7 18 9 15 M14 9Q16 6 18 6H21 M18 3L21 6L18 9",
    "repeat": "M17 2L20 5L17 8 M20 5H8Q3 5 3 10V12 M7 22L4 19L7 16 M4 19H16Q21 19 21 14V12",
    "sound": "M2 9H6L11 5V19L6 15H2Z M15 9Q18 12 15 15 M18 6Q24 12 18 18",
    "mute": "M2 9H6L11 5V19L6 15H2Z M16 10L21 15 M16 15L21 10",
}


def icon(name, color="#f9f6fc"):
    solid = name in ("play", "pause", "next", "back")
    fill = color if solid else "none"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
    <path d="{PATHS[name]}" stroke="{color}" stroke-width="1.8"
    stroke-linejoin="round" stroke-linecap="round" fill="{fill}"/></svg>'''
    pix = QPixmap(96, 96)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    return QIcon(pix)


class Sleeve(QWidget):
    def __init__(self):
        super().__init__()
        self.image = sunset()
        self.setMinimumHeight(155)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        side = min(self.width(), self.height())
        box = QRectF((self.width()-side)/2, (self.height()-side)/2, side, side)
        clip = QPainterPath()
        clip.addRoundedRect(box, 18, 18)
        p.setClipPath(clip)
        w, h = self.image.width(), self.image.height()
        s = min(w, h)
        p.drawImage(box, self.image, QRectF((w-s)/2, (h-s)/2, s, s))
        p.end()


class TrackLabel(QLabel):
    def __init__(self, name):
        super().__init__(objectName=name)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event):
        text = self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width())
        p = QPainter(self)
        p.setPen(self.palette().windowText().color())
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
        p.end()


class Slider(QSlider):
    requested = Signal(int)

    def __init__(self, name):
        super().__init__(Qt.Orientation.Horizontal)
        self.setAccessibleName(name)
        self.setFixedHeight(22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.actionTriggered.connect(lambda _: self.requested.emit(self.sliderPosition()))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setSliderDown(True)
            self.mouseMoveEvent(event)

    def mouseMoveEvent(self, event):
        if self.isSliderDown():
            ratio = (event.position().x()-6) / max(1, self.width()-12)
            self.setValue(round(self.maximum()*ratio))

    def mouseReleaseEvent(self, event):
        if self.isSliderDown():
            self.setSliderDown(False)
            self.requested.emit(self.value())


def button(name, hint, size=40, glyph=21):
    b = QPushButton()
    b.setIcon(icon(name))
    b.setAccessibleName(hint)
    b.setToolTip(hint)
    b.setFixedSize(size, size)
    b.setIconSize(QSize(glyph, glyph))
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


class PlayerUI:
    dynamic = True

    def setupUi(self, window):
        window.resize(404, 688)
        self.root = QWidget(objectName="player")
        window.setCentralWidget(self.root)
        layout = QVBoxLayout(self.root)
        layout.setContentsMargins(30, 20, 30, 22)
        layout.setSpacing(0)
        header = QHBoxLayout()
        layout.addLayout(header)
        self.mark = QLabel()
        header.addWidget(self.mark)
        header.addSpacing(10)
        header.addWidget(QLabel("NOW PLAYING", objectName="heading"))
        header.addStretch()
        self.library = button("library", "Library (Ctrl+F)", 34, 18)
        self.library.setFixedWidth(96)
        self.library.setText("  Library")
        self.library.setObjectName("folder")
        header.addWidget(self.library)
        header.addSpacing(6)
        self.pushButton_2 = button("folder", "Open music folder (Ctrl+O)", 34, 17)
        self.pushButton_2.setFixedWidth(38)
        self.pushButton_2.setObjectName("folder")
        header.addWidget(self.pushButton_2)
        header.addSpacing(5)
        self.settings = button("settings", "Sound and settings (Ctrl+,)", 34, 20)
        header.addWidget(self.settings)
        layout.addSpacing(18)
        self.sleeve = Sleeve()
        layout.addWidget(self.sleeve, 1)
        layout.addSpacing(19)
        self.label_TrackName = TrackLabel("title")
        self.label_Author = TrackLabel("artist")
        layout.addWidget(self.label_TrackName)
        layout.addSpacing(3)
        layout.addWidget(self.label_Author)
        layout.addSpacing(12)
        self.bar_Music = Slider("Track position")
        layout.addWidget(self.bar_Music)
        times = QHBoxLayout()
        layout.addLayout(times)
        self.elapsed = QLabel("0:00")
        self.total = QLabel("0:00")
        times.addWidget(self.elapsed)
        times.addStretch()
        times.addWidget(self.total)
        layout.addSpacing(10)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.push_Shuffle = button("shuffle", "Shuffle")
        self.push_Back = button("back", "Previous", 44, 26)
        self.push_Play_Stop = button("play", "Play / pause", 64, 26)
        self.push_Play_Stop.setObjectName("play")
        self.push_Next = button("next", "Next", 44, 26)
        self.push_Repeat = button("repeat", "Repeat current track")
        for b in (self.push_Shuffle, self.push_Repeat):
            b.setCheckable(True)
            b.toggled.connect(self.refresh_modes)
        for i, b in enumerate((self.push_Shuffle, self.push_Back, self.push_Play_Stop,
                               self.push_Next, self.push_Repeat)):
            if i:
                controls.addStretch()
            controls.addWidget(b)
        layout.addSpacing(16)
        volume = QHBoxLayout()
        volume.setSpacing(10)
        layout.addLayout(volume)
        self.pushButton = button("sound", "Mute or restore volume", 32, 19)
        self.slider_Volume = Slider("Volume")
        self.level = QLabel("75%")
        self.level.setFixedWidth(42)
        self.level.setAlignment(Qt.AlignmentFlag.AlignCenter)
        volume.addWidget(self.pushButton)
        volume.addWidget(self.slider_Volume)
        volume.addWidget(self.level)

    def refresh_modes(self):
        for b, name in [(self.push_Shuffle, "shuffle"), (self.push_Repeat, "repeat")]:
            b.setIcon(icon(name, self.accent if b.isChecked() else "#c0bacb"))

    def theme(self, image):
        top, self.accent = palette(image) if self.dynamic else ('#492d51', '#ffb18e')
        self.sleeve.image = sunset() if image.isNull() else image
        self.sleeve.update()
        self.mark.setPixmap(icon("wave", self.accent).pixmap(22, 22))
        self.refresh_modes()
        self.root.setStyleSheet("""
            QWidget#player {background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                stop:0 TOP, stop:0.73 #191824, stop:1 #14141f);}
            QLabel {color:#bcb8c9; font-size:12px;}
            QLabel#heading {color:white; font-size:11px; font-weight:700; letter-spacing:2px;}
            QLabel#title {color:white; font-size:25px; font-weight:700;}
            QLabel#artist {color:#d1cbda; font-size:15px;}
            QPushButton {border:none; background:transparent; color:white; border-radius:16px;}
            QPushButton#folder {background:rgba(255,255,255,25); font-size:13px;}
            QPushButton:hover, QPushButton#folder:hover {background:rgba(255,255,255,45);}
            QPushButton:checked {background:rgba(255,255,255,18);}
            QPushButton:focus {border:1px solid ACCENT;}
            QPushButton#play {background:ACCENT; border-radius:32px;}
            QPushButton#play:hover {background:white;}
            QPushButton#play:disabled {background:#545160;}
            QSlider::groove:horizontal {height:4px; background:#494755; border-radius:2px;}
            QSlider::sub-page:horizontal {background:ACCENT; border-radius:2px;}
            QSlider::handle:horizontal {background:white; width:12px; margin:-4px 0; border-radius:6px;}
            QSlider::handle:disabled {background:#787381;}
        """.replace("TOP", top).replace("ACCENT", self.accent))
