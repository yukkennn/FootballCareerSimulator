"""Звёзды мира: соперники вашего игрока в борьбе за Золотой мяч, символические сборные и бутсы.

На старте (сезон 2026/27) это реальные звёзды с клубами по данным до лета 2026 года (могли смениться).
Каждый сезон звёзды играют за свои клубы и сборные по той же модели, что и ваш игрок (stats.py), стареют,
переходят в другие клубы и уходят из элиты. Реальные перспективные игроки (PROSPECTS) растут вне элиты и попадают в звёзды,
только если раскрылись; у молодых звёзд и перспективных игроков потенциал в каждой карьере свой. Известные игроки клубов
(NOTABLE, pool["others"]) живут своей жизнью и первыми занимают освободившиеся места среди звёзд; когда реальные игроки
заканчиваются - молодые таланты со сгенерированными именами.
"""
import csv
import random
from collections import defaultdict
from .paths import DATA
from .player import clamp
from .positions import GROUP
from .stats import (season_rating, club_team_points, nat_points, ballon_points, award_evidence,
                    club_award_results, competition_performance, national_award_result, national_finals_comp)
from .world import sigmoid
from .national import generation_boost

POOL = 90
# Реальные игроки - в data/real_players.csv (tier: star - звёзды мира с первого сезона; prospect - перспективные игроки 16-22 лет;
# notable - известные игроки клубов). Возраст - в сезоне 2026/27, клубы - по данным до лета 2026 года (могли смениться).
#   star:     растут к потенциалу (pot_lo = pot_hi; у молодых в каждой карьере свой, см. young_pot), борются за Золотой мяч;
#   prospect: живут вне элиты и попадают в звёзды мира, только если дорастут до OVR 80; потенциал в каждой карьере свой
#             (от pot_lo до pot_hi, примерно каждый четвёртый не раскрывается и остаётся ниже pot_lo);
#   notable:  стареют, развиваются и переходят в другие клубы; заполняют освободившиеся места среди звёзд мира раньше
#             сгенерированных талантов; видны в составах клубов и на трансферном рынке тренера.
def _load_real():
    starters, prospects, notable = [], [], []
    with open(DATA / "real_players.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            base = (r["name"], r["nat"], r["pos"], int(r["age"]), int(r["ovr"]))
            if r["tier"] == "star":
                starters.append(base + (int(r["pot_hi"]), r["club"]))
            elif r["tier"] == "prospect":
                prospects.append(base + (int(r["pot_lo"]), int(r["pot_hi"]), r["club"]))
            else:
                notable.append(base + (int(r["pot_lo"]), int(r["pot_hi"]), r["club"]))
    return starters, prospects, notable

# STARTERS: (имя, сборная, позиция, возраст, OVR, потенциал, клуб); PROSPECTS и NOTABLE: (..., OVR, pot_lo, pot_hi, клуб)
STARTERS, PROSPECTS, NOTABLE = _load_real()
PROMOTE_OVR = 80        # перспективный игрок с таким OVR входит в звёзды мира
PROSPECT_GIVE_UP = 24   # в этом возрасте не доросший до элиты перестаёт считаться перспективным
OTHER_TO_STAR = 80      # известный игрок клуба с таким OVR (и не старше 31) может занять освободившееся место среди звёзд
OTHER_RETIRE = 37       # известные игроки уходят из футбола в этом возрасте (или раньше, если OVR упал ниже 64)
OTHERS_MIN = 300        # меньше известных игроков клубов не бывает: когда реальные уходят, приходят сгенерированные
PROTECTED = set()       # клубы, составом которых управляет тренер: мир не переводит игроков ни из них, ни в них

# ---------- имена новых талантов: game/names.py ----------
from .names import gen_name, NAMES, REGION, CONF_REGION   # noqa: F401  (gen_name используют и другие модули)
REGEN_NATS = {"FRA": 10, "ESP": 9, "ENG": 9, "BRA": 9, "GER": 7, "ARG": 7, "POR": 6, "NED": 5, "ITA": 5, "BEL": 4, "CRO": 2, "NOR": 2,
              "URU": 2, "COL": 2, "MAR": 2, "SEN": 2, "NGA": 2, "CIV": 2, "USA": 2, "JPN": 2, "TUR": 2, "DEN": 2, "SUI": 1, "AUT": 1,
              "POL": 1, "KOR": 1, "SRB": 1, "ECU": 1, "GHA": 1, "CMR": 1, "ALG": 1, "SWE": 1, "SCO": 1, "GEO": 1, "UKR": 1, "CZE": 1}
GROUP_TARGET = {"GK": 9, "DEF": 24, "MID": 28, "ATT": 29}   # состав пула звёзд по линиям (в сумме POOL)
REGEN_POS = {"GK": 2, "CB": 4, "LB": 2, "RB": 2, "CDM": 2, "CM": 4, "CAM": 3, "LM": 1, "RM": 1, "LW": 3, "RW": 3, "CF": 1, "ST": 5}

MAX_PER_CLUB = 4          # больше звёзд в одном клубе не собирается

def _elite_clubs(world, min_ovr, pool=None):
    full = set()
    if pool:
        cnt = {}
        for s in pool["list"]:
            cnt[s["club"]] = cnt.get(s["club"], 0) + 1
        full = {c for c, n in cnt.items() if n >= MAX_PER_CLUB}
    return [c for c in world.club_league if not world.d.clubs[c]["reserve"] and world.team_ovr(c) >= min_ovr and c not in full
            and c not in PROTECTED]

def young_pot(rng, pot, age):
    """Потенциал молодой звезды в этой карьере: указанный - лишь ориентир. Обычно около него, иногда выше, иногда игрок застревает."""
    if age > 23:
        return float(pot)
    u = rng.random()
    if u < 0.15:
        return round(pot - rng.uniform(3, 6), 1)          # не раскрылся
    if u > 0.90:
        return round(min(97.0, pot + rng.uniform(1, 3)), 1)
    return round(pot + rng.gauss(0, 1.2), 1)

def prospect_pot(rng, lo, hi):
    """Потенциал перспективного игрока: ~25% не раскрываются (ниже lo), большинство ближе к нижней границе, ~15% к верхней."""
    u = rng.random()
    if u < 0.25:
        return round(rng.uniform(lo - 5, lo), 1)
    if u < 0.85:
        return round(rng.triangular(lo, hi, lo + 0.3 * (hi - lo)), 1)
    return round(rng.uniform(lo + 0.6 * (hi - lo), hi), 1)

def new_pool(world, rng):
    pool = {"next": 1, "list": [], "prospects": []}
    for name, nat, pos, age, ovr, pot, club in STARTERS:
        if club not in world.club_league:
            continue
        pool["list"].append({"id": f"s{pool['next']}", "name": name, "nat": nat, "pos": pos, "age": age, "ovr": float(ovr),
                             "pot": young_pot(rng, pot, age), "club": club, "real": True})
        pool["next"] += 1
    for name, nat, pos, age, ovr, lo, hi, club in PROSPECTS:
        if club not in world.club_league:
            continue
        pool["prospects"].append({"id": f"s{pool['next']}", "name": name, "nat": nat, "pos": pos, "age": age, "ovr": float(ovr),
                                  "pot": prospect_pot(rng, lo, hi), "club": club, "real": True, "prospect": True})
        pool["next"] += 1
    pool["others"] = []
    for name, nat, pos, age, ovr, lo, hi, club in NOTABLE:
        if club not in world.club_league:
            continue
        pool["others"].append({"id": f"s{pool['next']}", "name": name, "nat": nat, "pos": pos, "age": age, "ovr": float(ovr),
                               "pot": round(rng.uniform(lo, hi), 1) if hi > lo else float(hi), "club": club, "real": True})
        pool["next"] += 1
    fill(pool, world, rng)
    return pool

def all_players(pool):
    """Все известные игроки мира: звёзды, перспективные и известные игроки клубов."""
    return pool["list"] + pool.get("prospects", []) + pool.get("others", [])

def players_at(pool, cid):
    """Известные игроки клуба (по убыванию OVR)."""
    return sorted((s for s in all_players(pool) if s["club"] == cid), key=lambda s: -s["ovr"])

def find(pool, pid):
    return next((s for s in all_players(pool) if s["id"] == pid), None)

def move(s, club, world):
    """Переход игрока в другой клуб: сила обоих клубов в мире меняется (world.player_moved)."""
    frm = s.get("club")
    s["club"] = club
    if world is not None and frm != club:
        world.player_moved(s["ovr"], frm, club)

def add_other(pool, name, nat, pos, age, ovr, pot, club, real=False):
    """Новый известный игрок (например, купленный тренером игрок с рынка): дальше живёт в мире как остальные."""
    s = {"id": f"s{pool['next']}", "name": name, "nat": nat, "pos": pos, "age": age, "ovr": float(ovr), "pot": float(pot),
         "club": club, "real": real}
    pool["next"] += 1
    pool.setdefault("others", []).append(s)
    return s

def regen(pool, world, rng):
    d = world.d
    weights = REGEN_NATS.copy()
    for country, generation in world.generations.items():
        boost = generation_boost(generation, world.year)
        if boost and country in world.nat:
            weights[country] = weights.get(country, 0) + boost * 0.35
    nat = rng.choices(list(weights), weights=list(weights.values()))[0]
    have = {}
    for x in pool["list"]:
        have[GROUP[x["pos"]]] = have.get(GROUP[x["pos"]], 0) + 1
    need = {g: GROUP_TARGET[g] - have.get(g, 0) for g in GROUP_TARGET}
    short = [g for g, v in need.items() if v > 0]
    poss = [x for x in REGEN_POS if not short or GROUP[x] in short]
    pos = rng.choices(poss, weights=[REGEN_POS[x] for x in poss])[0]
    pot = clamp(rng.gauss(89.5, 2.6), 85, 97)
    ovr = max(80.0, pot - rng.uniform(4, 9))
    home = [c for c in _elite_clubs(world, 74, pool) if d.clubs[c]["country"] == nat]
    elite = _elite_clubs(world, 77, pool) or _elite_clubs(world, 70)
    club = rng.choice(home) if home and rng.random() < 0.45 else rng.choices(elite, weights=[world.score[c] ** 2 for c in elite])[0]
    s = {"id": f"s{pool['next']}", "name": gen_name(rng, nat, d.countries[nat]["conf"]), "nat": nat, "pos": pos,
         "age": rng.randint(18, 20), "ovr": round(ovr, 1), "pot": round(pot, 1), "club": club, "real": False}
    pool["next"] += 1
    return s

def fill(pool, world, rng):
    """Добор звёзд до POOL: сначала лучшие реальные известные игроки (OVR 80+, не старше 31), потом сгенерированные таланты."""
    others = pool.setdefault("others", [])
    while len(pool["list"]) < POOL:
        cand = [s for s in others if s["ovr"] >= OTHER_TO_STAR and s["age"] <= 31]
        if cand:
            best = max(cand, key=lambda s: s["ovr"])
            others.remove(best); pool["list"].append(best)
        else:
            pool["list"].append(regen(pool, world, rng))

def _evolve_others(pool, world, rng):
    """Известные игроки клубов: возраст и форма, иногда переход в клуб своего уровня, уход из футбола."""
    keep = []
    for s in pool.setdefault("others", []):
        _age_one(s, rng)
        if s["age"] >= OTHER_RETIRE or (s["ovr"] < 64 and not s.get("international") and not s.get("squad")):   # игроки состава тренера - только по возрасту
            continue
        if s["club"] not in world.club_league:
            s["club"] = rng.choice(list(world.club_league))
        team = world.team_ovr(s["club"])
        if s["club"] not in PROTECTED and not s.get("loan_from") and rng.random() < (0.12 if abs(s["ovr"] - team) > 4 else 0.06):   # не по уровню - уходит чаще
            cands = [c for c in world.club_league if not world.d.clubs[c]["reserve"] and abs(world.team_ovr(c) - s["ovr"]) <= 3
                     and c != s["club"] and c not in PROTECTED]
            if cands:
                move(s, rng.choice(cands), world)
        keep.append(s)
    pool["others"] = keep
    # реальные игроки со временем уходят: список известных игроков пополняется сгенерированными (по уровню клубов)
    while len(pool["others"]) < OTHERS_MIN:
        pool["others"].append(regen_other(pool, world, rng))

def regen_other(pool, world, rng):
    """Сгенерированный известный игрок клуба: клуб - чаще сильный, OVR около уровня клуба, возраст 18-29."""
    d = world.d
    clubs = [c for c in world.club_league if not d.clubs[c]["reserve"] and world.team_ovr(c) >= 66 and c not in PROTECTED]
    club = rng.choices(clubs, weights=[max(1.0, world.score[c]) ** 1.5 for c in clubs])[0]
    team = world.team_ovr(club)
    lc = d.leagues[world.club_league[club]]["country"]
    nat = lc if rng.random() < 0.55 else rng.choices(list(REGEN_NATS), weights=list(REGEN_NATS.values()))[0]
    age = rng.randint(18, 29)
    ovr = clamp(team + rng.gauss(0, 2.5) - (3 if age <= 20 else 0), 60, 86)
    pot = ovr + (rng.uniform(2, 8) if age <= 22 else rng.uniform(0, 2))
    pos = rng.choices(list(REGEN_POS), weights=list(REGEN_POS.values()))[0]
    s = {"id": f"s{pool['next']}", "name": gen_name(rng, nat, d.countries[nat]["conf"]), "nat": nat, "pos": pos, "age": age,
         "ovr": round(ovr, 1), "pot": round(min(pot, 92), 1), "club": club, "real": False}
    pool["next"] += 1
    return s

def league_ga_pg(res, lid):
    t = res["tables"][lid]
    return sum(t["ga"].values()) / max(1, len(t["order"]) * t["games"])

def simulate(pool, world, res, rng):
    """Сезон звёзд. -> список итогов (статистика, оценка, очки Золотого мяча)."""
    return _simulate_players(pool["list"], world, res, rng)


def _simulate_players(players, world, res, rng):
    out, cache = [], {}
    for s in players:
        cid = s["club"]
        if cid not in world.club_league:
            continue
        comps = cache.get(cid) or cache.setdefault(cid, world.club_comps(res, cid))
        team, ovr, pos = world.team_ovr(cid), s["ovr"], s["pos"]
        share = min(0.95, sigmoid((ovr - team + 4) / 3.0))
        if rng.random() < 0.25:
            share *= rng.uniform(0.5, 0.9)                        # травма
        apps = goals = assists = cs = 0
        lg = {"apps": 0, "goals": 0, "assists": 0, "cs": 0}
        tg_total = 0
        performances = []
        for c in comps:
            tg = c["team_games"]; tg_total += tg
            perf = competition_performance(rng, pos, ovr, team, c,
                                           share * (0.8 if c["code"] in ("cup", "league_cup") else 1), world.team_ovr)
            performances.append(perf)
            n, g, a, k = (perf[key] for key in ("games", "goals", "assists", "cs"))
            apps += n; goals += g; assists += a; cs += k
            if c["code"] == "league":
                lg = {"apps": n, "goals": g, "assists": a, "cs": k}
        league = comps[0]
        lid = league["lid"]
        lcountry = world.d.leagues[lid]["country"]
        ls = world.league_strength(lcountry)
        tier = world.d.leagues[lid]["tier"]
        club_pts = club_team_points(comps, ls, tier) if apps >= 0.35 * tg_total else 0.0
        results = club_award_results(comps, performances, ls, tier)
        nat = s["nat"]
        stages = []
        if nat in world.nat:
            nat_ovr = world.nat_ovr(nat)
            records = res.get("international")
            if records is not None or rng.random() < sigmoid((ovr - nat_ovr + 5) / 2.0):
                nat_share = 0.3 + 0.65 * sigmoid((ovr - nat_ovr + 1) / 3.0)
                for event in res["nat_season"][nat]:
                    finals = national_finals_comp(event)
                    if not finals:
                        continue
                    if records is not None:
                        perf = records.get(s["id"], {}).get(event["code"])
                        if not perf:
                            continue
                    else:
                        perf = competition_performance(rng, pos, ovr, nat_ovr, finals, nat_share, world.nat_ovr, mult=0.9)
                    performances.append(perf)
                    code, stage = finals["code"], finals["result"]["stage"]
                    if perf["games"]:
                        stages.append((code, stage))
                    result = national_award_result(finals, world.d.comps[code], perf, pos)
                    if result:
                        results.append(result)
        pts = ballon_points(pos, apps, goals, assists, cs, ls, ovr, club_pts + nat_points(stages))
        r = league["result"]
        lgames = max(1, league["team_games"])
        rating = season_rating(pos, apps, goals, assists, cs, ovr, league["opp"], r["rank"], r["n"], r["ga"] / lgames, league_ga_pg(res, lid))
        out.append({"id": s["id"], "name": s["name"], "nat": s["nat"], "pos": pos, "age": s["age"], "ovr": round(ovr), "club": cid,
                    "league": lid, "apps": apps, "goals": goals, "assists": assists, "cs": cs, "lg": lg, "lg_team_games": lgames,
                    "rating": rating, "pts": pts, "ls": ls, "country": lcountry, "opponent": league["opp"],
                    "conceded": r["ga"] / lgames, **award_evidence(pos, performances, results)})
    return out


def complete_finalists(pool, world, res, rng, coach_club=None):
    """У малоизвестных клубов часть состава моделируется только силой команды.
    Раскрываем по одному игроку недостающих линий и сохраняем их в мире карьеры.
    """
    clubs = {cid for cup in res["cont"].values() for cid, result in cup["res"].items()
             if result.get("stage") in ("W", "F")}
    for country in ("ENG", "ESP", "ITA", "GER", "FRA"):
        clubs.add(res["tables"][world.d.top_league[country]]["order"][0])
    lines = defaultdict(set)
    for player in all_players(pool):
        lines[player["club"]].add(GROUP[player["pos"]])
    for cid in sorted(clubs - PROTECTED):
        if cid == coach_club or cid not in world.club_league:
            continue
        country = world.d.leagues[world.club_league[cid]]["country"]
        for line, positions in (("GK", ("GK",)), ("DEF", ("CB", "LB", "RB")),
                                ("MID", ("CM", "CDM", "CAM")), ("ATT", ("ST", "LW", "RW", "CF"))):
            if line in lines[cid]:
                continue
            pos = rng.choice(positions)
            ovr = round(clamp(world.team_ovr(cid) + rng.gauss(0, 2), 60, 86), 1)
            name = gen_name(rng, country, world.d.countries[country]["conf"])
            add_other(pool, name, country, pos, rng.randint(22, 29), ovr, ovr + 1, cid)


def additional_candidates(pool, world, res, seed, coach_club=None):
    """Считаем остальных тем же способом, не расходуя случайные числа матчей и трансферов."""
    complete_finalists(pool, world, res, random.Random(f"rosters/{seed}/{res['year']}"), coach_club)
    rng = random.Random(f"ballon/{seed}/{res['year']}")
    return _simulate_players(pool.get("prospects", []) + pool.get("others", []), world, res, rng)


def _age_one(s, rng):
    """Год жизни звезды или перспективного игрока: рост к потенциалу до 28 лет, плато, спад после 30."""
    s["age"] += 1
    a, o = s["age"], s["ovr"]
    if a <= 23:
        # игроки тренера (и его арендованные) растут по сыгранным минутам: без игры - втрое медленнее
        m = s["loan_min"] if "loan_min" in s else (s.get("min_season") if s.get("squad") else None)
        k = 1.0 if m is None else min(1.15, 0.35 + 0.9 * m)
        o += max(0.0, s["pot"] - o) * rng.uniform(0.2, 0.45) * k + rng.gauss(0, 0.5)
    elif a <= 28:
        o += max(0.0, s["pot"] - o) * rng.uniform(0.1, 0.35) + rng.gauss(0, 0.7)
    elif a <= 30:
        o += rng.gauss(-0.3, 0.8)
    else:
        o -= {31: 0.7, 32: 1.1, 33: 1.5, 34: 1.9, 35: 2.3}.get(a, 2.8) + abs(rng.gauss(0, 0.6))
    s["ovr"] = round(min(o, 97.0), 1)

def _grow_prospects(pool, world, rng):
    """Перспективные игроки: кто дорос до элиты - в звёзды мира (сильный клуб может забрать его к себе), кто не успел к 24 - уходит."""
    left = []
    for s in pool.setdefault("prospects", []):
        _age_one(s, rng)
        if s["ovr"] >= PROMOTE_OVR:
            if s["club"] not in world.club_league or (s["club"] not in PROTECTED and not s.get("loan_from") and world.team_ovr(s["club"]) < 76 and rng.random() < 0.5):
                cands = _elite_clubs(world, 78, pool)
                if cands:
                    move(s, rng.choices(cands, weights=[world.score[c] ** 2 for c in cands])[0], world)
            pool["list"].append(s)
        elif s["age"] < PROSPECT_GIVE_UP:
            left.append(s)
    pool["prospects"] = left

def evolve(pool, world, rng):
    """Конец сезона: возраст, рост/спад, уход из элиты, переходы, перспективные игроки, новые таланты."""
    _evolve_others(pool, world, rng)          # до звёзд: выпавшие из элиты в этом сезоне не стареют дважды
    keep = []
    for s in pool["list"]:
        _age_one(s, rng)
        a = s["age"]
        if a >= 38 or (a >= 33 and s["ovr"] < 81) or s["ovr"] < 79:
            if a < OTHER_RETIRE and s["ovr"] >= 64:              # ушёл из элиты, но ещё играет: доигрывает как известный игрок клуба
                pool.setdefault("others", []).append(s)
            continue
        if s["club"] not in world.club_league:
            s["club"] = rng.choice(_elite_clubs(world, 76, pool) or _elite_clubs(world, 70))
        team = world.team_ovr(s["club"])
        r = 1.0 if s["club"] in PROTECTED or s.get("loan_from") else rng.random()      # составом клуба тренера управляет тренер
        if a >= 31 and r < 0.10:
            rich = [c for c in world.club_league if world.d.leagues[world.club_league[c]]["country"] in ("KSA", "USA")
                    and world.team_ovr(c) >= 69 and c not in PROTECTED]
            if rich:
                move(s, rng.choice(rich), world)
        elif s["ovr"] >= team + 1 and r < 0.18:
            cands = [c for c in _elite_clubs(world, max(team + 1, 79), pool) if c != s["club"]]
            if cands:
                move(s, rng.choices(cands, weights=[world.score[c] ** 2 for c in cands])[0], world)
        keep.append(s)
    pool["list"] = keep
    _grow_prospects(pool, world, rng)
    fill(pool, world, rng)
