"""Индивидуальная статистика: голы и передачи, сухие матчи, средняя оценка за сезон, очки для Золотого мяча.

Одна и та же модель считает сезон и для вашего игрока, и для звёзд мира (stars.py), поэтому награды
сравнивают всех по одним правилам: статистика + трофеи команды + класс игрока.
"""
import math
from collections import defaultdict
from statistics import median
from .player import clamp
from .positions import GOAL_RATE, ASSIST_RATE, RATE_SENS
from .world import binom, poisson
from .performance import SIDE, WEIGHTS, action_index

def rates(pos, ovr, team, opp, attrs=None):
    """Ожидаемые голы и передачи за матч. team - OVR своей команды, opp - средний OVR соперников."""
    m = math.exp(clamp((ovr - opp) / RATE_SENS[pos], -1.5, 1.2)) * math.exp(clamp((team - opp) / 35.0, -0.6, 0.6))
    m = min(m, 2.75)
    g, a = GOAL_RATE[pos] * m, ASSIST_RATE[pos] * m
    if attrs:
        g *= clamp(1 + (attrs[1] - ovr) / 120, 0.7, 1.4)
        a *= clamp(1 + (attrs[2] - ovr) / 150, 0.75, 1.3)
    return g, a

def _nb(rng, mu, cap):
    """Отрицательно-биномиальное число (Пуассон со случайной интенсивностью): сезоны бывают удачными и нет."""
    if mu <= 0:
        return 0
    lam = rng.gammavariate(10.0, mu / 10.0)
    return min(poisson(rng, lam), cap)

def produce(rng, pos, ovr, team, opp, games, attrs=None, mult=1.0, style=None):
    """-> (голы, передачи, ожидаемые голы, ожидаемые передачи) за games матчей.
    style - (множитель голов, множитель передач) от ведущей ноги и роста (Player.style)."""
    if games <= 0:
        return 0, 0, 0.0, 0.0
    g, a = rates(pos, ovr, team, opp, attrs)
    sg, sa = style or (1.0, 1.0)
    mu_g, mu_a = games * g * mult * sg, games * a * mult * sa
    cap = int(games * 1.6) + 1
    return _nb(rng, mu_g, cap), _nb(rng, mu_a, cap), mu_g, mu_a

def cs_rate(team, opp):
    """Доля сухих матчей команды."""
    return clamp(0.30 * math.exp((team - opp) / 10.0), 0.04, 0.62)

def clean_sheets(rng, games, team, opp):
    r = cs_rate(team, opp)
    return sum(1 for _ in range(games) if rng.random() < r), games * r

# ---------- средняя оценка за сезон (как у статистических сайтов: 6.0 слабо, 6.7 норма, 7.3+ отлично, 8+ выдающийся) ----------
BENCH = {p: GOAL_RATE[p] + 0.7 * ASSIST_RATE[p] for p in GOAL_RATE}       # «норма» для позиции
W_ATT = {"ST": 1.0, "CF": 1.0, "LW": 1.0, "RW": 1.0, "CAM": 0.9, "LM": 0.8, "RM": 0.8, "CM": 0.65, "CDM": 0.4,
         "LB": 0.4, "RB": 0.4, "CB": 0.25, "GK": 0.5}

def season_rating(pos, apps, goals, assists, cs, ovr, league_ovr, rank, n, team_ga_pg, league_ga_pg):
    if apps <= 0:
        return None
    if pos == "GK":
        att = (cs / apps) / 0.30
    else:
        att = ((goals + 0.7 * assists) / apps) / BENCH[pos]
    deff = clamp(league_ga_pg / max(0.35, team_ga_pg), 0.4, 2.2) if team_ga_pg is not None else 1.0
    w = W_ATT[pos]
    rel = w * att + (1 - w) * deff
    team = 1 - 2 * (rank - 1) / max(1, n - 1) if n else 0.0
    r = 6.0 + 0.95 * math.log(1 + 1.2 * clamp(rel, 0, 6)) + 0.15 * team + 0.01 * clamp(ovr - league_ovr, -10, 10)
    return round(clamp(r, 5.5, 9.3), 2)

# ---------- очки Золотого мяча / символических сборных ----------
# вес гола, передачи, матча, сухого матча
PTS_W = {"ST": (1.0, 0.7, 0.0, 0.0), "CF": (1.0, 0.75, 0.0, 0.0), "LW": (1.05, 0.8, 0.05, 0.0), "RW": (1.05, 0.8, 0.05, 0.0),
         "CAM": (1.1, 0.85, 0.08, 0.0), "LM": (1.15, 0.85, 0.1, 0.0), "RM": (1.15, 0.85, 0.1, 0.0), "CM": (1.3, 0.95, 0.2, 0.0),
         "CDM": (1.5, 1.0, 0.25, 0.0), "LB": (1.4, 1.0, 0.15, 0.12), "RB": (1.4, 1.0, 0.15, 0.12), "CB": (1.6, 1.0, 0.15, 0.2),
         "GK": (0.0, 0.0, 0.15, 0.6)}
CONT_PTS = {"UCL": {"W": 25, "F": 14, "SF": 8, "QF": 4, "R16": 1.5}, "UEL": {"W": 10, "F": 5, "SF": 3, "QF": 1},
            "UECL": {"W": 5, "F": 2.5, "SF": 1}, "USC": {"W": 2}, "LIB": {"W": 14, "F": 7, "SF": 4, "QF": 2},
            "SUD": {"W": 5, "F": 2.5, "SF": 1}, "ACLE": {"W": 8, "F": 4, "SF": 2}, "CCC": {"W": 6, "F": 3, "SF": 1.5}}
NAT_PTS = {"WC": {"W": 30, "F": 16, "SF": 10, "QF": 4, "R16": 1}, "EURO": {"W": 18, "F": 9, "SF": 5, "QF": 2},
           "CA": {"W": 18, "F": 9, "SF": 5, "QF": 2}, "AFCON": {"W": 10, "F": 5, "SF": 3}, "ASIAN": {"W": 10, "F": 5, "SF": 3},
           "GOLD": {"W": 5, "F": 2.5}, "OFCNC": {"W": 1}, "UNL": {"W": 4, "F": 2}}

def club_team_points(comps, ls, tier=1):
    """Очки за успехи клуба: comps - турниры клуба (world.club_comps)."""
    return sum(club_result_points(c, ls, tier) for c in comps)

def club_result_points(comp, ls, tier=1):
    lf = ls / 100.0
    r, code = comp["result"], comp["code"]
    stage = r.get("stage")
    if code == "league":
        if r["rank"] == 1:
            return (14 if tier == 1 else 2) * lf
        return 2 * lf if r["rank"] <= 4 and tier == 1 else 0.0
    if code == "cup":
        return {"W": 4, "F": 1}.get(stage, 0) * lf
    if code in ("league_cup", "supercup"):
        return (1.5 if code == "league_cup" else 1) * lf if stage == "W" else 0.0
    return CONT_PTS.get(code, {}).get(stage, 0.0)


def club_award_result(comp, ls, tier):
    result = comp["result"]
    stage = result.get("stage")
    if comp["code"] == "league":
        stage = "W" if result["rank"] == 1 else None
    return {"code": comp["code"], "name_en": comp["name_en"], "name_ru": comp["name_ru"],
            "stage": stage, "rank": result.get("rank"), "points": club_result_points(comp, ls, tier)}


def _title_stats(comp, perf):
    won = comp["result"].get("rank") == 1 if comp["code"] == "league" else comp["result"].get("stage") == "W"
    if not won or "goals" not in perf:
        return {}
    late = [m for m in comp["result"].get("path", []) if m["stage"] in LATE_STAGE_WEIGHT and m.get("score")]
    return {"title_stats": dict(games=perf["games"], team_games=comp["team_games"],
                                goals=perf["goals"], assists=perf["assists"], cs=perf["cs"],
                                late_games=sum(len(m["score"].get("legs") or ()) or 1 for m in late))}


def club_award_results(comps, performances, ls, tier):
    return [dict(club_award_result(comp, ls, tier), share=perf["games"] / comp["team_games"], tier=tier,
                 **_title_stats(comp, perf))
            for comp, perf in zip(comps, performances)
            if award_participation(perf["games"], comp["team_games"])
            and club_result_points(comp, ls, tier)]


def award_participation(games, team_games):
    return games >= max(1, math.ceil(0.25 * team_games))

def nat_points(stages):
    """stages: [(код турнира, стадия)] сборной за сезон."""
    return sum(NAT_PTS.get(code, {}).get(st, 0) for code, st in stages)

# Поправка для награды лучшему молодому игроку.
BDO_APPEAL = {"GK": 0.7, "CB": 0.8, "LB": 0.8, "RB": 0.8, "CDM": 0.9, "CM": 0.95}

# В Золотом мяче смягчаем преимущество от низкой нормы голов и передач
# и командных сухих матчей только в оценке личной игры за сезон.
BALLON_PERFORMANCE_WEIGHT = {
    "GK": 0.60, "CB": 0.65, "LB": 0.70, "RB": 0.70,
    "CDM": 0.70, "CM": 0.80, "LM": 0.95, "RM": 0.95, "CAM": 0.95,
}

def ballon_points(pos, apps, goals, assists, cs, ls, ovr, team_pts):
    wg, wa, wp, wc = PTS_W[pos]
    ind = (goals * wg + assists * wa + apps * wp + cs * wc) * (0.25 + 0.75 * ls / 100.0)
    return round(ind + team_pts + (ovr - 80) * 1.2, 1)


DEFENCE_SHARE = {"GK": 1.0, "CB": 0.6, "LB": 0.35, "RB": 0.35}
LATE_STAGE_WEIGHT = {"QF": 0.55, "SF": 0.8, "F": 1.0}
LATE_COMP_WEIGHT = {"UCL": 1.0, "UEL": 0.75, "UECL": 0.55, "LIB": 0.9, "SUD": 0.55,
                    "ACLE": 0.65, "CCC": 0.55, "cup": 0.45, "league_cup": 0.3, "WC": 1.15, "EURO": 0.95,
                    "CA": 0.9, "AFCON": 0.7, "ASIAN": 0.65, "GOLD": 0.5, "OFCNC": 0.35, "UNL": 0.45}


def award_match_rate(pos, games, goals, assists, clean, expected_clean=None):
    """Относительная результативность с поправкой на обычные показатели позиции."""
    if not games:
        return 0.0
    attack = (goals + 0.7 * assists) / (games * BENCH[pos]) if pos != "GK" else 0.0
    weight = DEFENCE_SHARE.get(pos, 0.0)
    if not weight:
        return attack
    expected = expected_clean if expected_clean is not None else 0.30 * games
    # Смешиваем базовую долю и ожидание для этой команды; сглаживание сдерживает короткие серии.
    defence = (clean + 3.6) / (0.15 * games + 0.5 * expected + 3.6)
    return (1 - weight) * attack + weight * defence


def _international_minutes(rng, pos, share, duration):
    if pos == "GK" or rng.random() < share * 0.65:
        return duration
    if rng.random() < share:
        return rng.randint(60, duration - 1)
    return rng.randint(5, 45)


def competition_performance(rng, pos, ovr, team, comp, share, opponent_ovr, attrs=None, mult=1.0, style=None):
    """На ЧМ, ЧЕ и Копа Америка учитываем каждый матч, включая дополнительное время."""
    detailed = comp["code"] in ("WC", "EURO", "CA")
    result = comp["result"]
    fixtures = [(match["stage"], match["vs"], score, 120 if detailed and match["score"].get("et") else 90)
                for match in result.get("group_matches", []) + result.get("path", [])
                if (detailed or match["stage"] in LATE_STAGE_WEIGHT) and match.get("score")
                for score in (match["score"].get("legs") or [match["score"]["g"]])]
    opp = comp["opp"] or team
    games = binom(rng, max(0, comp["team_games"] - len(fixtures)), share)
    goals, assists, mu_g, mu_a = produce(rng, pos, ovr, team, opp, games, attrs, mult, style)
    defensive = pos in DEFENCE_SHARE
    clean, mu_clean = clean_sheets(rng, games, team, opp) if defensive else (0, 0.0)
    matches = []
    played_minutes = team_minutes = defensive_games = goals_against = shutouts = 0
    for stage, rival, (scored, conceded), duration in fixtures:
        team_minutes += duration
        if rng.random() >= share:
            continue
        if detailed:
            minutes = _international_minutes(rng, pos, share, duration)
            played_minutes += minutes
            if minutes >= 60:
                defensive_games += 1
                goals_against += conceded
                shutouts += int(conceded == 0)
        else:
            minutes = rng.randint(60, 90) if rng.random() < 0.8 else rng.randint(15, 59)
        opponent = opponent_ovr(rival)
        g, a, eg, ea = produce(rng, pos, ovr, team, opponent, 1, attrs, mult * minutes / 90, style)
        g = min(g, scored)
        a = min(a, scored - g)
        cs = int(defensive and conceded == 0 and minutes >= 60)
        games += 1
        goals += g
        assists += a
        clean += cs
        mu_g += eg
        mu_a += ea
        mu_clean += cs_rate(team, opponent) if defensive and minutes >= 60 else 0
        if stage in LATE_STAGE_WEIGHT:
            matches.append({"code": comp["code"], "stage": stage, "vs": rival, "minutes": minutes,
                            "goals": g, "assists": a, "cs": cs})
    perf = {"games": games, "goals": goals, "assists": assists, "cs": clean, "matches": matches,
            "expected": (mu_g, mu_a, mu_clean)}
    if detailed:
        perf.update(minutes=played_minutes, team_minutes=team_minutes, defensive_games=defensive_games,
                    goals_against=goals_against, shutouts=shutouts)
    return perf


def award_late_stage(pos, matches):
    defence = DEFENCE_SHARE.get(pos, 0.0)
    return sum(LATE_COMP_WEIGHT[match["code"]] * LATE_STAGE_WEIGHT[match["stage"]]
               * ((1 - defence) * (1.45 * match["goals"] + match["assists"])
                  + defence * (0.45 * match["minutes"] / 90 + 0.9 * match["cs"]))
               for match in matches if match["code"] in LATE_COMP_WEIGHT)


def world_cup_points(pos, perf, team_games):
    """Три части награды чемпиона мира. Эпизодический выход не даёт полных очков."""
    share = perf["minutes"] / perf["team_minutes"]
    title = round(8 * min(1, share / 0.5), 1)
    scale = ((0.90, 5), (0.75, 4), (0.60, 3), (0.40, 2), (0.10, 1))
    time = next((points for threshold, points in scale if share >= threshold), 0)
    # Норма за весь турнир, чтобы один удачный выход на замену не давал максимум.
    attack = min(1, (perf["goals"] + 0.7 * perf["assists"]) / max(2, 2.25 * BENCH[pos] * team_games))
    defence = clamp((perf["defensive_games"] + perf["shutouts"] - 0.5 * perf["goals_against"])
                    / (1.5 * team_games), 0, 1)
    weight = W_ATT[pos] if pos != "GK" else 0
    # Верх шкалы доступен за выдающийся турнир, а не просто за выходы в основе.
    impact = round(19 * (weight * attack + (1 - weight) * defence) ** 2, 1)
    return {"title": title, "time": time, "impact": impact}


def national_award_result(finals, comp, perf, pos):
    code, stage = finals["code"], finals["result"].get("stage")
    points = NAT_PTS.get(code, {}).get(stage, 0.0)
    if not points or not perf["games"]:
        return None
    champion = code == "WC" and stage == "W"
    if not champion and not award_participation(perf["games"], finals["team_games"]):
        return None
    result = {"code": code, "name_en": comp["name_en"], "name_ru": comp["name_ru"], "stage": stage,
              "points": points}
    if stage == "W" and not champion:
        result.update(_title_stats(finals, perf))
        if "title_stats" in result:
            result["share"] = perf["games"] / finals["team_games"]
    if stage == "W" and perf.get("team_minutes"):
        result.update(share=perf["minutes"] / perf["team_minutes"], minutes=perf["minutes"],
                      team_minutes=perf["team_minutes"])
        if champion:
            result["wc_parts"] = world_cup_points(pos, perf, finals["team_games"])
            result["wc_stats"] = {"games": perf["games"], "goals": perf["goals"], "assists": perf["assists"]}
            if W_ATT[pos] < 1:
                result["wc_stats"].update(shutouts=perf["shutouts"], goals_against=perf["goals_against"])
    return result


def national_finals_comp(event):
    info = event["info"]
    if event["kind"] == "final":
        return {"code": event["code"], "team_games": event["games"], "opp": event["opp"], "result": info}
    if event["kind"] == "unl" and info.get("final_path"):
        return {"code": "UNL", "team_games": len(info["final_path"]), "opp": event["opp"],
                "result": {"path": info["final_path"], "stage": info["finals"]["stage"]}}
    return None


def award_evidence(pos, performances, results):
    totals = {key: sum(p[key] for p in performances) for key in ("games", "goals", "assists", "cs")}
    matches = [match for p in performances for match in p["matches"]]
    prizes = [prize for p in performances for prize in p.get("prizes", [])]
    return {
        "award_rate": award_match_rate(pos, totals["games"], totals["goals"], totals["assists"], totals["cs"],
                                       sum(p["expected"][2] for p in performances)),
        "award_late": award_late_stage(pos, matches),
        "award_evidence": dict(totals, matches=matches, results=results, prizes=prizes),
    }


# Отдельная шкала ЗМ. Общие CONT_PTS и NAT_PTS используются и в других наградах.
# Фиксированные 25 за ЧМ остаются только для старых результатов без разбивки по минутам.
BALLON_RESULTS = {"UCL": {"W": 22, "F": 6, "SF": 3, "QF": 2}, "WC": {"W": 25}}


def ballon_result_points(result):
    if "wc_parts" in result:
        return round(sum(result["wc_parts"].values()), 1)
    return BALLON_RESULTS.get(result.get("code"), {}).get(result["stage"], 0.75 * result["points"])


def _scored_result(result, pos, matches):
    maximum = ballon_result_points(result)
    stats = result.get("title_stats")
    if not stats or result["stage"] != "W":
        return dict(result, vote_points=maximum)
    # Оцениваем конкретный турнир. Короткие выходы в плей-офф учитываем по минутам.
    defence = DEFENCE_SHARE.get(pos, 0)
    def impact(games, goals, assists, cs):
        attack = min(1, (goals + .7 * assists) / max(1, 2 * BENCH[pos] * games))
        return (1 - defence) * attack + defence * min(1, cs / (.5 * games))

    participation = min(1, result["share"] / .75)
    quality = impact(stats["games"], stats["goals"], stats["assists"], stats["cs"])
    factor = participation * (.75 + .25 * quality)
    if stats["late_games"]:
        late = [m for m in matches if m["code"] == result["code"]]
        minutes = sum(m["minutes"] for m in late)
        play = min(1, minutes / (75 * stats["late_games"]))
        decisive = impact(stats["late_games"], *(sum(m[k] for m in late) for k in ("goals", "assists", "cs")))
        factor = participation * (.75 + .15 * quality + .05 * play + .05 * decisive)
    return dict(result, vote_points=round(maximum * factor, 1), maximum=maximum, contribution=factor)


def ballon_title_bonus(results):
    """Один лучший бонус с учётом участия в каждом выигранном турнире."""
    wins = {r["code"]: r.get("contribution", min(1, r["share"] / 0.75)) for r in results
            if r["stage"] == "W" and r.get("share", 0) >= 0.25 and r.get("tier", 1) == 1}
    league = wins.get("league", 0)
    cup = wins.get("cup", 0)
    ucl = wins.get("UCL", 0)
    extra = max(wins.get(code, 0) for code in ("supercup", "league_cup", "USC"))
    wc, euro, copa = (wins.get(code, 0) for code in ("WC", "EURO", "CA"))
    treble = min(league, cup, ucl)
    # При равенстве показываем связку со сборной (например, Копа Америка и требл).
    bonuses = {
        "wc_ucl": 5 * min(wc, ucl),
        "wc_league_ucl": 7 * min(wc, league, ucl),
        "wc_treble": 10 * min(wc, treble),
        "euro_ucl": 3 * min(euro, ucl),
        "euro_treble": 6 * min(euro, treble),
        "copa_ucl": 2 * min(copa, ucl),
        "copa_treble": 5 * min(copa, treble),
        "domestic_double": min(league, cup),
        "continental_double": 3 * min(league, ucl),
        "treble": 5 * treble,
        "treble_plus": 6 * min(treble, extra),
    }
    key = max(bonuses, key=bonuses.get)
    return {key: round(bonuses[key], 1)} if bonuses[key] else {}


def rank_ballon(candidates):
    """Оценка сезона до голосования. Один расчёт для звёзд мира и героя."""
    rates = defaultdict(list)
    for player in candidates:
        if player["apps"] >= 15:
            pos = player["pos"]
            rates[SIDE.get(pos, pos)].append(player["award_rate"])
    centres = {pos: max(0.75, (median(cohort) * len(cohort) + 5) / (len(cohort) + 5))
               for pos, cohort in rates.items()}
    ranked = []
    for player in candidates:
        role = SIDE.get(player["pos"], player["pos"])
        relative = player["award_rate"] / centres.get(role, 1.0)
        evidence = player["award_evidence"]
        # Для всей линии атаки две трети оценки результативности идут по общей
        # норме форварда. Одинаковые голы на разных флангах стоят одинаково.
        if role in ("LW", "CF", "ST") and evidence.get("games"):
            output = (evidence["goals"] + .7 * evidence["assists"]) / evidence["games"]
            relative = (relative + 2 * output / (BENCH["ST"] * centres.get("ST", 1.0))) / 3
        if actions := evidence.get("actions"):
            share = WEIGHTS[role][0]
            technique = action_index(player["pos"], evidence, actions)
            relative = share * relative + (1 - share) * technique
        weight = BALLON_PERFORMANCE_WEIGHT.get(player["pos"], 1.0)
        workload = min(1.08, math.sqrt(player["apps"] / 42))
        league = 0.4 + 0.6 * player["ls"] / 100
        results = [_scored_result(r, player["pos"], evidence.get("matches", ())) for r in evidence["results"]]
        parts = {
            "performance": round(38 * math.log1p(clamp(relative, 0, 5)) * workload * league * weight, 1),
            "deciding": round(min(14.0, player["award_late"] * 14 / 9), 1),
            "titles": round(sum(r["vote_points"] for r in results if r["stage"] == "W"), 1),
            **ballon_title_bonus(results),
            "progress": round(sum(r["vote_points"] for r in results if r["stage"] != "W"), 1),
            "ovr": round((player["ovr"] - 80) * 0.15, 1),
        }
        if evidence.get("prizes"):
            parts["international"] = round(min(8, sum(v for _, v in evidence["prizes"])), 1)
        ranked.append(dict(player, pts=round(sum(parts.values()), 1), parts=parts,
                           award_evidence=dict(evidence, results=results)))
    ranked.sort(key=lambda player: (-player["pts"], -player["parts"]["performance"], player.get("id", "")))
    return ranked
