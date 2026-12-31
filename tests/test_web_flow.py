"""Прогон веб-интерфейса без браузера: все экраны режима игрока, сохранения, экспорт и импорт.
Запуск: python tests/test_web_flow.py (домашняя папка подменяется на временную, настоящие сохранения не трогаются)."""
import json, os, sys, tempfile
from html import escape
from pathlib import Path

home = tempfile.mkdtemp()
os.environ["HOME"] = os.environ["USERPROFILE"] = home
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from game.web.app import WebApp
from game.web.report import ballon_html, details_html, podium, season_winners_html
from game.i18n import tr
from game.text import lang_name, league_labels, qualification_text
from game.career import Career
from game.data import GameData
from game.positions import POSITIONS, SHIRT_NUMBERS

def check_relegated_club_matches():
    career = Career(GameData(), "Test Player", "ENG", "CM", seed=0)
    career.player.age = 18
    career.club_id = "eng-hull-city"
    season = career.play_season()
    assert season["league"] == "eng-premier-league"
    assert career.world.club_league[career.club_id] == "eng-championship"
    assert len(season["matches"]) == 38

def act(app, name, arg="", form=None):
    out = json.loads(app.act(name, arg, json.dumps(form or {})))
    assert "Error" not in (out.get("toast") or ""), out.get("toast")
    return out

def check_winners(app, season, html):
    assert "report-brand" not in html
    tables = details_html(app.d, season)
    assert tables in html and 'data-tournament-panel="0">' in tables
    panel_count = tables.count('data-tournament-panel=')
    if panel_count > 1:
        assert tables.count('data-tournament=') == panel_count
        assert tables.count('aria-pressed="true"') == 1
        assert all(f'data-tournament-panel="{i}" hidden' in tables for i in range(1, panel_count))
    if b := season.get("ballon"):
        if not b.get("coach"):
            overview = podium(b, app.d)
            assert overview in html and overview.count('class="podium-row ') == 5
        awards = ballon_html(b, app.d)
        table = awards.split("<tbody>", 1)[1].split("</tbody>", 1)[0]
        assert awards in html and table.count("<tr ") == 10 + sum(bool(p.get("me")) for p in b["top"][10:])
        assert len(b["top"]) == 30 and len(b["ballots"]) == len(b["jury"]) == 100
        assert sum(p["votes"] for p in b["top"]) == 6700
        assert tr("vote.results") in html and tr("vote.countries") in html
        assert tr("vote.vote") not in html
        assert all(len(set(ballot)) == len(ballot) == 10 for ballot in b["ballots"].values())
        assert tr("vote.explain") in html
        if season.get("actions"):
            assert tr("actions.title") in html
    winners = season["winners"]
    brackets = winners["brackets"]
    assert winners["prizes"].keys() == brackets.keys()
    assert brackets.keys() == winners["national"].keys()
    current = html.split(f'data-season="{season["year"]}"', 1)[1].split('data-season="', 1)[0]
    assert current.count('class="nat-prizes"') == len(brackets)
    assert current.count('class="ko-slot"') == sum(len(games) for rounds in brackets.values() for games in rounds)
    headline = tr("report.winners")
    block = season_winners_html(season, app.d)
    assert headline in block and block in html
    entry = qualification_text(season, app.d)
    if entry:
        assert escape(entry) not in block and escape(entry) in html.split(block)[0]
    league = season["comps"][0]
    if season.get("youth"):
        assert "destinations" not in league
    else:
        places = league["destinations"]
        assert places.get(season["club"], {}).get("entry") == season.get("next_entry")
        for dest in places.values():
            for _, label in league_labels(dest):
                assert label in html, label
    ranking = winners["ranking"]
    assert app.career.nat in ranking and len(ranking) in (10, 11)
    assert tr("report.fifa") in block and f'{ranking[app.career.nat]["points"]:.1f}' in block
    preview, full = block.split('<details class="sub">', 1)
    assert tr("report.all_winners") in full
    assert 'data-season-tab="home" aria-pressed="true"' in html
    assert 'data-season-panel="world" hidden' in html
    assert 'data-season-panel="tables" hidden' in html
    iso = app.d.countries[season["league_country"]]["iso2"].lower()
    assert f'assets/flags/{iso}.svg' in preview
    assert f'assets/competitions/{season["league"]}.png' in preview
    assert {"UCL", "UEL", "UECL"} <= winners["club"].keys()
    for code in ("UCL", "UEL", "UECL"):
        assert f'assets/competitions/{code}.png' in preview
        assert f'</span>{lang_name(app.d.comps[code])}</span>' in preview
    assert season["league"] in winners["leagues"]
    for code, expected_year in (("WC", 2030), ("EURO", 2028)):
        if season["year"] + 1 == expected_year:
            assert winners["national"][code] in app.d.countries
            badge = "EURO.png" if code == "EURO" else "WC-cup.svg"
            assert f'assets/competitions/{badge}' in preview
            assert f'</span>{lang_name(app.d.comps[code])}</span>' in preview
        elif season["year"] + 1 < expected_year:
            assert code not in winners["national"]
    assert season_winners_html({}, app.d) == ""

def run(lang):
    app = WebApp()
    act(app, "lang", lang)
    assert app.view == "menu" and app.render().count('data-act="mode"') == 2
    act(app, "mode", "player")
    assert "natlist" in app.render()
    assert app.render().count('name="pos"') == 13
    assert 'data-picker="pos"' in app.render()
    assert set(SHIRT_NUMBERS) == set(POSITIONS)
    for pos, number in (("GK", "1"), ("LW", "7"), ("RW", "10"), ("ST", "10")):
        preview = json.loads(app.partial("phys", json.dumps({"pos": pos})))["html"]
        assert preview["[data-shirt]"] == number and pos in preview[".start-origin"]
        assert f'<strong data-shirt>{number}</strong>' in app.render()
    app.partial("phys", json.dumps({"pos": "", "height": "180"}))
    act(app, "show_load")
    act(app, "load_back")
    assert app.view == "start"
    assert 'aria-invalid="true"' not in app.render()
    for mode in ("coach", "player"):
        act(app, "home")
        assert app.view == "menu"
        act(app, "mode", mode)
        html = app.render()
        assert app.view == "start" and 'data-act="mode"' not in html
        assert 'data-act="home"' in html and tr("start.mode_" + mode) in html
        assert ('data-picker="pos"' in html) == (mode == "player")
        assert ('name="age"' in html) == (mode == "coach")
        fields = {"pos": "LW"} if mode == "player" else {"age": "40"}
        for first, last, focus, count in ((" ", "", "first", 2), ("", "Li", "first", 1), ("Ana", " ", "last", 1),
                                          ("A" * 33, "Li", "first", 1), ("Ana", "L1", "last", 1),
                                          ("A--B", "Li⚽", "first", 2)):
            out = act(app, "start", form={"first": first, "last": last, "nat": "BRA", **fields})
            assert app.view == "start" and app.career is None
            assert out["focus"] == focus and out["html"].count('aria-invalid="true"') == count
    out = act(app, "start", form={"first": "Ana", "last": "Li", "nat": ""})
    assert out["toast"] == tr("web.pick_country")
    for first, last in (("Jean-Luc", "O’Neill"), ("María", "de la Cruz"), ("李", "А" * 32)):
        out = act(app, "start", form={"first": first, "last": last, "nat": ""})
        assert out["toast"] == tr("web.pick_country")
    form = {"first": "Иван", "last": "Тестов", "nat": "BRA", "pos": "LW", "foot": "R", "height": "180"}
    app._take_form(json.dumps(form))
    p = json.loads(app.partial("phys", json.dumps(form)))
    assert p["set"].get("height"), p
    json.loads(app.partial("random_name", json.dumps(form)))
    act(app, "start", "", form)
    assert app.view == "summary"
    assert '<strong data-shirt>7</strong>' in app.render() and app.render().count('class="attr"') == 6
    act(app, "home")
    assert app.view == "menu" and 'data-act="open_save"' in app.render()
    assert '<strong data-shirt>7</strong>' in app.render()
    act(app, "mode", "player")
    assert "Ivan Testov" in app.render()
    act(app, "start", "", form)
    act(app, "reroll"); act(app, "to_academy")
    assert app.render().count('data-act="academy"') == len(app.career.academy_ids)
    act(app, "academy", app.career.academy_ids[0])
    assert "season-history" not in app.render()
    n = 0
    while app.career.status != "retired" and n < 40:
        if app.career.seasons:
            html = app.render()
            latest = len(app.career.seasons) - 1
            assert html.index(f'data-arg="{latest}|career"') < html.index('<details class="season-history">')
        out = act(app, "play")
        assert app.view == "report"
        assert '<b>Testov</b><strong>7</strong>' in out["html"]
        check_winners(app, app.career.seasons[-1], out["html"])
        if app.career.seasons[-1].get("ballon"):
            assert tr("vote.breakdown") in out["html"]
        if n == 6:
            assert out.get("auto"), "после сезона нет очереди автодневника"
            job = json.loads(app.auto_next()); assert job["key"].startswith("p:")
            app.store_story(json.dumps({"key": job["key"], "text": "Авто.\nMEMORY:\n- x", "provider": "Gemini", "model": "t"}))
            _, _, srec = __import__("game.story", fromlist=["record"]).record(app.career, job["key"])
            assert srec["story"]["text"] == "Авто."
            app.auto_next_clear()
        act(app, "after_report")
        if app.view == "offers":
            act(app, "accept", "0" if app.career.offers else "stay")
        n += 1
        if n == 3:
            act(app, "season", "0|career"); assert app.view == "season"; act(app, "back", "career")
        if n == 4:                                   # дневник сезона: задание для нейросети, сохранение ответа, экран
            idx = len(app.career.seasons) - 1
            prev = app.view
            key = f"p:{idx}"
            act(app, "story", key); assert app.view == "story"
            out = act(app, "story_gen")
            job = out["llm"]; assert job["key"] == key and len(job["user"]) > 500 and job["system"]
            assert app.career.seasons[idx].get("matches"), "матчи сезона не сохранились"
            ans = "**1 августа**\nПервая запись.\n\nВторая запись.\n\n" + ("ПАМЯТЬ:" if lang == "ru" else "MEMORY:") + "\n- Подруга Лейла"
            act(app, "story_save", json.dumps({"key": key, "text": ans, "provider": "Gemini", "model": "test"}))
            st = app.career.seasons[idx]["story"]
            assert st["memory"].endswith("Лейла") and "ПАМЯТЬ" not in st["text"] and "MEMORY" not in st["text"]
            assert "<b>1 августа</b>" in app.render()
            act(app, "story_fail", json.dumps({"key": key, "error": "boom"})); assert "boom" in app.render()
            act(app, "story_back"); assert app.view == prev, app.view
            act(app, "settings"); assert "ai-settings" in app.render(); act(app, "settings_back"); assert app.view == prev
    if app.career.status != "retired":
        act(app, "retire"); act(app, "retire_yes")
    elif app.modal:                                   # 40 лет: окно «завершить / стать тренером»
        assert "retire_coach" in app.render()
        act(app, "retire_yes")
    assert app.view == "end", app.view
    for tab in ("summary", "seasons", "comps", "transfers", "honours", "chronicle"):
        act(app, "tab", tab)
    sid = app.career.id
    html = app.render()
    assert f'data-act="export_save" data-arg="{sid}"' in html and 'data-act="export_text"' in html
    summary_save = act(app, "export_save", sid)["download"]
    assert summary_save["name"].endswith(".json") and json.loads(summary_save["text"])["id"] == sid
    exp = act(app, "export_text")["download"]["text"]
    assert ("ДНЕВНИК" in exp or "DIARY" in exp), "дневники не попали в экспорт"
    act(app, "show_load")
    winners = app.career.seasons[-1]["winners"]
    exp = act(app, "export_save", sid)["download"]["text"]
    assert exp == summary_save["text"]
    act(app, "ask_delete", sid); act(app, "delete_save", sid)
    out = act(app, "import_save", exp); assert sid in out["html"], "импорт не появился в списке"
    act(app, "open_save", sid); assert app.view == "end"
    assert app.career.seasons[-1]["winners"] == winners
    bad = json.loads(app.act("import_save", "{не json", "{}")); assert bad["toast"]
    print(lang, "ok:", len(app.career.seasons), "сезонов,", n, "периодов")

def run_coach(lang, seasons=6):
    """Тренерская карьера: досрочное завершение -> тренер, все вкладки, сделки в окнах, середина сезона, итоги, загрузка."""
    app = WebApp()
    act(app, "lang", lang)
    act(app, "mode", "player")
    form = {"first": "Ana", "last": "Ruiz", "nat": "ESP", "pos": "CM", "foot": "B", "height": "178"}
    app._take_form(json.dumps(form)); act(app, "start", "", form)
    act(app, "to_academy"); act(app, "academy", app.career.academy_ids[0])
    for _ in range(4):
        act(app, "play"); act(app, "after_report")
        act(app, "accept", "stay" if app.career.can_stay else "0")
    act(app, "retire"); assert "retire_coach" in app.render()
    act(app, "retire_coach"); assert app.view == "coach_offers", app.view
    act(app, "coach_accept", "0"); assert app.view == "coach"
    for tab in ("squad", "lineup", "seasons"):
        act(app, "ctab", tab)
        if tab == "lineup":
            import re
            labels = re.findall(r'<select aria-label="([^"]+)" data-onchange="lineup_set"', app.render())
            assert len(labels) == len(set(labels)) == 11
        if tab == "squad":
            assert 'class="blk m-only staff-line"' in app.render()
    act(app, "c_formation", "4-4-2"); act(app, "c_rotation", "some")
    act(app, "lineup_auto", "0")
    pid = app.career.coach["lineup"]["4-4-2"][1]
    act(app, "lineup_set", f"0|{pid}")
    act(app, "lineup_auto", "1")
    json.loads(app.partial("tactic", json.dumps({"tactic": "press"})))
    for k in range(seasons):
        if app.view == "coach_offers":
            act(app, "coach_accept", "stay" if app.career.coach.get("can_stay") else "0")
        assert app.view == "coach", app.view
        act(app, "coach_play", "", {"tactic": "attack"})
        assert app.view == "transfer", app.view
        win = app.career.coach["window"]
        for tab in ("market", "squad", "lineup", "loans", "scouts"):
            act(app, "tw_tab", tab)
        act(app, "tw_tab", "market")
        for ln in ("DEF", ""):
            act(app, "tw_filter", ln)
        for key in ("ovr", "pot", "effect", "price", "age", ""):
            act(app, "tw_sort", key)
        cheap = [i for i, cd in enumerate(win["cands"]) if not cd["done"] and not cd.get("refuse") and cd["price"] <= app.career.coach["budget"]]
        if cheap and k % 2 == 0:
            act(app, "tw_buy", str(cheap[0]))
        if k == 1:
            from game import squad as squad_mod
            weakest = min(squad_mod.squad(app.career), key=lambda p: p["ovr"])
            act(app, "tw_sell", weakest["id"])
        if win.get("scout_market") and not (app.career.coach.get("scouts")):
            act(app, "tw_hire", "0")
        act(app, "tw_formation", "4-3-3")
        if k == 0:
            sid = app.career.id
            budget, scouts = app.career.coach["budget"], app.career.coach.get("scouts", [])
            act(app, "open_save", sid)
            assert app.view == "transfer" and app.career.coach["window"]["kind"] == "summer"
            assert app.career.coach["budget"] == budget and app.career.coach.get("scouts", []) == scouts
        act(app, "tw_done")
        assert app.view == "mid", app.view
        if not app.ctx["mid"]["fired"]:
            act(app, "m_formation", "4-2-3-1"); act(app, "m_rotation", "none")
            act(app, "mid_winter", "", {"tactic": "defense"}); assert app.view == "transfer"
            if k == 0:
                mid = json.loads(json.dumps(app.career._coach_pending["mid"]))
                act(app, "open_save", sid)
                assert app.view == "transfer" and app.career.coach["window"]["kind"] == "winter"
                assert app.career._coach_pending["mid"] == mid
            act(app, "tw_done"); assert app.view == "mid"
        if k == 0:
            act(app, "open_save", sid)
            assert app.view == "mid" and app.career.coach.get("window") is None
        if app.career._coach_pending["mid"]["destinations"]:
            assert tr("tbl.provisional") in app.render()
        out = act(app, "mid_done", "", {"tactic": "balanced"})
        assert app.view == "creport", app.view
        check_winners(app, app.career.coach["seasons"][-1], out["html"])
        assert out["html"].count(tr("vote.breakdown")) == 2
        ck = f"c:{len(app.career.coach['seasons']) - 1}"
        assert out.get("auto") and f'data-arg="{ck}"' in app.render(), "нет дневника тренерского сезона"
        if k == 0:
            act(app, "story", ck); job = act(app, "story_gen")["llm"]
            assert job["key"] == ck and ("тренер" in job["system"] or "coach" in job["system"])
            act(app, "story_save", json.dumps({"key": ck, "text": "Тренер.\nПАМЯТЬ:\n- штаб", "provider": "Gemini", "model": "t"}))
            act(app, "story_back"); assert app.view == "creport"
        app.auto_next_clear()
        act(app, "creport_done")
        if app.view == "end":
            break
    sid = app.career.id
    if app.view != "end":
        act(app, "show_load"); act(app, "open_save", sid); assert app.view in ("coach", "coach_offers"), app.view
        act(app, "coach_retire"); act(app, "coach_retire_yes")
    assert app.view == "end"
    for tab in ("coach", "coach_seasons", "summary"):
        act(app, "tab", tab)
    assert tr_has(act(app, "export_text")["download"]["text"])
    print(lang, "coach ok:", len(app.career.coach["seasons"]), "сезонов тренером")

def tr_has(text):
    return bool(text) and ("Тренер" in text or "Coach" in text or "coach" in text)

check_relegated_club_matches()
for lang in ("ru", "en"):
    run(lang)
    run_coach(lang)
