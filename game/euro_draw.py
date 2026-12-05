"""Жеребьёвка общего этапа УЕФА по корзинам."""
from collections import Counter, defaultdict
from itertools import combinations


def _matching(rng, left, right, allowed, priority):
    """Один случайный полный набор пар, с перестановкой уже занятых соперников."""
    choices = {a: [b for b in right if allowed(a, b)] for a in left}
    for a, candidates in choices.items():
        rng.shuffle(candidates)
        candidates.sort(key=lambda b: priority(a, b))
    assigned = {}

    def place(a, seen):
        for b in choices[a]:
            if b in seen:
                continue
            seen.add(b)
            if b not in assigned or place(assigned[b], seen):
                assigned[b] = a
                return True
        return False

    if all(place(a, set()) for a in sorted(left, key=lambda a: len(choices[a]))):
        pairs = [(a, b) for b, a in assigned.items()]
        if all((b, a) not in pairs for a, b in pairs):
            return pairs
    return None


def _within_pot(rng, teams, allowed, priority):
    if not teams:
        return []
    first, *rest = teams
    rng.shuffle(rest)
    rest.sort(key=lambda other: priority(first, other))
    for other in rest:
        if allowed(first, other):
            pairs = _within_pot(rng, [t for t in rest if t != other], allowed, priority)
            if pairs is not None:
                return [(first, other), *pairs]
    return None


def _orient_conference(edges, pot_of):
    """Замкнутые цепочки обеспечивают один домашний матч на каждую пару корзин."""
    graph = defaultdict(list)
    for a, b in edges:
        x, y = (a, pot_of[b] // 2), (b, pot_of[a] // 2)
        graph[x].append(y)
        graph[y].append(x)
    fixtures = []
    for start in graph:
        x = start
        while graph[x]:
            y = graph[x].pop()
            graph[y].remove(x)
            fixtures.append((x[0], y[0]))
            x = y
    return fixtures


def _repair_association_limit(rng, fixtures, pot_of, association, counts, used):
    """Переставить пары в одной корзине, сохраняя роли хозяев и число матчей."""
    sections = defaultdict(list)
    for index, (a, b) in enumerate(fixtures):
        sections[(pot_of[a], pot_of[b])].append(index)
    for _ in range(140):
        excess = {(c, a) for c, counter in counts.items() for a, n in counter.items() if n > 2}
        if not excess:
            return True
        candidates = []
        for i, (a, b) in enumerate(fixtures):
            if (a, association[b]) not in excess and (b, association[a]) not in excess:
                continue
            for j in sections[(pot_of[a], pot_of[b])]:
                c, d = fixtures[j]
                if len({a, b, c, d}) != 4 or (a, d) in used or (c, b) in used:
                    continue
                if association[a] == association[d] or association[c] == association[b]:
                    continue
                moves = [(x, association[before], association[after]) for x, before, after in
                         ((a, b, d), (b, a, c), (c, d, b), (d, c, a)) if association[before] != association[after]]
                delta = sum(int(counts[x][after] >= 2) - int(counts[x][before] > 2)
                            for x, before, after in moves)
                if delta <= 0 and moves:
                    candidates.append((delta, i, j, moves))
        if not candidates:
            break
        best = min(move[0] for move in candidates)
        _, i, j, moves = rng.choice([move for move in candidates if move[0] == best])
        a, b = fixtures[i]
        c, d = fixtures[j]
        used.difference_update(((a, b), (b, a), (c, d), (d, c)))
        used.update(((a, d), (d, a), (c, b), (b, c)))
        fixtures[i], fixtures[j] = (a, d), (c, b)
        for x, before, after in moves:
            counts[x][before] -= 1
            counts[x][after] += 1
    return not any(n > 2 for counter in counts.values() for n in counter.values())


def draw_league_phase(rng, ranked, association, conference=False):
    """36 команд: 4 корзины по 9 либо 6 по 6; список пар (дома, в гостях)."""
    if len(ranked) != 36 or len(set(ranked)) != 36:
        raise ValueError("The UEFA league phase needs 36 distinct clubs")
    size = 6 if conference else 9
    pots = [ranked[i:i + size] for i in range(0, len(ranked), size)]
    pot_of = {team: index for index, pot in enumerate(pots) for team in pot}
    sections = [(i, i) for i in range(len(pots))] + list(combinations(range(len(pots)), 2))
    if not conference:
        sections += [(j, i) for i, j in combinations(range(len(pots)), 2)]

    # Регламент допускает ослабление ограничений ассоциаций для тупиковых составов.
    relaxed = None
    for limit, same_country, attempts in ((2, False, 144), (8, False, 96), (8, True, 72)):
        for attempt in range(attempts):
            pairs, used = [], set()
            counts = defaultdict(Counter)
            rng.shuffle(sections)
            if attempt % 2:
                sections.sort(key=lambda section: section[0] != section[1])

            def allowed(a, b):
                ca, cb = association[a], association[b]
                return (a != b and (same_country or ca != cb) and (a, b) not in used
                        and counts[a][cb] < limit and counts[b][ca] < limit)

            def priority(a, b):
                return counts[a][association[b]] + counts[b][association[a]] if attempt % 3 else 0

            for i, j in sections:
                if conference and i == j:
                    batch = _within_pot(rng, pots[i], allowed, priority)
                else:
                    batch = _matching(rng, pots[i], pots[j], allowed, priority)
                if batch is None:
                    break
                for a, b in batch:
                    used.update(((a, b), (b, a)))
                    counts[a][association[b]] += 1
                    counts[b][association[a]] += 1
                pairs.extend(batch)
            else:
                if limit == 2 or same_country or _repair_association_limit(rng, pairs, pot_of, association, counts, used):
                    return _orient_conference(pairs, pot_of) if conference else pairs
                excess = sum(max(0, n - 2) for counter in counts.values() for n in counter.values())
                if relaxed is None or excess < relaxed[0]:
                    relaxed = (excess, pairs)
        if relaxed is not None:
            return _orient_conference(relaxed[1], pot_of) if conference else relaxed[1]
    raise ValueError("Could not draw the UEFA league phase")
