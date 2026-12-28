"""Главное меню и создание карьеры."""
from .. import i18n
from ..coach import COACH_START_MIN, COACH_START_MAX
from ..i18n import tr
from ..icons import svg
from ..names import NAME_MAX_LENGTH, name_error, report_name
from ..positions import HEIGHT_MIN, HEIGHT_MAX
from ..start_view import PITCH, latest_card
from ..text import stars_text
from .parts import btn, esc, flag, logo


def tools():
    lang = i18n.LANG
    title = esc(tr("menu.saves"))
    careers = btn(svg("folder") + f'<span>{title}</span>', "show_load", extra=f'aria-label="{title}"')
    switch = btn(svg("world") + lang.upper(), "lang", "en" if lang == "ru" else "ru", "ghost",
                 extra=f'aria-label="{esc(tr("start.lang"))}"')
    settings = btn(svg("gear"), "settings", kind="ghost", extra=f'aria-label="{esc(tr("web.settings"))}"')
    return f'<div class="start-tools">{careers}{switch}{settings}</div>'


def outfit(coach, surname="", pos=""):
    if coach:
        return '<img class="suit" src="assets/report/suit.svg" alt="">'
    return (f'<div class="kit" aria-hidden="true"><b data-surname>{esc(surname)}</b>'
            f'<strong data-shirt>{esc(pos or "10")}</strong></div>')


def menu(data):
    recent = latest_card(data)
    if recent:
        name = recent["name"]
        season = " · " + esc(recent["season"]) if recent["season"] else ""
        team = recent["team"]
        club = logo(team, 26) + esc(team["name"]) if team else flag(recent["nat"], data) + esc(data.country_name(recent["nat"], i18n.LANG))
        role = tr("menu.coach_role") if recent["coach"] else recent["pos"]
        rating = f'<b class="start-rating">{esc(recent["rating"])}</b>' if recent["rating"] else ""
        stats = "".join(f'<div><b>{esc(value)}</b><small>{esc(label)}</small></div>' for label, value in recent["stats"])
        art = outfit(recent["coach"], name.split()[-1] if name.strip() else "", recent["pos"])
        resume = btn(esc(recent["action"]) + " →", "open_save", recent["path"].stem, "primary")
        hero = (f'{art}<div class="start-caption">{esc(tr("menu.latest"))}{season}</div><h2 title="{esc(name)}">{esc(name)}</h2>'
                f'<div class="start-team">{club} · {esc(role)}{rating}</div>'
                f'<div class="start-numbers">{stats}</div>{resume}')
    else:
        hero = (outfit(False) + f'<div class="start-caption">2026/27</div>'
                f'<h2>{esc(tr("menu.welcome"))}</h2><div>{esc(tr("menu.first"))}</div>')
    choices = []
    for mode, icon in (("player", "ball"), ("coach", "board")):
        choices.append(f'<button class="start-choice" data-act="mode" data-arg="{mode}">{svg(icon)}'
                       f'<span><b>{esc(tr("start.mode_" + mode))}</b><small>{esc(tr("menu." + mode))}</small></span>'
                       f'{svg("next")}</button>')
    return (f'<section class="stadium-menu"><div class="start-hero">{hero}</div>'
            f'<h2>{esc(tr("menu.new"))}</h2><div class="start-choices">{"".join(choices)}</div></section>')


def country_value(data, nat):
    if nat not in data.countries:
        return esc(tr("start.pick"))
    return (flag(nat, data) + esc(data.country_name(nat, i18n.LANG))
            + f'<span class="gold small">{esc(stars_text(data.nat_stars(nat)))}</span>')


def identity(data, form):
    nat = form["nat"]
    parts = []
    if nat in data.countries:
        parts.append(f'<span>{flag(nat, data)}{esc(data.country_name(nat, i18n.LANG))}</span>')
    role = tr("menu.coach_role") if form["mode"] == "coach" else form["pos"]
    if role:
        parts.append(esc(role))
    return '<span aria-hidden="true">·</span>'.join(parts)


def position_value(pos):
    return esc(f'{pos} · {tr("pos." + pos)}' if pos else tr("web.pick_pos"))


def picker(key, title, value, options):
    return (f'<div class="start-field"><span id="{key}-label">{esc(title)}</span>'
            f'<button type="button" data-picker="{key}" aria-haspopup="dialog" aria-labelledby="{key}-label {key}-value">'
            f'<span id="{key}-value">{value}</span>{svg("next")}</button></div>'
            f'<dialog id="{key}-picker" aria-labelledby="{key}-title"><div class="picker-top">'
            f'<b id="{key}-title">{esc(title)}</b><button type="button" class="btn btn-ghost" data-dismiss '
            f'aria-label="{esc(tr("web.back"))}">×</button></div>{options}</dialog>')


def countries(data, nat):
    items = []
    lang = "name_" + i18n.LANG
    for country in sorted(data.countries.values(), key=lambda c: c[lang]):
        code = country["code"]
        search = f"{country['name_ru']} {country['name_en']} {code}".lower()
        checked = " checked" if nat == code else ""
        items.append(f'<label class="opt" data-search="{esc(search)}"><input type="radio" name="nat" value="{code}" data-partial="phys"{checked}>'
                     f'<span>{flag(code, data)}{esc(country[lang])}</span><span class="muted small">{code}</span>'
                     f'<span class="gold small">{stars_text(data.nat_stars(code))}</span></label>')
    options = (f'<input type="search" data-filter="#natlist" placeholder="{esc(tr("start.search"))}" aria-label="{esc(tr("start.search"))}" autocomplete="off" autofocus>'
               f'<div class="optlist" id="natlist">{"".join(items)}</div><div class="no-matches">{esc(tr("start.no_matches"))}</div>')
    return picker("nat", tr("start.citizenship"), country_value(data, nat), options)


def positions(pos):
    rows = []
    for line in PITCH:
        chips = "".join(f'<label class="pos"><input type="radio" name="pos" value="{p}" data-partial="phys"{" checked" if pos == p else ""}>'
                        f'<span><b>{p}</b><small>{esc(tr("pos." + p))}</small></span></label>' for p in line)
        rows.append(f'<div>{chips}</div>')
    return picker("pos", tr("start.role"), position_value(pos), f'<div class="start-pitch">{"".join(rows)}</div>')


def profile(data, form, check_names, hints):
    coach = form["mode"] == "coach"
    tabs = "".join(f'<button data-act="mode" data-arg="{mode}" aria-pressed="{str(form["mode"] == mode).lower()}">'
                   f'{svg(icon)}{esc(tr("menu." + mode + "_role"))}</button>' for mode, icon in (("player", "shirt"), ("coach", "board")))
    title = tr("start.name_default_coach" if coach else "start.name_default")
    name = report_name(f'{form["first"]} {form["last"]}'.strip())
    art = outfit(coach, report_name(form["last"]), form["pos"])
    left = (f'<section class="panel dressing"><div class="start-roles">{tabs}</div><div class="dressing-preview">{art}'
            f'<b data-full-name title="{esc(name)}" data-empty="{esc(title)}">{esc(name or title)}</b>'
            f'<div class="start-origin">{identity(data, form)}</div></div></section>')
    fields = []
    for key in ("first", "last"):
        invalid = f' aria-invalid="{str(bool(name_error(form[key]))).lower()}"' if check_names else ""
        label = esc(tr("start." + key))
        fields.append(f'<label class="start-field">{label}<input name="{key}" value="{esc(form[key])}" placeholder="{label}" '
                      f'maxlength="{NAME_MAX_LENGTH}" autocomplete="off" required{invalid}></label>')
    personal = (f'<div class="personal-title"><h2>{esc(tr("start.details"))}</h2>'
                f'<button data-partial="random_name" title="{esc(tr("start.random_name_tip"))}">{svg("dice")}'
                f'{esc(tr("start.random_name"))}</button></div><div class="a-name">{"".join(fields)}</div>'
                + countries(data, form["nat"]))
    if coach:
        controls = (f'<label class="start-field"><span>{esc(tr("start.age"))} <b id="aval">{form["age"]}</b></span>'
                    f'<input type="range" name="age" min="{COACH_START_MIN}" max="{COACH_START_MAX}" value="{form["age"]}" data-live="#aval"></label>'
                    f'<div class="muted small">{esc(tr("start.coach_hint"))}</div>')
    else:
        feet = "".join(f'<label class="chip-r"><input type="radio" name="foot" value="{k}" data-partial="phys"{" checked" if form["foot"] == k else ""}>'
                       f'<span>{esc(tr("foot." + k))}</span></label>' for k in ("R", "L", "B"))
        hint, typ = hints
        controls = (positions(form["pos"]) +
                    f'<label class="start-field"><span>{esc(tr("start.stature"))} <b><span id="hval">{form["height"]}</span> {esc(tr("start.cm"))}</b></span>'
                    f'<input type="range" name="height" min="{HEIGHT_MIN}" max="{HEIGHT_MAX}" value="{form["height"]}" data-partial="phys" data-live="#hval">'
                    f'<small id="height_typ">{esc(typ)}</small></label>'
                    f'<div class="start-field" role="group" aria-label="{esc(tr("start.leg"))}">{esc(tr("start.leg"))}<div class="start-feet">{feet}</div></div>'
                    f'<div class="muted small" id="phys_hint">{esc(hint)}</div>')
    submit = btn(esc(tr("start.coach_go" if coach else "start.next")), "start", kind="primary")
    return f'<div class="start-grid">{left}<section class="panel details-form">{personal}{controls}{submit}</section></div>'
