"""Заставка стадиона, главное меню и примерка формы."""
import re
from PySide6.QtCore import Qt, Signal, QRectF, QSize
from PySide6.QtGui import QPainter, QPainterPath, QColor, QLinearGradient, QFont
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox, QSizePolicy)
from .. import i18n
from ..icons import qicon
from ..i18n import tr
from ..paths import ROOT
from ..positions import shirt_number
from ..start_view import latest_card
from .widgets import flag_pixmap, club_pixmap

ART = ROOT / "assets" / "report"
MINT = "#54edb1"
TEXT = "#f1f6fa"
STYLE = """
QFrame#panel { background: #202f39; border: 1px solid #354752; border-radius: 16px; }
QPushButton { background: #283a46; border: 1px solid #435865; border-radius: 10px; padding: 10px 14px; }
QPushButton:checked { background: #21453e; border: 1px solid #41997c; color: #54edb1; }
QPushButton:hover { border-color: #54edb1; }
QPushButton#primary:enabled { background: #54edb1; color: #092522; min-height: 24px; }
QPushButton#choice { background: #202f39; min-height: 92px; border-radius: 16px; font-weight: 600; font-size: 16px; }
QPushButton#picker { background: #16222c; text-align: left; }
QPushButton#random { background: transparent; border: none; color: #54edb1; padding: 4px; }
QLabel#muted { color: #aec2d0; }
QLineEdit, QSpinBox { background: #16222c; padding: 10px; border-radius: 9px; }
QSlider::groove:horizontal { height: 6px; background: #415664; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #54edb1; border-radius: 3px; }
QSlider::handle:horizontal { background: #54edb1; width: 16px; margin: -5px 0; border-radius: 8px; }
"""


def header(page, layout, title, back=None):
    page.setObjectName("page")
    page.setStyleSheet(STYLE)
    row = QHBoxLayout()
    if back:
        button = QPushButton("‹")
        button.setAccessibleName(tr("web.back"))
        button.clicked.connect(back.emit)
        row.addWidget(button)
    page.heading = QLabel(title)
    page.heading.setObjectName("title")
    row.addWidget(page.heading)
    row.addStretch()
    page.btn_load = QPushButton(qicon("folder", TEXT), tr("menu.saves"))
    page.btn_load.clicked.connect(page.load_clicked.emit)
    row.addWidget(page.btn_load)
    page.lang = QComboBox()
    page.lang.addItem("Русский", "ru")
    page.lang.addItem("English", "en")
    page.lang.setCurrentIndex(0 if i18n.LANG == "ru" else 1)
    page.lang.currentIndexChanged.connect(lambda: page.lang_changed.emit(page.lang.currentData()))
    row.addWidget(page.lang)
    settings = QPushButton(qicon("gear", TEXT), "")
    settings.setToolTip(tr("web.settings"))
    settings.clicked.connect(page.settings_clicked.emit)
    row.addWidget(settings)
    layout.addLayout(row)


def _green_kit():
    """Для примерки меняем только красные оттенки, сохраняя освещение и белые рукава."""
    def tint(match):
        color = QColor(match[0])
        if color.red() > color.green() * 2 and color.red() > color.blue() * 2:
            return QColor.fromHsl(155, 166, round(color.lightness() * .72)).name()
        return match[0]
    svg = (ART / "kit.svg").read_text(encoding="utf-8")
    return re.sub(r"#[0-9a-fA-F]{6}", tint, svg).encode("utf-8")


class Artwork(QWidget):
    """Экипировка в меню и в карточке создания. Надпись меняется вместе с анкетой."""
    def __init__(self, stadium=False, green=True):
        super().__init__()
        self.stadium = QSvgRenderer(str(ART / "stadium.svg"), self) if stadium else None
        self.shirt = QSvgRenderer(_green_kit() if green else str(ART / "kit.svg"), self)
        self.suit = QSvgRenderer(str(ART / "suit.svg"), self)
        self.coach, self.surname, self.number = False, "", shirt_number(None)
        self.setMinimumHeight(260 if stadium else 195)

    def show_kit(self, coach, surname, pos):
        self.coach, self.surname, self.number = coach, surname.upper(), shirt_number(pos)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        if self.stadium:
            clip = QPainterPath()
            clip.addRoundedRect(QRectF(self.rect()), 18, 18)
            p.setClipPath(clip)
            self.stadium.render(p, QRectF(self.rect()))
            shade = QLinearGradient(0, 0, w, 0)
            shade.setColorAt(0, QColor("#102b2b"))
            shade.setColorAt(.46, QColor(18, 43, 43, 205))
            shade.setColorAt(1, QColor(16, 40, 43, 10))
            p.fillRect(self.rect(), shade)
            size = min(w * .37, h * 1.08)
            p.translate(w * .77, h * .065 + size * .5)
            p.rotate(8)
        else:
            size = min(w * .74, h * .9, 282)
            p.translate(w / 2, h / 2)
        p.scale(size / 300, size / 300)
        p.translate(-150, -150)
        if self.coach:
            self.suit.render(p, QRectF(0, 0, 300, 290))
        else:
            self.shirt.render(p, QRectF(0, 0, 300, 325))
            font = QFont("Segoe UI")
            font.setWeight(QFont.Black)
            font.setPixelSize(18)
            p.setFont(font)
            p.setPen(QColor(TEXT))
            text = p.fontMetrics().elidedText(self.surname, Qt.ElideRight, 144)
            p.drawText(QRectF(72, 44, 156, 32), Qt.AlignCenter, text)
            font.setPixelSize(82)
            p.setFont(font)
            p.drawText(QRectF(67, 79, 166, 104), Qt.AlignCenter, self.number)
        p.end()


class MenuPage(QWidget):
    create = Signal(str)
    resume = Signal(object)
    load_clicked = Signal()
    lang_changed = Signal(str)
    settings_clicked = Signal()

    def __init__(self, data):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(48, 24, 48, 30)
        root.setSpacing(22)
        header(self, root, tr("menu.title"))
        self.recent = latest_card(data)
        rec = self.recent
        banner = Artwork(stadium=True, green=not rec)
        banner.setMaximumHeight(412)
        root.addWidget(banner, 1)
        left = QVBoxLayout(banner)
        left.setContentsMargins(42, 22, 42, 22)
        left.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        left.setSpacing(15)
        def line(text, css):
            title = QLabel()
            title.setTextFormat(Qt.PlainText)
            title.setText(text)
            title.setStyleSheet(css)
            left.addWidget(title)
            return title
        season = " · ".join(filter(None, (tr("menu.latest"), rec["season"]))) if rec else "2026/27"
        line(season.upper(), "color:#54edb1; font-weight:700; letter-spacing:1px")
        name = rec["name"] if rec else tr("menu.welcome")
        name_label = line(name, "font-size:38px; font-weight:750")
        name_label.setToolTip(name)
        name_label.setText(name_label.fontMetrics().elidedText(name, Qt.ElideRight, 570))
        if rec:
            banner.show_kit(rec["coach"], name.split()[-1] if name.strip() else "", rec["pos"])
            team = rec["team"]
            badge = club_pixmap(team, 27) if team else flag_pixmap(rec["nat"], data, 16)
            row = QHBoxLayout()
            if badge:
                mark = QLabel()
                mark.setPixmap(badge)
                row.addWidget(mark)
            club = team["name"] if team else data.country_name(rec["nat"], i18n.LANG)
            role = tr("menu.coach_role") if rec["coach"] else rec["pos"]
            row.addWidget(QLabel(f"{club} · {role}"))
            if rec["rating"]:
                ovr = QLabel(str(rec["rating"]))
                ovr.setStyleSheet("background:#54edb1; color:#092522; border-radius:5px; padding:3px 6px; font-weight:700")
                row.addWidget(ovr)
            row.addStretch()
            left.addLayout(row)
            if rec["stats"]:
                numbers = QHBoxLayout()
                numbers.setSpacing(32)
                for key, value in rec["stats"]:
                    numbers.addWidget(QLabel(f"<b style='font-size:24px'>{value}</b><br>{key}"))
                numbers.addStretch()
                left.addLayout(numbers)
            self.continue_button = QPushButton(rec["action"] + " →")
            self.continue_button.setObjectName("primary")
            self.continue_button.clicked.connect(lambda: self.resume.emit(rec["path"]))
            left.addWidget(self.continue_button, 0, Qt.AlignLeft)
        else:
            banner.show_kit(False, "", None)
            line(tr("menu.first"), "font-size:17px; color:#c0d2da")
        heading = QLabel(tr("menu.new"))
        heading.setObjectName("h2")
        root.addWidget(heading)
        choices = QHBoxLayout()
        choices.setSpacing(18)
        for role, icon in (("player", "ball"), ("coach", "board")):
            button = QPushButton(qicon(icon, MINT if role == "player" else "#b6cfeb"),
                                 tr("start.mode_" + role) + "\n" + tr("menu." + role))
            button.setObjectName("choice")
            button.setProperty("mode", role)
            button.setIconSize(QSize(48, 48))
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            button.clicked.connect(lambda checked=False, mode=role: self.create.emit(mode))
            choices.addWidget(button, 1)
        root.addLayout(choices)
        root.addSpacing(28)
