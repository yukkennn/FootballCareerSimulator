"""Сводки сезона. Вкладки и переходы внутри отчёта не меняют состояние карьеры."""
from html import escape
from .. import i18n
from ..i18n import tr
from ..text import (trophy_name, stage, event_text, intl_line, lang_name, club_result, nat_comp_name,
                    season_award_names, score_text, chronicle_text, season_winner_names, FEATURED_WINNERS, qualification_text,
                    award_breakdown_lines, ranking_rows, league_labels, qualification_basis,
                    action_text, country_ballots, voting_rules)
from ..ui import theme
from ..icons import svg
from ..names import report_name
from ..positions import shirt_number
from ..season_view import attributes, badge_file, league_title, national_brackets, national_prizes, national_rows, national_status, outcome, season_metrics, table_preview
from .parts import esc, flag, logo

BALLON = '<img class="competition-icon ballon-icon" alt="" src="assets/report/ballon.png">'


def _badge(code, s, d, fallback=""):
    file = badge_file(code, s)
    if file:
        return f'<img class="competition-icon" src="assets/competitions/{esc(file)}" loading="lazy" alt="" onerror="this.hidden=true">'
    if code in ("league", "cup", "supercup", "league_cup", "youth"):
        return flag(s.get("league_country"), d)
    return fallback or svg("awards")


def _jump(target, label, cls="summary-link", extra=""):
    return f'<button type="button" class="{cls}" data-season-tab="{target}" {extra}>{label}</button>'


def dashboard(season, hero, views, coach=False):
    nav, content = [], []
    for key, html in views.items():
        if not html:
            continue
        active = key == "home"
        icon = "flag" if key == "nation" else key
        nav.append(_jump(key, svg(icon) + esc(tr("season." + key)), "report-tab",
                         f'aria-pressed="{str(active).lower()}"'))
        content.append(f'<div data-season-panel="{key}"{"" if active else " hidden"}>{html}</div>')
    mode = "staff" if coach else "stadium"
    return (f'<section class="season {mode}" data-season="{season["year"]}">'
            f'{hero}<nav class="report-nav" aria-label="{esc(season["season"])}">{"".join(nav)}</nav>'
            f'<div class="report-main">{"".join(content)}</div></section>')


def metrics(s, pos=None):
    values = []
    for key, value in season_metrics(s, pos):
        delta = ""
        if pos and key == "OVR" and (change := s["ovr_end"] - s["ovr"]):
            delta = f'<i class="{"ok" if change > 0 else "bad"}">{change:+}</i>'
        values.append(f'<div><b>{value}{delta}</b><small>{esc(key)}</small></div>')
    return f'<div class="report-metrics">{"".join(values)}</div>'


def _nation(d, code):
    return flag(code, d) + esc(d.country_name(code, i18n.LANG))

def _club(d, cid):
    c = d.clubs.get(cid)
    if not c:
        return escape(str(cid))
    return f'<span class="report-crest" aria-hidden="true">{logo(c, 16)}</span>{esc(c["name"])}'

def _table(head, rows, cls=""):
    th = "".join(f"<th>{h}</th>" for h in head)
    return f'<table class="tbl {cls}"><thead><tr>{th}</tr></thead><tbody>{"".join(rows)}</tbody></table>'

def _tr(cells, cls="", stripe=None):
    style = f' style="--stripe:{stripe}"' if stripe else ""
    return f'<tr class="{cls}"{style}>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"

def _record(w, draw, loss, full):
    if not full:
        return f"{w}-{draw}-{loss}"
    return f'<span class="wdl"><span>{w}</span><span>{draw}</span><span>{loss}</span></span>'


def league_table_html(x, d, me, season=None, preview=False, full=False):
    t = x.get("table")
    if not t:
        return ""
    destinations = x.get("destinations") or {}
    rows = []
    visible = table_preview(t, me) if preview else t
    for i, record in enumerate(t, 1):
        if preview and record not in visible:
            continue
        cid, w, dr, l, gf, ga, pts = record
        cls = "me" if cid == me else ("first" if i == 1 else "")
        cells = [i, _club(d, cid), w + dr + l, _record(w, dr, l, full), f"{gf}:{ga}"]
        if full:
            cells.append(f"{gf - ga:+d}" if gf != ga else "0")
        cells.append(f"<b>{pts}</b>")
        dest = destinations.get(cid, {})
        labels = league_labels(dest)
        if destinations:
            tags = []
            for code, label in labels:
                entry = dest.get("entry")
                hint = f' title="{esc(qualification_basis(entry, d))}"' if entry and code == entry["code"] else ""
                tags.append(f'<span style="color:{theme.LEAGUE_COLORS[code]}"{hint}>{esc(label)}</span>')
            cells.append("".join(tags))
        rows.append(_tr(cells, cls, theme.LEAGUE_COLORS[labels[0][0]] if labels else None))
    r = x["result"]
    cap = tr("tbl.league_caption", r=r["rank"], n=r["n"], pts=r["pts"])
    head = ["#", tr("col.club"), tr("tbl.p"), _record(tr("tbl.w"), tr("tbl.d"), tr("tbl.l"), full), tr("tbl.goals")]
    if full:
        head.append("+/−")
    head.append(tr("tbl.pts"))
    note = ""
    if destinations:
        head.append(tr("tbl.forecast" if x.get("provisional") else "tbl.next"))
        if x.get("provisional"):
            note = f'<div class="cap">{esc(tr("tbl.provisional"))}</div>'
    badge = _badge(x["code"], season, d) if season else ""
    table = _table(head, rows, "league routes" if destinations else "league")
    if preview:
        return f'<div class="standings">{table}' + _jump("tables", tr("season.all") + svg("next")) + '</div>'
    title = league_title(x, season, d, flag((season or {}).get("league_country"), d))
    if full:
        return (f'<div class="standings full-league"><div class="table-title"><b>{badge}{title}</b>'
                f'<strong class="{"gold" if r["rank"] == 1 else "ok"}">{esc(cap)}</strong></div>{note}{table}</div>')
    return (f'<details class="sub dopen standings"><summary>{badge}{title} · <span class="{"gold" if r["rank"] == 1 else "muted"}">{esc(cap)}</span></summary>'
            + note + table + "</details>")

def _stage_table_html(x, d, me):
    t, r = x.get("table"), x["result"]
    if not t:
        return ""
    lp = len(t) > 8
    rows = []
    for i, (cid, pts, gd) in enumerate(t, 1):
        zone = ("z-top" if i <= 8 else "z-po" if i <= 24 else "z-out") if lp else ("z-top" if i <= 2 else "")
        rows.append(_tr([i, _club(d, cid), f"<b>{pts}</b>", f"{gd:+d}"], "me" if cid == me else zone))
    cap = tr("tbl.lp_caption", r=r["lp_rank"], n=r["lp_n"], pts=r["lp_pts"]) if lp and "lp_rank" in r else \
          tr("tbl.group_caption", g=r.get("group", "?"), p=r.get("gpos", "?")) if "gpos" in r else ""
    legend = f'<div class="cap">{esc(tr("tbl.lp_legend"))}</div>' if lp else ""
    table = _table(["#", tr("col.club"), tr("tbl.pts"), "+/−"], rows, "league")
    if lp and cap:
        return f'<details class="sub stage-table"><summary>{esc(cap)}</summary>{table}{legend}</details>'
    return table + (f'<div class="cap">{esc(cap)}</div>' if cap else "") + legend

def cup_path_html(x, d, me, season):
    r = x["result"]
    path = list(r.get("path") or [])
    if not path and r.get("vs"):
        path = [{"stage": r.get("stage") if r.get("stage") != "W" else "F", "vs": r["vs"], "score": r.get("score"), "won": r.get("won", r.get("stage") == "W")}]
    body = _stage_table_html(x, d, me)
    if path:
        rows = []
        for p in path:
            if p["won"] and p["stage"] == "F":
                mark = f'<span class="gold b">◆ {esc(tr("tbl.won_final"))}</span>'
            elif p["won"]:
                mark = f'<span class="ok">{esc(tr("tbl.through"))}</span>'
            else:
                mark = f'<span class="bad">{esc(tr("tbl.out"))}</span>'
            rows.append(_tr([esc(stage(p["stage"]).capitalize()), _club(d, p["vs"]), esc(score_text(p["score"])), mark]))
        body += _table([tr("tbl.round"), tr("tbl.opponent"), tr("tbl.score"), ""], rows, "path cup-path")
    won = r.get("stage") == "W"
    res = esc(club_result(x, d))
    return (f'<div class="table-title"><b>{_badge(x["code"], season, d)}{esc(lang_name(x))}</b>'
            f'<strong class="{"gold" if won else "muted"}">{res}</strong></div>{body}')

def details_html(d, s):
    comps = s.get("comps") or []
    me = s["club"]
    leagues = [x for x in comps if x["code"] in ("league", "youth") and not x.get("senior") and x.get("table")]
    cups = [x for x in comps if x["code"] not in ("league", "youth") and (x["result"].get("path") or x["result"].get("vs") or x.get("table"))]
    if not leagues and not cups:
        return ""
    buttons, panels = [], []
    for i, x in enumerate(leagues + cups):
        is_league = i < len(leagues)
        title = s.get("league_name") if x["code"] == "league" else None
        buttons.append(f'<button type="button" data-tournament="{i}" aria-pressed="{str(i == 0).lower()}">'
                       f'{_badge(x["code"], s, d)}{esc(title or lang_name(x))}</button>')
        table = league_table_html(x, d, me, s, full=True) if is_league else cup_path_html(x, d, me, s)
        panels.append(f'<div class="blk" data-tournament-panel="{i}"{"" if i == 0 else " hidden"}>{table}</div>')
    if len(panels) == 1:
        return panels[0]
    return (f'<div class="tournament-nav" role="group" aria-label="{esc(tr("web.details"))}">'
            f'{"".join(buttons)}</div>{"".join(panels)}')

def award_breakdown_html(top, limit=5):
    lines = award_breakdown_lines(top, limit)
    if not lines:
        return ""
    items = "".join(f'<div><b>{esc(label)}</b><div class="muted small">{"<br>".join(map(esc, detail.splitlines()))}</div></div>'
                    for label, detail in lines)
    note = f'<div class="muted small">{esc(tr("vote.explain"))}</div>' if "votes" in top[0] else ""
    return f'<details class="sub"><summary>{esc(tr("vote.breakdown"))}</summary><div class="pad lines">{note}{items}</div></details>'

def voting_html(b, d):
    if not b.get("ballots"):
        return ""
    head = ["#", tr("bdo.col_player"), tr("vote.first"), tr("vote.second"), tr("vote.third"), tr("vote.points")]
    rows = []
    for rank, player in enumerate(b["top"], 1):
        name = f'{esc(report_name(player["name"]))}<div class="muted small">{esc(d.clubs[player["club"]]["name"])}</div>'
        rows.append(_tr([rank, name, *player["places"][:3], f'<b>{player["votes"]}</b>'], "me" if player.get("me") else ""))
    results = (f'<details class="sub" data-votes><summary>{esc(tr("vote.results"))}</summary>'
               f'<div class="cap">{esc(voting_rules(b))}</div>{_table(head, rows, "bdo poll")}</details>')
    countries = []
    for code, name, profile, choices in country_ballots(b, d):
        ordered = "".join(f'<li>{esc(report_name(p["name"]))} <b class="gold">+{points}</b></li>' for p, points in choices)
        countries.append(f'<details><summary>{flag(code, d)}{esc(name)} <span class="muted small">· {esc(profile)}</span>'
                         f'<span class="jury-pick">{esc(report_name(choices[0][0]["name"]))}</span></summary><ol>{ordered}</ol></details>')
    return results + (f'<details class="sub"><summary>{esc(tr("vote.countries"))}</summary>'
                      f'<div class="ballots">{"".join(countries)}</div></details>')

def ballon_html(b, d):
    rows = []
    coach = b.get("coach")                         # карьера тренера: «me» - игрок вашего клуба
    for i, x in enumerate(b["top"], 1):
        me = x.get("me")
        if i > 10 and not me:
            continue
        who = report_name(x["name"])
        country = esc(d.country_name(x["nat"], i18n.LANG))
        club = _club(d, x["club"]) + " · " if x["club"] in d.clubs else ""
        name = f'<b>{esc(who)}</b><br><span class="muted small">{club}{flag(x.get("nat"), d)}{country}</span>'
        cells = [i, name, f'<b>{esc(x["pos"])}</b>', x["goals"], x["assists"]]
        if b.get("ballots"):
            cells.append(f'<b class="gold">{x["votes"]}</b>')
        rows.append(_tr(cells, "me" if me else ""))
    r = b.get("rank")
    if coach:
        mine = b.get("mine") or []
        names = ", ".join(f"{report_name(x['name'])} ({i})" for i, x in mine)
        foot = (f'<div>{esc(tr("bdo.coach_mine", names=names))}</div>' if mine
                else f'<div class="muted">{esc(tr("bdo.coach_none"))}</div>')
    elif r == 1:
        foot = f'<div class="gold b">{esc(tr("bdo.you_won"))}</div>'
    elif r:
        foot = f"<div>{esc(tr('bdo.place', r=r))}</div>"
        if b.get("ahead"):
            foot += f'<div class="muted">{esc(tr("bdo.ahead", names=", ".join(report_name(x["name"]) for x in b["ahead"])))}</div>'
    else:
        foot = f'<div class="muted">{esc(tr("bdo.not_nominated"))}</div>'
    head = ["#", tr("bdo.col_player"), tr("bdo.col_pos"), tr("col.go"), tr("col.a")]
    if b.get("ballots"):
        head.append(tr("vote.points"))
    breakdown = award_breakdown_html(b["top"], limit=10)
    return (f'<div class="ballon"><div class="gold b">{BALLON}{esc(tr("bdo.title", y=b["year"]))}</div>'
            f'{_table(head, rows, "bdo")}{foot}{breakdown}{voting_html(b, d)}</div>')

def season_winners_html(s, d):
    rows = list(season_winner_names(s, d))
    if not rows:
        return ""
    def row(entry, featured=False):
        code, competition, winner, national, country, federation = entry
        if country:
            mark = _badge(code, s, d, flag(country, d))
        else:
            mark = _badge(code, s, d, f'<span class="winner-federation">{esc(federation)}</span>')
        name = flag(winner, d) + esc(d.country_name(winner, i18n.LANG)) if national else _club(d, winner)
        title = f'<span class="world-name"><span>{mark}</span>{esc(competition)}</span>'
        team = f'<b class="world-team {"nat" if national else "gold"}">{name}</b>'
        return f'<div>{title}{team}</div>' if featured else _tr([title, team])

    leagues = [entry for entry in rows if entry[0] in d.leagues]
    preview = [row(entry, featured=True) for entry in rows if entry[0] in FEATURED_WINNERS]
    remaining = [row(entry) for entry in rows if entry[0] not in FEATURED_WINNERS and entry[0] not in d.leagues]
    body = _card(tr("report.winners"), f'<div class="world-featured">{"".join(preview)}</div>') if preview else ""
    if leagues:
        champions = [_tr([f'<span class="world-name">{_badge(code, s, d)}<span class="world-league">'
                          f'<span>{_nation(d, country)}</span><small>{esc(league)}</small></span></span>',
                          f'<b class="world-team gold">{_club(d, cid)}</b>'])
                     for code, league, cid, _, country, _ in leagues]
        body += _card(tr("season.leagues"), f'<table class="tbl path winner-rows"><tbody>{"".join(champions)}</tbody></table>')
    if remaining:
        body += (f'<details class="sub"><summary>{esc(tr("report.all_winners"))}</summary>'
                 f'{_table([esc(tr("col.comp")), esc(tr("report.winner"))], remaining, "path winner-rows")}</details>')
    ranking = [_tr([rank, flag(code, d) + esc(name), ovr, points, delta])
               for code, rank, name, ovr, points, delta in ranking_rows(s, d)]
    if ranking:
        head = ["#", tr("report.nation"), "OVR", tr("report.fifa_score"), "+/−"]
        body += (f'<details class="sub"><summary>{esc(tr("report.fifa"))}</summary>'
                 f'{_table(head, ranking, "league")}</details>')
    return f'<div class="report-world">{body}</div>'

def club_qualification_html(s, d):
    text = qualification_text(s, d)
    return f'<div class="club-entry gold">{esc(text)}</div>' if text else ""

def _card(title, body, action=""):
    return (f'<section class="blk"><div class="bh">{title}{action}</div>{body}</section>')


def _player_hero(c, d, s):
    name = report_name(c.name)
    surname = name.split()[-1] if name.split() else ""
    tag = esc(tr("report.loan_tag")) if s["loan"] else ""
    return (f'<div class="player-banner"><div class="kit" aria-hidden="true">'
            f'<b>{esc(surname)}</b><strong>{shirt_number(c.pos)}</strong></div>'
            f'<div class="profile">{logo(d.clubs[s["club"]], 52)}<div><strong>{esc(name)}</strong>'
            f'<div class="bio"><b>{esc(c.pos)}</b> · {esc(s["club_name"])} {tag}'
            f'<span class="origin">{_nation(d, c.nat)} · {esc(tr("career.age", n=s["age"]))}</span></div></div></div>'
            f'{metrics(s, c.pos)}</div>')


def _attribute_card(pos, s):
    rows = []
    for code, label, before, after in attributes(pos, s):
        diff = after - before
        color = "ok" if diff > 0 else "bad" if diff < 0 else "muted"
        rows.append(f'<div class="skill"><span>{esc(label)} <small>{code}</small></span>'
                    f'<progress value="{after}" max="99" aria-label="{esc(label)}"></progress>'
                    f'<span>{before} → <b>{after}</b></span><b class="{color}">{diff:+}</b></div>')
    hint = tr("season.start") + " → " + tr("season.finish") if rows else tr("season.missing")
    return _card(tr("season.skills"), f'<div class="cap">{hint}</div>' + "".join(rows))


def _club_stats(c, d, s):
    gk = c.pos == "GK"
    head = [tr("col.comp"), tr("col.g"), tr("col.csh" if gk else "col.go")]
    if not gk:
        head.append(tr("col.a"))
    rows = []
    for x in s.get("comps") or []:
        _, won = outcome(x)
        name = _badge(x["code"], s, d) + league_title(x, s, d, flag(s.get("league_country"), d))
        if x.get("senior"):
            name += f' <span class="muted">({esc(tr("report.senior_tag"))})</span>'
        result = f'<div class="res {"gold" if won else "muted"}">{esc(club_result(x, d))}</div>'
        rows.append(_tr([name + result, x["games"]] + ([x["cs"]] if gk else [x["goals"], x["assists"]])))
    rows.append(_tr([tr("report.club_total"), s["games"]] + ([s["cs"]] if gk else [s["goals"], s["assists"]]), "total"))
    body = _table(head, rows, "comps")
    if stats := s.get("actions"):
        body += (f'<details class="sub"><summary>{esc(tr("actions.title"))}</summary>'
                 f'<div class="pad small">{esc(tr("actions.games", **stats))}<br>{esc(action_text(c.pos, stats))}</div></details>')
    return _card(esc(s["club_name"]), body)


def brackets_html(s, d, me):
    tournaments = []
    for code, title, champion, columns in national_brackets(s, d):
        prizes = national_prizes(s, code, lambda nat: _nation(d, nat))
        if prizes:
            prizes = f'<details class="sub"><summary>{tr("nat.prizes")}</summary>{prizes}</details>'
        choices = [tr("season.tree")] + [label for label, _ in columns]
        buttons = "".join(f'<button type="button" data-round="{i}" aria-pressed="{str(i == 0).lower()}">{esc(label)}</button>'
                          for i, label in enumerate(choices))
        rounds = []
        for label, games in columns:
            matches = []
            for a, b, goals, winner, note in games:
                sides = []
                for team, goals_for in zip((a, b), goals):
                    cls = "advanced" if team == winner else ""
                    sides.append(f'<div class="{cls}"><span>{_nation(d, team)}</span><b>{goals_for}</b></div>')
                own = " own" if me in (a, b) else ""
                detail = f'<small>{esc(note)}</small>' if note else ""
                matches.append(f'<div class="ko-slot"><div class="ko-game{own}">{"".join(sides)}{detail}</div></div>')
            rounds.append(f'<section><h4>{esc(label)}</h4>{"".join(matches)}</section>')
        tournaments.append(f'<details class="sub ko"><summary>{_badge(code, s, d)}{esc(title)}'
                           f'<span>{svg("awards")}{_nation(d, champion)}</span></summary>'
                           f'<div class="ko-picker">{"".join(buttons)}</div>'
                           f'<div class="ko-tree" tabindex="0" aria-label="{esc(title)}">{"".join(rounds)}</div>{prizes}</details>')
    return _card(tr("season.brackets"), "".join(tournaments)) if tournaments else ""


def _national_group(group, me):
    title, head, records = group
    rows = []
    for cells, code, route in records:
        color = theme.GROUP_COLORS.get(route)
        if color:
            cells = [*cells[:-1], f'<span style="color:{color}">{esc(cells[-1])}</span>']
        rows.append(_tr(cells, "me" if code == me else "", color))
    table = _table(head, rows, "league routes" if len(head) > 2 else "league")
    return (f'<details class="sub nat-group"><summary>{esc(title)}</summary>'
            f'<div class="standings">{table}</div></details>')


def _national(c, d, s):
    intl = s.get("intl") or {}
    rows, results = [], []
    gk = c.pos == "GK"
    for e, apps, description, places in national_rows(s, d, lambda code: _nation(d, code)):
        name = esc(nat_comp_name(e, d))
        badge = _badge(e["code"], s, d, svg("flag"))
        if apps:
            rows.append(_tr([badge + name, apps] + ([] if gk else [e["goals"], e["assists"]])))
        if not description:
            continue
        group = _national_group(places, c.nat) if places else ""
        results.append(f'<div class="nat-row"><b>{badge}{name}</b><div>{description}</div>{group}</div>')
    body = f'<div class="cap">{esc(national_status(s))}</div>'
    if rows:
        head = [tr("col.comp"), tr("season.played")] + ([] if gk else [tr("col.go"), tr("col.a")])
        rows.append(_tr([tr("season.personal"), intl["caps"]] + ([] if gk else [intl["goals"], intl["assists"]]), "total"))
        body += _table(head, rows, "comps") + f'<div class="cap">{tr("season.appearances")}</div>'
    name = tr("report.nat_title", c=d.country_name(c.nat, i18n.LANG))
    right = _card(tr("season.results"), "".join(results)) if results else ""
    return f'<div class="report-pair">{_card(flag(c.nat, d) + esc(name), body)}{right}</div>' + brackets_html(s, d, c.nat)


def tournaments(d, s, tables):
    rows = []
    for x in s.get("comps") or []:
        result, won = outcome(x)
        name = s["league_name"] if x["code"] == "league" else lang_name(x)
        mark = _badge(x["code"], s, d)
        rows.append(f'<div class="tour-row">{mark}<span>{esc(name)}</span>'
                    f'<b class="{"gold" if won else "muted"}">{svg("awards") if won else ""}{esc(result)}</b></div>')
    if not rows:
        return ""
    link = _jump("tables", tr("season.tables") + svg("next")) if tables else ""
    return _card(tr("season.club"), "".join(rows) + club_qualification_html(s, d), link)


def podium(b, d):
    if not b or not b.get("top"):
        return ""
    rows = []
    for i, x in enumerate(b["top"][:5], 1):
        nation = _nation(d, x["nat"]) if x.get("nat") in d.countries else ""
        title = esc(d.clubs.get(x["club"], {}).get("name", ""))
        mark = logo(d.clubs[x["club"]], 28) if x["club"] in d.clubs else ""
        rows.append(f'<div class="podium-row {"ok" if x.get("me") else ""}"><small>{i}</small>{mark}'
                    f'<span><b>{esc(report_name(x["name"]))}</b><small>{title} · {nation}</small></span>'
                    f'<b>{x.get("votes", "")}</b></div>')
    if b.get("ballots"):
        rows.append(_jump("awards", svg("stats") + tr("season.votes") + svg("next"),
                          "summary-link vote-shortcut", 'data-show-votes'))
    return _card(BALLON + esc(tr("bdo.title", y=b["year"])), "".join(rows),
                 _jump("awards", tr("season.top") + svg("next")))


def season_html(c, d, s):
    note = f'<div class="muted">{esc(tr("report.youth_note"))}</div>' if s["youth"] else ""
    hon = [f'<div class="{"nat" if t["cat"] == "national" else "gold"}">◆ {esc(trophy_name(t))}</div>'
           for t in s["trophies"]]
    hon += [f'<div class="award">★ {esc(a)}</div>' for a in season_award_names(s)]
    honours = _card(tr("report.honours"), '<div class="pad lines">' + ("".join(hon) or tr("report.no_trophies")) + '</div>')
    b = s.get("ballon")
    awards = ballon_html(b, d) if b else ""
    events = [f'<div class="ev">• {esc(event_text(e))}</div>' for e in s["events"]]
    events += [f'<div>▸ {esc(chronicle_text(e, d))}</div>' for e in s.get("chronicle") or []]
    chronicle = ""
    if events:
        chronicle = (f'<details class="blk sub"><summary>{svg("book")}{tr("chron.title")}</summary>'
                     f'<div class="pad lines">{"".join(events)}</div></details>')
    intl = s.get("intl") or {}
    shortcut = ""
    if s.get("nat_comps"):
        line = intl_line(intl["caps"], intl["goals"], intl["assists"]) if intl.get("caps") else national_status(s)
        shortcut = _jump("nation", _nation(d, c.nat) + f'<span>{esc(line)}</span>' + svg("next"), "blk nat-link")
    tables = details_html(d, s)
    home = (note + f'<div class="report-pair">{tournaments(d, s, tables)}{podium(b, d) or honours}</div>'
            f'<div class="report-pair">{shortcut}{chronicle}</div>')
    views = {"home": home, "stats": f'<div class="report-pair">{_club_stats(c, d, s)}{_attribute_card(c.pos, s)}</div>',
             "nation": _national(c, d, s) if s.get("nat_comps") else "",
             "tables": tables, "awards": honours + awards, "world": season_winners_html(s, d)}
    return dashboard(s, _player_hero(c, d, s), views)
