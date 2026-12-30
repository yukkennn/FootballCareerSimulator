"""Золотой мяч: отбор кандидатов, жюри и бюллетени обеих карьер."""
import random
from collections import Counter
from functools import lru_cache

from .performance import action_index, season_actions
from .positions import POSITIONS
from .stats import NAT_PTS, rank_ballon
from .stars import additional_candidates

POINTS = (15, 12, 10, 8, 7, 5, 4, 3, 2, 1)
# Число журналистов и веса личной игры, результатов клуба, сборной и решающих матчей.
PROFILES = {
    "balanced": (35, (1, 1, 1, 1)),
    "individual": (20, (1.20, .90, .90, 1.05)),
    "titles": (15, (.90, 1.20, 1.15, 1)),
    "international": (10, (.95, .95, 1.30, 1.10)),
    "club": (10, (1.05, 1.20, .85, 1)),
    "decisive": (5, (1, 1, 1, 1.50)),
    "tactical": (5, (1, 1, 1, 1.05)),
}


def select_jury(countries, profiles, seed):
    """Действующие члены жюри сохраняют специализацию. Новые занимают вакансии."""
    seats = Counter({name: count for name, (count, _) in PROFILES.items()})
    for country in countries:
        if country in profiles:
            seats[profiles[country]] -= 1
    available = list(seats.elements())
    rng = random.Random(f"panel/{seed}")
    rng.shuffle(available)
    return {country: profiles.get(country) or available.pop() for country in countries}


@lru_cache(maxsize=512)
def journalist(seed, country, profile):
    """Предпочтения задаются один раз на карьеру, независимо от игрового генератора."""
    rng = random.Random(f"journalist/{seed}/{country}")
    individual, *team = PROFILES[profile][1]
    # В пределах профиля одни эксперты выше ценят игру на конкретном амплуа.
    positional = {pos: individual * rng.uniform(.96, 1.04) for pos in POSITIONS}
    weights = (positional, *(w * rng.uniform(.96, 1.04) for w in team))
    national = rng.uniform(0, .02) if rng.random() < .35 else 0
    domestic = rng.uniform(0, .01) if rng.random() < .35 else 0
    return weights, national, domestic


def final_impact(player):
    """Бонус только за личные действия в финалах, до 3% за ЧМ и до 2% за ЛЧ."""
    total = 0
    for match in player["award_evidence"]["matches"]:
        if match["stage"] != "F" or match["code"] not in ("WC", "UCL"):
            continue
        impact = .7 * match["goals"] + .5 * match["assists"]
        if match["minutes"] >= 60 and match["cs"]:
            impact += .75
        total += min(1, impact) * (.03 if match["code"] == "WC" else .02)
    return total


def _criteria(player):
    parts, evidence = player["parts"], player["award_evidence"]
    national = sum(r["vote_points"] for r in evidence["results"] if r["code"] in NAT_PTS)
    club = parts["titles"] + parts["progress"] - national
    national += parts.get("international", 0)
    # Рейтинг и бонус за комбинацию учитываются по одному разу при любой специализации.
    other = player["pts"] - parts["performance"] - parts["deciding"] - national - club
    quality = action_index(player["pos"], evidence, evidence.get("actions"))
    tactical = parts["performance"] * .25 * (quality - 1)
    return (parts["performance"], club, national, parts["deciding"], other,
            tactical, final_impact(player), player["nat"], player["country"], player["pos"])


def vote(nominees, jury, seed):
    """Каждый журналист ранжирует 30 игроков. Бюллетени хранят итоговые места (1..30)."""
    criteria = [_criteria(p) for p in nominees]
    ballots = {}
    for country, profile in jury.items():
        (wp, wc, wn, wd), home, league = journalist(seed, country, profile)
        scores = []
        for perf, club, nat, deciding, other, tactical, final, nation, host, pos in criteria:
            score = wp[pos] * perf + wc * club + wn * nat + wd * deciding + other
            if profile == "tactical":
                score += tactical
            scores.append(score * (1 + final + (home if country == nation else 0) + (league if country == host else 0)))
        ballots[country] = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:len(POINTS)]
    return tally_ballots(nominees, ballots)


def tally_ballots(nominees, ballots):
    """Перевести индексы кандидатов из бюллетеней в места итоговой таблицы."""
    counts = [[0] * len(POINTS) for _ in nominees]
    for choices in ballots.values():
        for place, index in enumerate(choices):
            counts[index][place] += 1
    totals = [sum(a * b for a, b in zip(row, POINTS)) for row in counts]
    # После всех десяти мест полное равенство разрешает порядок номинации.
    order = sorted(range(len(nominees)), key=lambda i: (totals[i], counts[i]), reverse=True)
    positions = {index: place for place, index in enumerate(order, 1)}
    ranked = [dict(nominees[i], votes=totals[i], places=counts[i]) for i in order]
    ballots = {country: [positions[i] for i in choices] for country, choices in ballots.items()}
    return ranked, ballots


def prepare_candidates(candidates, seed, year):
    for player in candidates:
        evidence = player["award_evidence"]
        if "actions" in evidence:
            yield player
        else:
            yield dict(player, award_evidence=dict(evidence, actions=season_actions(player, seed, year)))


def season_vote(career, res, stars, hero=None, coach_club=None):
    """Снимок жюри и его голосов остаётся в сезоне, даже если рейтинг ФИФА изменится."""
    seed, year = career.seed, res["year"]
    eligible = list(stars)
    eligible.extend(additional_candidates(career.stars, career.world, res, seed, coach_club))
    if hero is not None:
        eligible.append(hero)
    nominees = rank_ballon(list(prepare_candidates(eligible, seed, year)))[:30]
    countries = sorted(res["ranking"], key=lambda c: res["ranking"][c]["rank"])[:100]
    career.jury = select_jury(countries, career.jury, seed)
    ranked, ballots = vote(nominees, career.jury, seed)
    coach = coach_club is not None
    top = []
    for i, player in enumerate(ranked):
        row = {key: player[key] for key in ("name", "nat", "club", "pos", "goals", "assists", "pts", "votes", "places")}
        row["me"] = player["club"] == coach_club if coach else player.get("me", False)
        if i < 10 or row["me"]:
            row.update(parts=player["parts"], award_evidence=player["award_evidence"])
        top.append(row)
    result = {"year": year + 1, "rank": None, "top": top, "jury": career.jury.copy(), "ballots": ballots}
    if coach:
        result.update(coach=True, mine=[[i, {"name": x["name"]}] for i, x in enumerate(top, 1) if x["me"]])
    else:
        rank = next((i for i, player in enumerate(top, 1) if player["me"]), None)
        result.update(rank=rank, ahead=[{"name": p["name"]} for p in top[:rank-1]] if rank and rank <= 3 else [])
    return result
