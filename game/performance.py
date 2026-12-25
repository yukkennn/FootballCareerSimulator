"""Сезонные показатели по амплуа для оценки игры на позиции в ЗМ."""
import math
import random

from .player import clamp
from .positions import ASSIST_RATE, GOAL_RATE, PROFILE


# Нормы симулятора за выход на поле. Правый и левый фланги симметричны.
# Пасы, точность %, созданные моменты, обводки, отборы, перехваты, верховые дуэли, удары в створ.
RATES = {
    "ST":  (20, 76, 0.9, 0.8, 0.5, 0.2, 2.0, 1.35),
    "CF":  (30, 80, 1.5, 1.4, 0.7, 0.3, 1.1, 1.15),
    "LW":  (32, 81, 1.7, 2.1, 0.9, 0.4, 0.5, 1.00),
    "CAM": (46, 83, 2.2, 1.5, 1.1, 0.6, 0.6, 0.85),
    "LM":  (41, 82, 1.6, 1.6, 1.5, 0.9, 0.8, 0.70),
    "CM":  (59, 86, 1.3, 0.9, 1.8, 1.1, 1.0, 0.45),
    "CDM": (56, 87, 0.7, 0.6, 2.5, 1.6, 1.5, 0.27),
    "LB":  (46, 82, 1.1, 0.9, 2.1, 1.3, 1.2, 0.21),
    "CB":  (53, 88, 0.3, 0.2, 1.4, 1.6, 2.6, 0.23),
    "GK":  (28, 74, 0.1, 0.0, 0.0, 0.0, 0.0, 0.00),
}
SIDE = {"RW": "LW", "RM": "LM", "RB": "LB"}

# Доля прежней оценки голов, передач и сухих матчей. Остальное — профильные действия.
# Порядок весов: завершение, созидание, пас, контроль, обводки, отборы, перехваты,
# верховые дуэли, сейвы, средняя оценка за сезон.
WEIGHTS = {
    "ST":  (.80, (45, 10,  0,  5,  5,  0,  0, 10,  0, 25)),
    "CF":  (.73, (25, 20, 10, 10, 15,  0,  0,  0,  0, 20)),
    "LW":  (.72, (15, 25,  5, 10, 30,  0,  0,  0,  0, 15)),
    "CAM": (.60, ( 5, 35, 20, 10, 15,  0,  0,  0,  0, 15)),
    "LM":  (.54, ( 0, 25, 15, 10, 20, 10,  5,  0,  0, 15)),
    "CM":  (.32, ( 0, 20, 25, 15,  5, 10, 10,  0,  0, 15)),
    "CDM": (.20, ( 0,  5, 15, 10,  0, 25, 25,  5,  0, 15)),
    "LB":  (.35, ( 0, 20, 10,  5, 10, 20, 15,  5,  0, 15)),
    "CB":  (.25, ( 0,  0, 10,  5,  0, 15, 25, 30,  0, 15)),
    "GK":  (.25, ( 0,  0, 10,  0,  0,  0,  0,  0, 75, 15)),
}


def season_actions(player, seed, year):
    """Оценки за весь зачётный период, не журнал событий отдельных матчей.

    Отдельный поток случайных чисел исключает влияние на результаты матчей и трансферы.
    """
    evidence = player["award_evidence"]
    n = evidence["games"]
    if not n:
        return {}
    pos = player["pos"]
    role = SIDE.get(pos, pos)
    passes, accuracy, chances, dribbles, tackles, interceptions, aerial, shots = RATES[role]
    rng = random.Random(f"actions/{seed}/{year}/{player['id']}")
    ovr = player["ovr"]
    # Сравниваем профиль героя с обычным для позиции. Для ИИ с известным только
    # OVR моделируем индивидуальные сильные стороны, стабильные от сезона к сезону.
    if player.get("attrs"):
        skills = [clamp((a - ovr - p) / 16, -1, 1) for a, p in zip(player["attrs"], PROFILE[pos])]
    else:
        profile = random.Random(f"skills/{seed}/{player['id']}")
        skills = [profile.uniform(-.65, .65) for _ in range(6)]
    pace, shooting, passing, control, defence, power = skills
    strength = clamp((ovr - player["opponent"]) / 18, -1, 1)
    form = clamp(rng.gauss(0, .55) + .45 * strength, -1.6, 1.8)

    def count(rate, skill):
        mean = n * rate * clamp(1 + .19 * form + .22 * skill, .35, 1.8)
        return max(0, round(rng.gauss(mean, math.sqrt(mean))))

    def percent(base, skill):
        return clamp(round(base + 3.2 * form + 4 * skill + rng.gauss(0, 1.6), 1), 45, 98)

    attempts = max(1, count(passes, passing * .35))
    accurate = round(attempts * percent(accuracy, passing) / 100)
    stats = {"passes": attempts, "completed": accurate, "rating": player.get("rating"), "games": n}
    if pos == "GK":
        # Пропущенные оцениваем по играм без сухого матча и результатам клуба.
        # Число ударов согласуем с качеством сейвов, а не наоборот: сильная
        # оборона сама по себе не должна давать вратарю высокий процент сейвов.
        conceded = max(n - evidence["cs"], round(n * player["conceded"]))
        if n == evidence["cs"]:
            conceded = 0
        save_rate = min(.92, percent(71, (pace + control) / 2) / 100)  # DIV, REF
        saves = min(6 * n, round(conceded * save_rate / (1 - save_rate))) if conceded else 2 * n
        stats.update(saves=saves, faced=saves + conceded)
    else:
        stats.update(key_passes=count(chances - ASSIST_RATE[pos], passing),
                     retention=percent(85, control), dribbles=count(dribbles, (control + pace) / 2),
                     tackles=count(tackles, defence), interceptions=count(interceptions, defence),
                     aerial=count(aerial, power), on_target=evidence["goals"] + count(shots - GOAL_RATE[pos], shooting))
        stats["chances"] = stats["key_passes"] + evidence["assists"]
    return stats


def action_index(pos, evidence, stats):
    """1 — обычная игра на позиции. На коротких отрезках сглаживаем отклонения."""
    if not stats:
        return 1.0
    role = SIDE.get(pos, pos)
    n = evidence["games"]
    passes, accuracy, chances, dribbles, tackles, interceptions, aerial, shots = RATES[role]
    def volume(key, rate):
        return stats.get(key, 0) / max(1, n * rate)

    passing = .35 * volume("passes", passes) + .65 * (1 + (100 * stats["completed"] / stats["passes"] - accuracy) / 12)
    keeping = 1 + (stats.get("retention", 85) - 85) / 12
    creation = (stats.get("key_passes", 0) + evidence["assists"]) / max(1, n * chances)
    finishing = .5 * volume("on_target", shots) + .5 * (evidence["goals"] + 2) / (.32 * stats.get("on_target", 0) + 2)
    stopping = 1 + ((stats.get("saves", 0) + 7.1) / (stats.get("faced", 0) + 10) - .71) / .12
    grade = 1 + ((stats.get("rating") or 6.9) - 6.9) / 1.2
    values = (finishing, creation, passing, keeping, volume("dribbles", dribbles),
              volume("tackles", tackles), volume("interceptions", interceptions),
              volume("aerial", aerial), stopping, grade)
    score = sum(w * clamp(v, 0, 2.5) for w, v in zip(WEIGHTS[role][1], values)) / 100
    # Суммарный индекс менее изменчив, чем голы. Сохраняем различия между
    # обычным и выдающимся сезоном, ограничивая крайние значения.
    return clamp(1 + 2 * (score - 1) * min(1, n / 20), .2, 2.6)
