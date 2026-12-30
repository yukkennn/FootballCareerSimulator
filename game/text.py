"""Тексты для отчётов: названия трофеев, наград, стадий, форматы денег."""
from .i18n import tr, LANG
from . import i18n
from .ballon import POINTS
from .names import report_name
from .performance import WEIGHTS, SIDE

def money(m):
    if m <= 0:
        return tr("offers.free")
    v = f"{m:.2f}".rstrip("0").rstrip(".") if m < 10 else f"{m:.1f}".rstrip("0").rstrip(".")
    if i18n.LANG == "ru":
        v = v.replace(".", ",")
    return tr("money.m", v=v)

def trophy_name(t):
    return t["name_ru"] if i18n.LANG == "ru" else t["name_en"]

FEATURED_WINNERS = ("UCL", "UEL", "UECL", "WC", "EURO")

def ranking_rows(s, d):
    ranking = (s.get("winners") or {}).get("ranking", {})
    for code, row in sorted(ranking.items(), key=lambda item: item[1]["rank"]):
        name = d.country_name(code, i18n.LANG)
        if row["golden"]:
            name += " · " + tr("report.golden")
        yield code, str(row["rank"]), name, f'{row["ovr"]:.1f}', f'{row["points"]:.1f}', f'{row["delta"]:+.1f}'

def season_winner_names(season, d):
    winners = season.get("winners") or {}
    for code, cid in winners.get("club", {}).items():
        comp = d.comps[code]
        yield code, lang_name(comp), cid, False, None, comp["confederation"] or "FIFA"
    for code, country in winners.get("national", {}).items():
        comp = d.comps[code]
        yield code, lang_name(comp), country, True, None, comp["confederation"] or "FIFA"
    for lid, cid in winners.get("leagues", {}).items():
        league = d.leagues[lid]
        yield lid, league["name"], cid, False, league["country"], None
    if winners.get("cups"):
        country = season["league_country"]
        cup_en, cup_ru, super_en, super_ru = d.cup_names(country)
        names = {
            "cup": (cup_ru, cup_en),
            "league_cup": ("Кубок английской лиги", "EFL Cup"),
            "supercup": (super_ru or f"Суперкубок ({d.country_name(country, 'ru')})",
                         super_en or f"{d.country_name(country, 'en')} Super Cup"),
        }
        for code, cid in winners["cups"].items():
            yield code, names[code][i18n.LANG != "ru"], cid, False, country, None

def qualification_basis(entry, d):
    return tr("qualification." + entry["basis"], place=entry.get("place"),
              holder=lang_name(d.comps[entry["holder"]]) if entry.get("holder") else "")

def qualification_text(season, d):
    entry = season.get("next_entry")
    if not entry:
        return ""
    route = tr("qualification." + entry["route"])
    if entry.get("stage"):
        route = f"{route} ({stage(entry['stage'])})"
    return tr("qualification.next", competition=lang_name(d.comps[entry["code"]]),
              basis=qualification_basis(entry, d), route=route)

def action_text(pos, stats):
    """Только показатели с ненулевым весом у этой позиции."""
    if not stats:
        return ""
    keys = ("shots", "creation", "passes", "control", "dribbles", "tackles", None, "aerial", "saves", "rating")
    weights = WEIGHTS[SIDE.get(pos, pos)][1]
    values = []
    for key, weight in zip(keys, weights):
        if not weight or not key or (key == "rating" and not stats.get("rating")):
            continue
        if key == "passes":
            values.append(tr("actions.passes", pct=100 * stats["completed"] / stats["passes"]))
        elif key == "saves":
            values.append(tr("actions.saves", pct=100 * stats["saves"] / max(1, stats["faced"]), **stats))
        else:
            values.append(tr("actions." + key, **stats))
    return " · ".join(values)

def voting_rules(b):
    return tr("vote.rules", n=len(b["ballots"]), points=", ".join(map(str, POINTS)))

def country_ballots(b, d):
    for country in sorted(b["ballots"], key=lambda c: d.country_name(c, i18n.LANG)):
        choices = [b["top"][place - 1] for place in b["ballots"][country]]
        yield country, d.country_name(country, i18n.LANG), tr("jury." + b["jury"][country]), list(zip(choices, POINTS))

def award_breakdown_lines(top, limit=5):
    lines = []
    for place, entry in enumerate(top[:limit], 1):
        parts = entry.get("parts")
        if not parts:
            continue
        details = [" · ".join(f"{tr('vote.' + key)} {points:+.1f}" for key, points in parts.items())]
        evidence = entry.get("award_evidence")
        if evidence:
            if evidence.get("prizes"):
                details.append(" · ".join(tr("nat." + key) for key, _ in evidence["prizes"]))
            defensive = entry.get("pos") in ("GK", "CB", "LB", "RB")
            stats = tr("vote.match_stats", **evidence)
            if defensive:
                stats += " · " + tr("vote.clean_sheets", n=evidence["cs"])
            details.append(stats)
            if actions := evidence.get("actions"):
                details.append(action_text(entry["pos"], actions))
            matches = evidence["matches"]
            if matches:
                counts = {key: sum(match[key] for match in matches) for key in ("minutes", "goals", "assists", "cs")}
                stats = tr("vote.late_stats", n=len(matches), **counts)
                if defensive:
                    stats += " · " + tr("vote.clean_sheets", n=counts["cs"])
                details.append(stats)
        results = evidence["results"] if evidence else entry.get("results", [])
        competitions = []
        for result in results:
            name = trophy_name(result)
            finish = stage(result["stage"]) if result["stage"] else tr("vote.league_place", n=result["rank"])
            points = result.get("vote_points", result["points"] * (0.75 if evidence else 1))
            if "team_minutes" in result:
                finish += ", " + tr("vote.minutes", **result)
            if "wc_parts" in result:
                details.append(tr("vote.wc_parts", **result["wc_parts"]))
                stats = tr("vote.wc_attack", **result["wc_stats"])
                if "shutouts" in result["wc_stats"]:
                    stats += " · " + tr("vote.wc_defence", **result["wc_stats"])
                details.append(stats)
            credit = f"+{points:.1f}"
            if "contribution" in result:
                stats = result["title_stats"]
                finish += ", " + tr("vote.title_stats", **stats)
                if entry["pos"] in ("GK", "CB", "LB", "RB"):
                    finish += ", " + tr("vote.title_cs", **stats)
                credit += " " + tr("vote.maximum", maximum=result["maximum"])
            competitions.append(f"{name} ({finish}) {credit}")
        if competitions:
            details.append(" · ".join(competitions))
        label = tr("vote.base", score=entry["pts"]) if "votes" in entry else f"{entry['pts']:.1f}"
        lines.append((f"{place}. {report_name(entry['name'])} — {label}", "\n".join(details)))
    return lines

def stage(code):
    return tr("stage." + code)

def stars_text(x):
    return "★" * int(x) + ("½" if x - int(x) >= 0.5 else "")

def event_text(e):
    if e["t"] == "injury":
        return tr("event.injury_serious" if e["serious"] else "event.injury", w=e["weeks"])
    return tr("event." + e["t"])

_SHORT = {"league": ("Чемпион", "Champion"), "title2": ("Победа в лиге", "League win"), "cup": ("Кубок", "Cup"), "league_cup": ("Кубок лиги", "League Cup"),
          "supercup": ("Суперкубок", "Super Cup"), "UCL": ("ЛЧ", "UCL"), "UEL": ("ЛЕ", "UEL"), "UECL": ("ЛК", "UECL"), "USC": ("Суперкубок УЕФА", "UEFA Super Cup"),
          "WC": ("ЧМ", "World Cup"), "EURO": ("ЧЕ", "EURO"), "CA": ("Копа Америка", "Copa América"), "AFCON": ("Кубок Африки", "AFCON"),
          "ASIAN": ("Кубок Азии", "Asian Cup"), "GOLD": ("Золотой кубок", "Gold Cup"), "OFCNC": ("Кубок ОФК", "OFC Cup"), "youth_league": ("Мол. лига", "Youth League"),
          "LIB": ("Либертадорес", "Libertadores"), "SUD": ("Судамерикана", "Sudamericana"), "ACLE": ("ЛЧ АФК", "AFC CL"), "CCC": ("Кубок КОНКАКАФ", "CONCACAF CC"), "UNL": ("Лига наций", "Nations League")}

def award_name(code, rank=None):
    """Название личной награды; для места в топ-30 Золотого мяча - с номером места."""
    if code == "ballon_top30" and rank:
        return tr("award.ballon_place", r=rank)
    return tr("award." + code)

def season_award_names(s):
    """Названия наград сезона (запись сезона из career.seasons)."""
    rank = (s.get("ballon") or {}).get("rank")
    names = [award_name(a, rank) for a in s["awards"]]
    if rank and rank > 3 and "ballon_top30" not in s["awards"]:     # сезоны из сохранений, где место в топ-30 ещё не записывалось
        names.append(award_name("ballon_top30", rank))
    return names

def chronicle_text(e, d):
    """Строка летописи карьеры (событие из Career._chronicle)."""
    k = e["k"]
    club = lambda: d.clubs[e["club"]]["name"] if e.get("club") in d.clubs else ""
    if k in ("debut", "first_goal"):
        return tr("chron." + k, club=club(), age=e.get("age", ""))
    if k == "nat_debut":
        return tr("chron.nat_debut", age=e["age"])
    if k in ("goals_mark", "games_mark", "caps_mark", "best_goals"):
        return tr("chron." + k, n=e["n"])
    if k in ("first_trophy", "big_trophy"):
        return tr("chron." + k, name=e["name_ru"] if i18n.LANG == "ru" else e["name_en"])
    if k == "award":
        return tr("chron.award", name=award_name(e["code"]))
    if k == "injury":
        return tr("chron.injury", w=e["weeks"])
    if k in ("move", "record_move"):
        return tr("chron." + k, club=club(), fee=money(e["fee"]))
    if k in ("promoted", "relegated", "captain", "loan"):
        return tr("chron." + k, club=club())
    return tr("chron." + k)

def short_trophy(code):
    ru, en = _SHORT.get(code, (code, code))
    return ru if i18n.LANG == "ru" else en

def league_labels(destination):
    """Короткие подписи у клуба в таблице, общие для обеих версий игры."""
    labels = []
    entry = destination.get("entry")
    if entry:
        code, rnd = entry["code"], entry.get("stage")
        label = short_trophy(code)
        if entry["route"] == "direct":
            label += " · " + tr("qualification.direct")
        elif rnd in ("Q1", "Q2", "Q3"):
            label += " · " + tr("tbl.qual_round", n=rnd[1])
        elif rnd in ("QPO", "QPRE"):
            label += " · " + tr("tbl.qual_playoff" if rnd == "QPO" else "tbl.qual_pre")
        elif entry["route"] != "regional":
            label += " · " + tr("qualification.qual")
        if entry["basis"] == "eps":
            label += " · " + tr("tbl.eps")
        elif entry["basis"] == "cup":
            label += " · " + tr("tbl.via_cup")
        elif entry["basis"] == "holder":
            label += " · " + tr("tbl.via_holder", cup=short_trophy(entry["holder"]))
        labels.append((code, label))
    if move := destination.get("move"):
        labels.append((move, tr("tbl." + move)))
    return labels

def _plural(n, ru, en):
    if i18n.LANG == "ru":
        n10, n100 = n % 10, n % 100
        f = ru[0] if (n10 == 1 and n100 != 11) else ru[1] if (2 <= n10 <= 4 and not 12 <= n100 <= 14) else ru[2]
    else:
        f = en[0] if n == 1 else en[1]
    return f"{n} {f}"

def intl_line(caps, goals, assists):
    pre = "Сборная: " if i18n.LANG == "ru" else "National team: "
    return pre + ", ".join([_plural(caps, ("матч", "матча", "матчей"), ("app", "apps")),
                            _plural(goals, ("гол", "гола", "голов"), ("goal", "goals")),
                            _plural(assists, ("передача", "передачи", "передач"), ("assist", "assists"))])

# ---------- результаты турниров ----------
def lang_name(obj):
    return obj["name_ru"] if i18n.LANG == "ru" else obj["name_en"]

def group_letter(i):
    return chr(64 + i) if 1 <= i <= 26 else str(i)

def score_text(sc):
    if not sc:
        return ""
    t = f"{sc['g'][0]}:{sc['g'][1]}"
    if sc.get("legs"):
        t += " (" + ", ".join(f"{a}:{b}" for a, b in sc["legs"]) + ")"
    if sc.get("et"):
        t += " " + tr("score.et")
    if sc.get("p"):
        t += ", " + tr("score.pens", a=sc["p"][0], b=sc["p"][1])
    return t

def club_result(c, d):
    """Итог клуба в турнире: место в лиге, стадия вылета с соперником и счётом, победа."""
    r, code = c["result"], c["code"]
    if code in ("league", "youth"):
        t = tr("res.league", r=r["rank"], n=r["n"], pts=r["pts"])
        if "w" in r:
            t += tr("res.wdl", w=r["w"], d=r["d"], l=r["l"])
        return t
    st = r.get("stage")
    if st == "W":
        if c.get("senior") and c["games"] <= 3 and code in ("cup", "league_cup"):
            return tr("res.team_won_cup")
        return tr("res.won", vs=d.clubs[r["vs"]]["name"], score=score_text(r["score"])) if r.get("vs") else stage("W")
    if st == "LP" and "lp_rank" in r:
        return tr("res.lp_out", r=r["lp_rank"], n=r["lp_n"])
    if st == "GS" and "gpos" in r:
        return tr("res.gs_out", p=r["gpos"])
    if r.get("vs"):
        return tr("res.lost", stage=stage(st or "early").capitalize(), vs=d.clubs[r["vs"]]["name"], score=score_text(r["score"]))
    return stage(st or "early")

def nat_comp_name(e, d):
    """Название турнира сборной для таблицы: «Отбор: Чемпионат мира 2030», «Лига наций УЕФА», «Товарищеские матчи»."""
    k, code = e["kind"], e["code"]
    if k == "friendly":
        return tr("nat.friendly")
    if k == "unl":
        return tr("nat.unl")
    full = f"{lang_name(d.comps[code])} {e['year']}"
    return tr("nat.qual", comp=full) if k == "qual" else full

def nat_result(e, d, country_name=None):
    """Итог сборной: место в отборочной группе, стыковые матчи, стадия на турнире с соперником и счётом."""
    k, info = e["kind"], e["info"]
    nat = country_name or (lambda c: d.country_name(c, i18n.LANG))
    if k == "friendly":
        return ""
    if k == "host":
        return tr("nat.host")
    if k == "notinv":
        return tr("nat.notinv")
    if k == "qual":
        t = tr("nat.qual_group", p=info["pos"], g=group_letter(info["group"]), pts=info["pts"])
        if info.get("po"):
            po = info["po"]
            t += tr("nat.po_won" if po["won"] else "nat.po_lost", vs=nat(po["vs"]), score=score_text(po["score"]))
        elif info.get("ic"):
            ic = info["ic"]
            t += tr("nat.ic_won" if ic["won"] else "nat.ic_lost", vs=nat(ic["vs"]), score=score_text(ic["score"]))
        else:
            t += tr("nat.qualified" if info["res"] == "Q" else "nat.not_qualified")
        return t
    if k == "unl":
        t = tr("nat.unl_group", L=info["league"], g=info["group"], p=info["pos"], pts=info["pts"])  # в Лиге наций группы нумеруются
        f = info.get("finals")
        if f:
            t += tr("nat.unl_fin_won", vs=nat(f["vs"]), score=score_text(f["score"])) if f["stage"] == "W" else \
                 tr("nat.unl_fin_lost", stage=stage(f["stage"]), vs=nat(f["vs"]), score=score_text(f["score"]))
        elif info["league"] == "A" and info["pos"] == 1:
            t += tr("nat.unl_no_finals")
        mv = info.get("move")
        if mv:
            t += tr("nat.unl_up" if mv["dir"] == "up" else "nat.unl_down", L=mv["to"])
        return t
    st = info.get("stage")
    if st == "W":
        return tr("res.won", vs=nat(info["vs"]), score=score_text(info["score"]))
    if st == "GS":
        return tr("nat.final_gs", p=info.get("gpos", "?"), pts=info.get("gpts", 0))
    return tr("res.lost", stage=stage(st).capitalize(), vs=nat(info["vs"]), score=score_text(info["score"]))

def group_line(e, d):
    info = e.get("info") or {}
    if e["kind"] in ("qual", "unl") and info.get("table"):
        return tr("nat.group_table", t=" · ".join(f"{i}. {d.country_name(c, i18n.LANG)}" for i, c in enumerate(info["table"], 1)))
    return ""
