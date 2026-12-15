"""Составы сборных, посев и сетки международных турниров."""
from collections import defaultdict
from .positions import GROUP

# Для не представленных в базе игроков используем обычный уровень сборной.
XI = {"GK": 1, "DEF": 4, "MID": 3, "ATT": 3}


def squad_quality(base, players):
    """Прибавка к OVR от лучших действующих игроков каждой линии."""
    lines = defaultdict(list)
    for p in players:
        if p["age"] < 17 or p["nat"] not in base:
            continue
        # Возрастной спад уже заложен в OVR. Молодым не хватает опыта.
        value = p["ovr"] - max(0, 20 - p["age"]) * 0.6
        lines[p["nat"], GROUP[p["pos"]]].append(value)
    quality = defaultdict(float)
    for (country, line), values in lines.items():
        replacement = 48 + base[country] / 2.5 - 2
        starters = sorted(values, reverse=True)[:XI[line]]
        quality[country] += sum(max(0, v - replacement) for v in starters) / 11
    return quality


def generation_chance(strength):
    if strength < 35:
        return 0.0
    if strength < 50:
        return 0.0005
    if strength < 65:
        return 0.004
    return 0.015


def generation_boost(generation, year):
    if not generation:
        return 0
    elapsed = year - generation["start"]
    return generation["peak"] * max(0, min(1, (elapsed + 1) / 2, (generation["years"] - elapsed) / 2))


def update_ranking(points, a, b, score, importance):
    """Игровой аналог рейтинга FIFA. Результат по пенальти весит меньше."""
    x, y = score["g"]
    if "p" in score:
        actual = 0.75 if score["p"][0] > score["p"][1] else 0.25
    else:
        actual = 1 if x > y else 0 if x < y else 0.5
    expected = 1 / (1 + 10 ** ((points[b] - points[a]) / 600))
    delta = importance * (actual - expected)
    points[a] += delta
    points[b] -= delta


def knockout_draw(firsts, seconds, thirds):
    """Победитель и вторая команда группы могут встретиться только в финале."""
    n = len(firsts)
    if n in (2, 4):
        return [team for i in range(n) for team in (firsts[i], seconds[(i + n // 2) % n])]

    # 6 или 12 групп. Каждая половина содержит победителей групп одной
    # чётности и вторые места другой. В каждом блоке два места для третьих.
    draw = []
    for parity in (0, 1):
        for i in range(0, n, 6):
            a, b, c = firsts[i + parity:i + 6:2]
            # На ЧМ меняем блок вторых мест в нижней половине, чтобы
            # любая восьмёрка третьих мест помещалась в свободные слоты.
            j = (i + 6 * parity) % n
            x, y, z = seconds[j + 1 - parity:j + 6:2]
            draw.extend([a, None, b, x, c, None, y, z])

    # Подбираем слот для каждой третьей команды вне четвертей её соперников.
    group = {team: i for i, pair in enumerate(zip(firsts, seconds)) for team in pair}
    quarter = len(draw) // 4
    slots = {i: {group[t] for t in draw[i // quarter * quarter:(i // quarter + 1) * quarter] if t}
             for i, team in enumerate(draw) if team is None}
    assigned = {}

    def place(g, visited):
        for slot, excluded in slots.items():
            if slot in visited or g in excluded:
                continue
            visited.add(slot)
            if slot not in assigned or place(assigned[slot], visited):
                assigned[slot] = g
                return True
        return False

    for g in sorted(thirds):
        if not place(g, set()):
            raise ValueError("No valid knockout slot")
    for slot, g in assigned.items():
        draw[slot] = thirds[g]
    return draw
