"""Навигация и оформление сезонных отчётов в Qt."""
from html import escape

from PySide6.QtCore import Qt, QUrl
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QPushButton, QTextBrowser, QVBoxLayout

from .. import i18n
from ..i18n import tr
from ..icons import qicon
from ..names import report_name
from ..paths import ROOT
from ..season_view import attributes, badge_file, season_metrics

MINT = "#54edb1"
MUTED = "#aec0ce"
PANEL = "#202e38"


def image(path, width=22, height=22):
    url = QUrl.fromLocalFile(str(ROOT / "assets" / path)).toString()
    return f"<img src='{escape(url)}' width='{width}' height='{height}'>&nbsp;"


def flag(d, country):
    if country not in d.countries:
        return ""
    return image(f"flags/{d.countries[country]['iso2'].lower()}.svg", 20, 14)


def badge(code, season, d):
    if not season:
        return ""
    if file := badge_file(code, season):
        return f"<span style='background:#e3edf4'>{image('competitions/' + file)}</span> "
    if code in ("league", "youth", "cup", "supercup", "league_cup"):
        return flag(d, season.get("league_country"))
    return ""


def banner(c, d, s, club, coach=False):
    person = escape(report_name(c.name))
    country = s["league_country"] if coach else c.nat
    nation = escape(d.country_name(country, i18n.LANG))
    if coach:
        title = club
        line = f"{flag(d, c.nat)}{person} · {tr('coach.project.' + s['project'])} · {flag(d, country)}{nation}"
    else:
        title = person + " · " + escape(c.pos)
        line = f"{club} {tr('report.loan_tag') if s['loan'] else ''} · {flag(d, country)}{nation}"
    metrics = []
    for label, value in season_metrics(s, None if coach else c.pos):
        if label == "OVR":
            value = f"{s['ovr']} → {value}"
        metrics.append(f"<td align='center'><span style='font-size:20px;color:{MINT}'><b>{value}</b></span>"
                       f"<br><span style='color:{MUTED}'>{escape(label)}</span></td>")
    return (f"<table width='100%' cellspacing='0' cellpadding='12' bgcolor='#153632'><tr><td>"
            f"<span style='font-size:21px'><b>{title}</b></span> &nbsp; {tr('career.age', n=s['age'])}"
            f"<br>{line} · {escape(s['season'])}</td></tr></table>"
            f"<table width='100%' cellspacing='0' cellpadding='9' bgcolor='{PANEL}'><tr>{''.join(metrics)}</tr></table>")


def skills(pos, s):
    rows = []
    for code, name, before, after in attributes(pos, s):
        diff = after - before
        color = MINT if diff > 0 else "#ff8484" if diff < 0 else MUTED
        rows.append(f"<tr><td><b>{name}</b> &nbsp; {code}</td><td>{before} → {after}</td>"
                    f"<td style='color:{color}'>{diff:+}</td></tr>")
    body = (f"{tr('season.start')} → {tr('season.finish')}<table width='100%' cellpadding='6'>{''.join(rows)}</table>"
            if rows else tr("season.missing"))
    return f"<div style='margin:14px'><b>{tr('season.skills')}</b><br>{body}</div>"


def report_tabs(root, tabs, render, coach=False):
    view = QTextBrowser()
    view.setOpenLinks(False)
    view.document().setDocumentMargin(3)
    # При масштабировании Windows ширина таблицы иногда округляется на пиксель вверх.
    def update_scrollbar(low, high):
        policy = Qt.ScrollBarAsNeeded if high - low > 1 else Qt.ScrollBarAlwaysOff
        if view.horizontalScrollBarPolicy() != policy:
            view.setHorizontalScrollBarPolicy(policy)

    view.horizontalScrollBar().rangeChanged.connect(update_scrollbar)
    view.setStyleSheet("QTextBrowser {background:#152029; border:1px solid #33444f; border-radius:12px; padding:7px}")
    nav = QVBoxLayout() if coach else QHBoxLayout()
    group = QButtonGroup(view)
    expanded = set()

    def show_tab(key):
        view.setHtml(render(key, expanded))
        view.verticalScrollBar().setValue(0)

    def toggle(url):
        if url.scheme() not in ("winners", "score", "results", "jury", "juror", "phase", "bracket"):
            return
        expanded.symmetric_difference_update({url.toString()})
        scroll = view.verticalScrollBar()
        position = scroll.value()
        view.setHtml(render(group.checkedButton().property("tab"), expanded))
        scroll.setValue(position)

    view.anchorClicked.connect(toggle)
    for key in tabs:
        button = QPushButton(tr("season." + key))
        button.setIcon(qicon("flag" if key == "nation" else key, MUTED))
        button.setCheckable(True)
        button.setProperty("tab", key)
        button.setObjectName("season_" + key)
        button.setStyleSheet("QPushButton {background:#202e38; color:#c5d5e1; padding:10px; text-align:left}"
                             "QPushButton:checked {background:#20423d; color:#54edb1; border:1px solid #3aa181}"
                             "QPushButton:hover {border:1px solid #54edb1}")
        button.clicked.connect(lambda checked=False, k=key: show_tab(k))
        group.addButton(button)
        nav.addWidget(button)
        button.setChecked(key == "home")
    if coach:
        nav.addStretch()
        body = QHBoxLayout()
        body.addLayout(nav)
        body.addWidget(view, 1)
        root.addLayout(body, 1)
    else:
        root.addLayout(nav)
        root.addWidget(view, 1)
    show_tab("home")
