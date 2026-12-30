"""Заявки сборных и общая статистика матчей финальных турниров."""
import random
from collections import defaultdict
from .national import XI
from .positions import GROUP, GOAL_RATE, ASSIST_RATE
from .stats import LATE_STAGE_WEIGHT, national_finals_comp
from . import stars

SLOTS = {"GK": ["GK"] * 3, "DEF": ["CB", "LB", "CB", "RB"] * 2,
         "MID": ["CM", "CDM", "CAM", "CM", "LM", "RM", "CDM", "CM"],
         "ATT": ["ST", "LW", "RW", "CF", "ST", "LW", "RW"]}
WEIGHT = {"WC": 1, "EURO": .75, "CA": .7, "AFCON": .45, "ASIAN": .4,
          "GOLD": .35, "OFCNC": .15, "UNL": .25}


def callups(career, exclude=None):
    w = career.world
    rng = random.Random(f"national/{career.seed}/{career.year}")
    candidates = defaultdict(list)
    for p in stars.all_players(career.stars):
        if p["age"] >= 17 and p["club"] in w.club_league:
            candidates[p["nat"], GROUP[p["pos"]]].append(p)
    clubs = [(c, w.d.leagues[l]["country"], w.team_ovr(c)) for c, l in w.club_league.items()
             if c != exclude and c not in stars.PROTECTED and not w.d.clubs[c]["reserve"]]
    markets = {}
    squads = {}
    for nat in sorted(w.nat):
        squad = squads[nat] = []
        for line, slots in SLOTS.items():
            group = sorted(candidates[nat, line], key=lambda p: -p["ovr"])[:len(slots)]
            missing = slots.copy()
            for p in group:
                if p["pos"] in missing:
                    missing.remove(p["pos"])
            for pos in missing[:len(slots) - len(group)]:
                age = rng.randint(18, 31)
                level = 48 + w.d.nat_strength[nat] / 2.5
                ovr = round(max(43, min(85, level + rng.gauss(-3, 2.5))))
                key = nat, ovr // 4
                if key not in markets:
                    target = key[1] * 4 + 2
                    local = [c for c, country, rating in clubs if country == nat and abs(rating-target) <= 8]
                    markets[key] = local or [c for c, _, rating in clubs if abs(rating-target) <= 5] or [
                        c for c, _, rating in sorted(clubs, key=lambda item: item[2])[:100]]
                name = stars.gen_name(rng, nat, w.d.countries[nat]["conf"])
                p = stars.add_other(career.stars, name, nat, pos, age, ovr, ovr + max(0, 25-age),
                                    rng.choice(markets[key]))
                p["international"] = True
                group.append(p)
            squad.extend(group)
    return squads


def _play(rng, squad, code, info):
    fixtures = info.get("group_matches", []) + info.get("path", [])
    stats = {p["id"]: dict(games=0, goals=0, assists=0, cs=0, matches=[], minutes=0, team_minutes=0,
                            defensive_games=0, goals_against=0, shutouts=0, expected=(0, 0, 0), rating=0)
             for p in squad}
    lines = {line: [p for p in squad if GROUP[p["pos"]] == line] for line in XI}
    for match in fixtures:
        score = match["score"]
        duration = 120 if score.get("et") else 90
        gf, ga = score["g"]
        minutes = {}
        for line, count in XI.items():
            order = sorted(lines[line], key=lambda p: p["ovr"] + rng.gauss(0, 2.5), reverse=True)
            for p in order[:count]:
                minutes[p["id"]] = duration
            if line != "GK":
                for i in range(1 if line == "DEF" else 2):
                    sub = rng.randint(55, 85)
                    minutes[order[count-1-i]["id"]] = sub
                    minutes[order[count+i]["id"]] = duration - sub
        goals, assists = defaultdict(int), defaultdict(int)
        active = [p for p in squad if p["id"] in minutes]
        def pick(rates, skip=None):
            return rng.choices(active, weights=[rates[p["pos"]] * minutes[p["id"]] *
                               (1.06 ** (p["ovr"]-75)) if p["id"] != skip else 0 for p in active])[0]["id"]
        for _ in range(gf):
            scorer = pick(GOAL_RATE)
            goals[scorer] += 1
            if rng.random() < .76:
                assists[pick(ASSIST_RATE, scorer)] += 1
        for p in squad:
            pid = p["id"]
            s = stats[pid]
            s["team_minutes"] += duration
            if pid not in minutes:
                continue
            mins, g, a = minutes[pid], goals[pid], assists[pid]
            full = mins >= 60
            defender = GROUP[p["pos"]] in ("GK", "DEF")
            cs = int(full and not ga and defender)
            s["games"] += 1
            s["minutes"] += mins
            s["goals"] += g
            s["assists"] += a
            s["cs"] += cs
            s["defensive_games"] += int(full)
            s["shutouts"] += int(full and not ga)
            s["goals_against"] += ga if full else 0
            s["rating"] += min(10, 6.4 + .3 * (gf > ga) + g + .65*a + .6*cs - .15*ga*defender)
            if match["stage"] in LATE_STAGE_WEIGHT:
                s["matches"].append(dict(code=code, stage=match["stage"], vs=match["vs"],
                                         minutes=mins, goals=g, assists=a, cs=cs))
    for s in stats.values():
        s["rating"] = round(s["rating"] / max(1, s["games"]), 2)
        s["expected"] = (0, 0, .3 * s["defensive_games"])
    return stats


def _awards(code, entries):
    def merit(pair):
        p, s = pair
        return (s["rating"] - 6) * s["minutes"] / 90 + .3*s["goals"] + .2*s["assists"]
    ranked = sorted(entries, key=merit, reverse=True)
    winners = []
    def award(key, pair, points):
        p, s = pair
        bonus = round(points * WEIGHT[code], 2)
        s.setdefault("prizes", []).append([key, bonus])
        winners.append([key, p["name"], p["nat"], p["pos"], s["games"], s["goals"],
                        s["assists"], s["cs"], s["rating"], bonus])
    award("mvp", ranked[0], 6)
    scorer = max(ranked, key=lambda pair: (pair[1]["goals"], pair[1]["assists"], -pair[1]["minutes"]))
    if scorer[1]["goals"]:
        award("scorer", scorer, 4)
    young = next((pair for pair in ranked if pair[0]["age"] <= 21), None)
    if young:
        award("young", young, 1)
    for line, count in XI.items():
        best = [pair for pair in ranked if GROUP[pair[0]["pos"]] == line][:count]
        if line == "GK":
            award("keeper", best[0], 3)
        for pair in best:
            award("xi", pair, 2)
    return winners


def play_finals(career, squads, res, hero=None):
    if hero and res["called"]:
        team = squads[hero["nat"]]
        line = GROUP[hero["pos"]]
        team.remove(min((p for p in team if GROUP[p["pos"]] == line), key=lambda p: p["ovr"]))
        team.append(hero)
    records = res["international"] = {}
    prizes = res["prizes"] = {}
    for code, tournament in res["nat"].items():
        entries = []
        for nat in tournament["field"]:
            event = next(e for e in res["nat_season"][nat] if e["code"] == code and e["kind"] in ("final", "unl"))
            info = national_finals_comp(event)["result"]
            rng = random.Random(f"matches/{career.seed}/{res['year']}/{code}/{nat}")
            stats = _play(rng, squads[nat], code, info)
            for player in squads[nat]:
                s = stats[player["id"]]
                if s["games"]:
                    records.setdefault(player["id"], {})[code] = s
                    entries.append((player, s))
        prizes[code] = _awards(code, entries)
