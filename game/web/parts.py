"""Общие куски HTML: эмблема, карточка игрока, график рейтинга, карточка клуба, кнопки."""
from html import escape
from ..paths import ROOT
from ..names import report_name
from ..positions import attr_names, shirt_number
from ..text import stars_text
from ..i18n import tr

SKIP = {"fc", "afc", "cf", "fk", "sk", "sc", "ac", "as", "cd", "ud", "rcd", "sv", "vfl", "vfb", "ss", "us", "ca", "sd"}

def esc(v):
    return escape(str(v))

def btn(text, act, arg="", kind="", extra=""):
    """Кнопка: нажатие отправляет в Python действие act с аргументом arg (см. app.js)."""
    cls = "btn" + (f" btn-{kind}" if kind else "")
    return f'<button class="{cls}" data-act="{esc(act)}" data-arg="{esc(arg)}" {extra}>{text}</button>'

def logo(club, size=48):
    """Эмблема клуба; если картинки нет или она не загрузилась - круг с инициалами (как в десктопной версии)."""
    name = club["name"]
    hue = sum(ord(c) * (i + 3) for i, c in enumerate(name)) % 360
    words = [w for w in name.replace(".", " ").split() if w.lower() not in SKIP and not w.isdigit()] or name.split()
    ini = (words[0][0] + (words[1][0] if len(words) > 1 else "")).upper()
    img = ""
    if club.get("logo"):
        try:
            src = club["logo"].relative_to(ROOT).as_posix()
        except ValueError:
            src = ""
        if src:
            img = f'<img src="{esc(src)}" alt="" loading="lazy" onerror="this.remove()">'
    return f'<span class="logo" style="--s:{size}px;--h:{hue}">{esc(ini)}{img}</span>'

def flag(nat, d):
    """Флаг сборной (assets/flags/<iso2>.svg, см. tools/fetch_flags.py); подсказка - название страны. Нет страны - пусто."""
    from .. import i18n
    if not nat or nat not in d.countries:
        return ""
    iso = d.countries[nat]["iso2"].lower()
    return (f'<img class="flag" src="assets/flags/{esc(iso)}.svg" alt="{esc(nat)}" title="{esc(d.country_name(nat, i18n.LANG))}" '
            f'loading="lazy" onerror="this.remove()">')

def outfit(coach, surname="", pos=""):
    if coach:
        return '<img class="suit" src="assets/report/suit.svg" alt="">'
    return (f'<div class="kit" aria-hidden="true"><b data-surname>{esc(surname)}</b>'
            f'<strong data-shirt>{shirt_number(pos)}</strong></div>')


def player_card(pl, sub, flag_html):
    name = report_name(pl.name)
    rows = []
    for code, value in zip(attr_names(pl.pos), pl.attrs()):
        label = esc(tr("skill." + code))
        rows.append(f'<div class="attr"><span class="an">{label}</span>'
                    f'<span class="bar"><i style="width:{value / 99 * 100:.0f}%"></i></span><b>{value}</b></div>')
    return (f'<section class="pcard"><div class="pc-top"><div>'
            f'<b class="pc-ovr">{pl.ovr()}</b> OVR · {esc(pl.pos)}'
            f'<h2>{esc(name)}</h2><div>{flag_html}{esc(sub)}</div>'
            f'<div class="muted small">{pl.height} {tr("start.cm")} · {esc(tr("foot_short." + pl.foot))}</div></div>'
            f'{outfit(False, name.split()[-1] if name.strip() else "", pl.pos)}</div>'
            f'<div class="pc-attrs"><h3>{esc(tr("season.skills"))}</h3>{"".join(rows)}</div></section>')


def ovr_chart(pts, title):
    """График рейтинга по возрасту (SVG), лучшая точка отмечена золотом."""
    W, H = 340, 170
    l, t, r, b = 30, 21, W - 12, H - 22
    last = max(20, pts[-1][0]) if pts else 20
    step = 1 if last <= 20 else 2 if last <= 25 else 5
    X = lambda a: l + (a - 15) / (last - 15) * (r - l)
    Y = lambda o: b - (min(max(o, 25), 100) - 25) / 75.0 * (b - t)
    g = []
    for v in (30, 50, 70, 90):
        g.append(f'<line x1="{l}" y1="{Y(v):.1f}" x2="{r}" y2="{Y(v):.1f}" class="grid"/><text x="{l - 5}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    for a in range(15, last + 1, step):
        g.append(f'<text x="{X(a):.1f}" y="{H - 6}" text-anchor="middle">{a}</text>')
    if pts:
        xy = [(X(a), Y(o)) for a, o in pts]
        g.append('<polyline class="line" points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in xy) + '"/>')
        g += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" class="dot"/>' for x, y in xy]
        i = max(range(len(pts)), key=lambda k: pts[k][1])
        x, y = xy[i]
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" class="best"/><text x="{x:.1f}" y="{y - 9:.1f}" text-anchor="middle" class="bestt">{pts[i][1]}</text>')
    peak = f'<span class="muted small">{esc(tr("end.peak"))}</span><strong>{pts[i][1]}</strong>' if pts else ""
    return (f'<div class="panel chart"><div><b>{esc(title)}</b>{peak}</div>'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">{"".join(g)}</svg></div>')

def club_card(club, sub, stars, lines, button_text=None, act=None, arg="", tag=None, tag_home=False, country_flag=""):
    tag_html = f'<div class="tag{" home" if tag_home else ""}">{esc(tag)}</div>' if tag else ""
    lines_html = "".join(f"<div>{esc(x)}</div>" for x in lines if x)
    button = btn(button_text, act, arg, "choose") if button_text else ""
    return (f'<div class="ccard"><div class="cc-head">{logo(club, 52)}<div class="cc-main"><div class="h2">{esc(club["name"])}</div>'
            f'<div class="muted small">{country_flag}{esc(sub)}</div><div class="gold">{stars_text(stars)}</div>{tag_html}</div></div>'
            f'<div class="cc-lines">{lines_html}</div>{button}</div>')

def kv(rows):
    """Таблица «название — значение» (строки: (ключ, значение[, цвет]))."""
    out = []
    for row in rows:
        k, v, color = row if len(row) == 3 else (*row, None)
        st = f' style="color:{color}"' if color else ""
        out.append(f'<div class="kv"><span class="muted">{esc(k)}</span><b{st}>{esc(v)}</b></div>')
    return '<div class="panel kvs">' + "".join(out) + "</div>"
