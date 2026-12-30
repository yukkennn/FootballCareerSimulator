"""Общие для сайта и настольной игры данные отчёта за конкретный сезон."""
import csv
from functools import lru_cache
from html import escape

from . import i18n
from .i18n import tr
from .paths import DATA
from .positions import attr_names
from .text import group_letter, lang_name, nat_result, stage
from .world import KO_STAGE


@lru_cache(maxsize=1)
def badges():
    # В браузере в виртуальной ФС есть каталог данных, а картинки раздаёт сайт.
    with (DATA / "competition_badges.csv").open(encoding="utf-8-sig") as f:
        return {row["competition"]: row["file"] for row in csv.DictReader(f)}


DATED_BADGES = {"WC": 2026, "EURO": 2028, "CWC": 2025}


def badge_file(code, season):
    if code in DATED_BADGES and (season or {}).get("year") != DATED_BADGES[code] - 1:
        return f"{code}-cup.svg"
    if code == "league":
        code = season.get("league")
    elif code in ("cup", "league_cup", "supercup"):
        code = f'{season["league_country"]}-{code}'
    return badges().get(code)


def league_title(comp, season, d, flag):
    title = escape(lang_name(comp))
    country = (season or {}).get("league_country")
    if country in d.countries and comp.get("code") == "league":
        name = escape(d.country_name(country, i18n.LANG))
        title = title.replace(f"({name})", f" · {flag}{name}")
    return title


def attributes(pos, season):
    start, end = season.get("attrs_start") or [], season.get("attrs_end") or []
    return [(name, tr("skill." + name), before, after)
            for name, before, after in zip(attr_names(pos), start, end)]


def season_metrics(s, pos=None):
    if pos is None:
        return [(tr("season.rank"), s["rank"]), (tr("season.goal"), s["target"]),
                (tr("season.points"), 3 * s["w"] + s["d"]), (tr("season.cups"), len(s["trophies"])),
                (tr("sc.rating"), round(s["rating"]))]
    stats = [(tr("season.games"), s["games"])]
    if pos == "GK":
        stats.append((tr("season.cs"), s["cs"]))
    else:
        stats.extend([(tr("season.goals"), s["goals"]), (tr("season.assists"), s["assists"])])
    return stats + [(tr("col.rating"), f'{s["rating"]:.2f}' if s.get("rating") else "—"),
                    ("OVR", s["ovr_end"])]


def outcome(comp):
    result = comp["result"]
    if comp["code"] in ("league", "youth"):
        rank = result["rank"]
        return (tr("season.champion") if rank == 1 else tr("season.place", n=rank)), rank == 1
    code = result.get("stage") or "early"
    return stage(code).capitalize(), code == "W"


def national_status(season):
    intl = season.get("intl") or {}
    if not intl.get("called"):
        return tr("report.nat_not_called")
    if not intl.get("caps"):
        return tr("season.no_games")
    return tr("report.nat_called")


def national_rows(s, d, nation):
    """Разделяем матчи игрока и команды. Вставляем флаги только для известных соперников."""
    called = (s.get("intl") or {}).get("called")
    for e in s.get("nat_comps") or []:
        games = e.get("team_games")
        played = str(e["games"]) if games is None else f'{e["games"]} / {games}'
        appearances = played if called and (games or e["games"]) else ""
        opponents = {}

        def opponent(code):
            key = f"[{len(opponents)}]"
            opponents[key] = nation(code) if code in d.countries else escape(str(code))
            return key

        result = escape(nat_result(e, d, opponent))
        for key, label in opponents.items():
            result = result.replace(key, label)
        group = national_group(e, nation)
        if result or appearances:
            yield e, appearances, result, group


def national_group(event, nation):
    info = event.get("info") or {}
    standings = info.get("standings")
    if not standings and not info.get("table"):
        return None
    number = info.get("group")
    group = number if event["kind"] == "unl" or not number else group_letter(number)
    title = tr("group.title", g=group) if group else tr("season.group")
    head = ["#", tr("group.team")]
    if not standings:  # В старых сохранениях известен только порядок сборных.
        return title, head, [([i, nation(code)], code, "") for i, code in enumerate(info["table"], 1)]
    head.extend([tr("tbl.p"), "-".join(tr("tbl." + x) for x in "wdl"), tr("tbl.goals"), tr("tbl.pts"), tr("group.route")])
    rows = []
    for i, (code, w, draw, loss, gf, ga, pts, route) in enumerate(standings, 1):
        cells = [i, nation(code), w + draw + loss, f"{w}-{draw}-{loss}", f"{gf}:{ga}", pts,
                 tr("group." + route) if route else ""]
        rows.append((cells, code, route))
    return title, head, rows


def national_prizes(season, code, nation):
    rows = (season.get("winners") or {}).get("prizes", {}).get(code, [])
    if not rows:
        return ""
    html = ['<table class="nat-prizes" width="100%"><thead><tr><th>' + tr("nat.prizes")
            + '</th><th>' + tr("nat.stats") + '</th></tr></thead><tbody>']
    for key, name, nat, pos, games, goals, assists, cs, rating, bonus in rows:
        html.append(f'<tr><td><small>{tr("nat." + key)} · {pos} · +{bonus:g}</small><br>'
                    f'<b>{escape(name)}</b> · {nation(nat)}</td>'
                    f'<td align="center">{games} · {goals} · {assists} · {cs} · {rating:.2f}</td></tr>')
    return "".join(html) + "</tbody></table>"


def national_brackets(season, data):
    """Пары идут в порядке сетки. Победители соседних матчей встречаются в следующем раунде."""
    winners = season.get("winners") or {}
    for code, rounds in winners.get("brackets", {}).items():
        title = f'{lang_name(data.comps[code])} {season["year"] + 1}'
        columns = []
        for matches in rounds:
            games = []
            for a, b, score in matches:
                result = score.get("p") or score["g"]
                winner = a if result[0] > result[1] else b
                notes = []
                if score.get("et"):
                    notes.append(tr("score.et"))
                if score.get("p"):
                    notes.append(tr("score.pens", a=result[0], b=result[1]))
                games.append((a, b, score["g"], winner, " · ".join(notes)))
            columns.append((stage(KO_STAGE[len(matches) * 2]).capitalize(), games))
        yield code, title, winners["national"][code], columns


def table_preview(rows, club, limit=6):
    """Показываем лидеров и оставляем свою команду в поле зрения."""
    top = rows[:limit]
    if any(row[0] == club for row in top):
        return top
    own = next((row for row in rows if row[0] == club), None)
    return top[:-1] + [own] if own else top
