"""Данные главного меню для браузера и настольной версии."""
from . import saves
from .career import season_label
from .i18n import tr
from .names import report_name
from .player import Player
from .positions import TYPICAL_HEIGHT, LEFT_SIDE, RIGHT_SIDE

PITCH = (("LW", "ST", "RW"), ("CF",), ("LM", "CAM", "RM"), ("CM",), ("CDM",), ("LB", "CB", "RB"), ("GK",))


def physique(pos, foot, height):
    if pos not in TYPICAL_HEIGHT:
        return tr("start.phys_pick_pos"), ""
    typ = TYPICAL_HEIGHT[pos]
    dh = height - typ
    notes = [tr("phys.tall" if dh >= 4 else "phys.short" if dh <= -4 else "phys.avg")]
    if dh >= 4 and pos in ("ST", "CF", "CB", "CDM"):
        notes.append(tr("phys.headers"))
    if pos == "GK" and abs(dh) >= 4:
        notes[-1] = tr("phys.gk_tall" if dh > 0 else "phys.gk_short")
    if pos in LEFT_SIDE + RIGHT_SIDE:
        natural = (pos in LEFT_SIDE) == (foot == "L")
        notes.append(tr("phys.both_wing" if foot == "B" else "phys.natural" if natural else "phys.inverted"))
    elif foot == "B":
        notes.append(tr("phys.both_center"))
    return " ".join(notes), tr("start.height_typ", h=typ)


def latest_card(data):
    # Повреждённый файл не должен блокировать вход в главное меню.
    for item, raw in saves.records():
        try:
            if raw.get("nat") in data.countries:
                return _card(data, item, raw)
        except (KeyError, ValueError, TypeError, AttributeError, IndexError):
            continue
    return None


def _card(data, item, raw):
    coach = item["status"].startswith("coach")
    club = data.clubs.get(item["club"])
    seasons = (raw.get("coach") or {}).get("seasons") if coach else raw.get("seasons")
    last = seasons[-1] if seasons else {}
    pos = "" if coach else raw.get("pos", "")
    # Не подписываем статистику предыдущего клуба названием нового после трансфера.
    stats = []
    if last and last.get("club") == item["club"]:
        if coach:
            stats = [("season.rank", last.get("rank")), ("menu.wins", last.get("w")),
                     ("season.points", last["w"] * 3 + last["d"] if "w" in last and "d" in last else None)]
        else:
            stats = [("season.games", last.get("games"))]
            if pos == "GK":
                stats.append(("season.cs", last.get("cs")))
            else:
                stats.extend([("season.goals", last.get("goals")), ("season.assists", last.get("assists"))])
    rating = None
    if not coach:
        try:
            rating = Player.from_dict(raw["player"]).ovr()
        except (KeyError, ValueError, TypeError, IndexError):
            rating = last.get("ovr_end")
    season = last.get("season") if stats else None
    if not season and raw.get("year"):
        season = season_label(raw["year"])
    return dict(item, name=report_name(item["name"]), coach=coach, team=club, nat=raw["nat"],
                pos=pos, rating=rating, season=season,
                stats=[(tr(key), value) for key, value in stats if value is not None],
                action=tr("menu.results" if item["status"] in ("retired", "coach_retired") else "menu.resume"))
