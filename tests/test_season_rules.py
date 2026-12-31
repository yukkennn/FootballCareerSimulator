"""Regression checks for the season transition, UEFA draw and coaching checkpoints."""
import json
import math
import random
import sys
import unittest
from collections import Counter
from itertools import combinations
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from game.career import Career
from game.ballon import POINTS, PROFILES, select_jury, journalist, final_impact, vote, tally_ballots
from game.performance import season_actions, action_index
from game.season_view import attributes, badge_file, badges, national_brackets, national_rows, table_preview
from game.names import report_name
from game.paths import ROOT
from game.positions import POSITIONS
from game.data import GameData
from game.national import generation_boost, generation_chance, knockout_draw, update_ranking
from game.euro_draw import draw_league_phase
from game import ballon, coaches, i18n, squad, stars
from game.stats import (award_late_stage, award_match_rate, ballon_result_points, ballon_title_bonus,
                        club_award_results, competition_performance, national_award_result, national_finals_comp,
                        rank_ballon, world_cup_points)
from game.text import action_text, award_breakdown_lines, league_labels, qualification_text
from game.web.coach import best_coach_html
from game.web.report import ballon_html, league_table_html, season_html, season_winners_html
from game.world import World, UEFA_QUALIFYING


class SeasonRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData()

    def test_national_squad_replacement_and_call_up(self):
        star = dict(pos="ST", nat="KAZ", ovr=97, age=25)
        world = World(self.data, random.Random(14))
        world._prepare_nations(2026, [star], None)
        original = world.nat_ovr("KAZ")
        world._prepare_nations(2027, [dict(star, age=23)], None)
        self.assertEqual(world.nat_ovr("KAZ"), original)
        world._prepare_nations(2028, [], None)
        self.assertLess(world.nat_ovr("KAZ"), original)
        baseline = World(self.data, random.Random(14))
        self.assertFalse(baseline._prepare_nations(2026, [], dict(star, age=16)))
        self.assertEqual(baseline.nat_ovr("KAZ"), original)
        self.assertTrue(baseline._prepare_nations(2027, [], star))
        self.assertGreater(baseline.nat_ovr("KAZ"), original + 2)
        self.assertLessEqual(baseline.nat_ovr("KAZ"), original + 3.2)
        baseline._prepare_nations(2028, [], None)
        self.assertEqual(baseline.nat_ovr("KAZ"), original)

    def test_golden_generations_are_rare_and_temporary(self):
        self.assertEqual(generation_chance(30), 0)
        self.assertLess(generation_chance(45), 0.001)
        self.assertLess(generation_chance(55), generation_chance(80))
        gen = {"start": 2028, "years": 5, "peak": 8}
        self.assertEqual([generation_boost(gen, y) for y in range(2027, 2034)], [0, 4, 8, 8, 8, 4, 0])

    def test_fifa_changes_seeding_but_not_team_strength(self):
        world = World(self.data, random.Random(5))
        before = world.nat.copy()
        points = world.fifa
        original = points["KAZ"]
        update_ranking(points, "KAZ", "ESP", {"g": [1, 0]}, 5)
        friendly = points["KAZ"] - original
        self.assertGreater(friendly, 0)
        update_ranking(points, "KAZ", "ESP", {"g": [1, 0]}, 60)
        self.assertGreater(points["KAZ"] - original, 10 * friendly)
        self.assertLess(points["ESP"], 600 + 13 * before["ESP"])
        for _ in range(100):
            update_ranking(points, "KAZ", "ESP", {"g": [1, 0]}, 60)
        self.assertEqual(world._seed_groups(["KAZ", "ESP"], 1, 0)[0][0], "KAZ")
        self.assertEqual(world.nat, before)

    def test_every_third_place_draw_separates_group_rivals(self):
        for n, count in ((2, 0), (4, 0), (6, 4), (12, 8)):
            for selected in combinations(range(n), count):
                draw = knockout_draw(list(range(n)), list(range(n, 2*n)), {i: 2*n+i for i in selected})
                self.assertEqual(len(set(draw)), 2*n + count)
                half = len(draw) // 2
                for g in range(n):
                    self.assertNotEqual(draw.index(g) // half, draw.index(g+n) // half)
                quarter = half // 2
                for i in range(0, len(draw), quarter):
                    self.assertEqual(len({c % n for c in draw[i:i+quarter]}), quarter)

    def test_national_ranking_survives_save_and_legacy_load(self):
        world = World(self.data, random.Random(8))
        res = {"year": 2029, "nat": {}}
        world._national(res)
        self.assertEqual(len(res["nat"]["WC"]["bracket"]), 32)
        self.assertEqual(len(res["ranking"]), len(world.nat))
        saved = json.loads(json.dumps(world.to_dict()))
        clone = World(self.data, random.Random(1))
        clone.load_dict(saved)
        self.assertEqual(world.fifa, clone.fifa)
        self.assertEqual(world.generations, clone.generations)
        self.assertEqual(world.nat_reference, clone.nat_reference)
        for key in ("fifa", "generations", "nat_reference", "nat_form"):
            saved.pop(key)
        legacy = World(self.data, random.Random(3))
        legacy.load_dict(saved)
        legacy._national({"year": 2030, "nat": {}})
        self.assertEqual(set(legacy.fifa), set(world.nat))

    def test_ballon_compares_positions_and_shows_score_components(self):
        common = {"apps": 45, "ls": 100, "ovr": 88, "award_evidence": {"results": []}, "award_late": 0}
        keeper = dict(common, name="Keeper", pos="GK", award_rate=award_match_rate("GK", 45, 0, 0, 34))
        striker = dict(common, name="Striker", pos="ST", award_rate=award_match_rate("ST", 45, 19, 2, 0))
        ranked = rank_ballon([striker, keeper])
        self.assertEqual(ranked[0]["name"], "Striker")
        # An exceptional contribution in decisive games can still put the keeper first.
        ranked = rank_ballon([striker, dict(keeper, award_late=9)])
        self.assertEqual(ranked[0]["name"], "Keeper")
        self.assertEqual(ranked[0]["pts"], round(sum(ranked[0]["parts"].values()), 1))
        self.assertEqual(award_breakdown_lines([{"name": "Old save"}]), [])

    def test_ballon_position_only_scales_individual_performance(self):
        common = {"apps": 42, "ls": 100, "ovr": 90, "award_rate": 1, "award_late": 3,
                  "award_evidence": {"results": [{"stage": "W", "points": 20},
                                                 {"stage": "F", "points": 8}]}}
        groups = [("ST", "CF", "LW", "RW"), ("CAM", "LM", "RM"), ("CM",),
                  ("LB", "RB", "CDM"), ("CB",), ("GK",)]
        candidates = [dict(common, pos=pos) for group in groups for pos in group]
        ranked = rank_ballon(candidates)
        performance = {row["pos"]: row["parts"]["performance"] for row in ranked}
        for group, expected in zip(groups, (26.3, 25.0, 21.1, 18.4, 17.1, 15.8)):
            for pos in group:
                self.assertEqual(performance[pos], expected)
        for row in ranked:
            parts = row["parts"]
            self.assertEqual((parts["titles"], parts["progress"], parts["deciding"], parts["ovr"]),
                             (15, 6, 4.7, 1.5))

    def test_position_stats_for_all_roles(self):
        for pos in POSITIONS:
            evidence = dict(games=42, goals=0 if pos == "GK" else 8, assists=5, cs=12, results=[], matches=[])
            p = dict(pos=pos, id="test", ovr=86, opponent=78, conceded=1.1, rating=7.1,
                     award_evidence=evidence, apps=42, ls=90, award_rate=1, award_late=0)
            stats = season_actions(p, 123, 2030)
            self.assertEqual(stats, season_actions(p, 123, 2030))
            self.assertLessEqual(stats["completed"], stats["passes"])
            self.assertTrue(action_text(pos, stats))
            if pos == "GK":
                self.assertLessEqual(stats["saves"], stats["faced"])
                weaker = dict(stats, saves=0)
            else:
                self.assertGreaterEqual(stats["on_target"], evidence["goals"])
                self.assertEqual(stats["chances"], stats["key_passes"] + evidence["assists"])
                weaker = dict(stats, tackles=0, interceptions=0, completed=0, key_passes=0,
                              chances=evidence["assists"], aerial=0, dribbles=0, retention=45)
            self.assertGreater(action_index(pos, evidence, stats), action_index(pos, evidence, weaker), pos)
            scores = [rank_ballon([dict(p, award_evidence=dict(evidence, actions=a))])[0]["pts"] for a in (stats, weaker)]
            self.assertGreater(scores[0], scores[1], pos)
            self.assertEqual(season_actions(dict(p, award_evidence={"games": 0}), 123, 2030), {})

    def test_jury_members_follow_ranking_and_keep_preferences(self):
        countries = list(self.data.countries)[:103]
        first = select_jury(countries[:100], {}, 83)
        second = select_jury(countries[3:], first, 83)
        self.assertEqual(Counter(second.values()), {k: v[0] for k, v in PROFILES.items()})
        self.assertEqual(set(second), set(countries[3:]))
        for code in first.keys() & second.keys():
            self.assertEqual(first[code], second[code])
            self.assertEqual(journalist(83, code, first[code]), journalist(83, code, second[code]))

    def test_ballon_does_not_require_star_status(self):
        palace, league = "eng-crystal-palace", self.data.top_league["ENG"]
        # Выбираем первый дубль до голосования. Жеребьёвка зависит от порядка множеств.
        for seed in range(20):
            c = Career(self.data, "Test Player", "ENG", "ST", seed=seed)
            w = c.world
            order = w.initial_qualification[league]
            order.remove(palace)
            order.insert(0, palace)
            res = w.simulate_season(c.year, boost={palace: 42}, players=stars.all_players(c.stars))
            if res["cont"]["UCL"]["winner"] == palace and res["tables"][league]["order"][0] == palace:
                break
        else:
            self.fail("Не удалось получить контрольный дубль Crystal Palace")
        elite = stars.simulate(c.stars, w, res, c.rng)
        self.assertFalse(any(p["club"] == palace for p in elite))
        state = c.rng.getstate()
        with patch.object(ballon, "rank_ballon", wraps=rank_ballon) as rank:
            result = ballon.season_vote(c, res, elite)
        candidates = rank.call_args.args[0]
        self.assertCountEqual([p["id"] for p in candidates], [p["id"] for p in stars.all_players(c.stars)])
        self.assertTrue(any(p["club"] == palace for p in result["top"][:10]))
        self.assertEqual(c.rng.getstate(), state)
        size = c.stars["next"]
        self.assertEqual(result, ballon.season_vote(c, res, elite))
        self.assertEqual(c.stars["next"], size)

    def test_finalist_coverage_respects_managed_squad(self):
        c = Career(self.data, "Test Player", "ENG", "ST", seed=12)
        w = c.world
        res = w.simulate_season(c.year)
        club = res["cont"]["UCL"]["winner"]
        pool = {"list": [], "others": [], "next": 1}
        stars.complete_finalists(pool, w, res, random.Random(1), coach_club=club)
        self.assertFalse(stars.players_at(pool, club))
        stars.complete_finalists(pool, w, res, random.Random(1))
        for cup in res["cont"].values():
            for cid, record in cup["res"].items():
                if record.get("stage") in ("W", "F"):
                    self.assertEqual({stars.GROUP[p["pos"]] for p in stars.players_at(pool, cid)},
                                     {"GK", "DEF", "MID", "ATT"})

    def test_journalists_count_each_ballot_and_keep_results_after_reload(self):
        career = Career(self.data, "Test Player", "GER", "CM", seed=65)
        career.player.age = 21
        career.club_id = "ger-bayern-munich"
        rec = career.play_season()
        b = rec["ballon"]
        self.assertEqual(len(b["top"]), 30)
        self.assertEqual(set(b["ballots"]), set(sorted(career.world.fifa, key=career.world.fifa.get, reverse=True)[:100]))
        self.assertEqual(sum(p["votes"] for p in b["top"]), 6700)
        counts = [[0]*10 for _ in b["top"]]
        for choices in b["ballots"].values():
            self.assertEqual(len(choices), 10)
            self.assertEqual(len(set(choices)), 10)
            for i, place in enumerate(choices):
                self.assertIn(place, range(1, 31))
                counts[place-1][i] += 1
        for row, tally in zip(b["top"], counts):
            self.assertNotIn("vote", row.get("parts", {}))
            self.assertEqual(tally, row["places"])
            self.assertEqual(row["votes"], sum(x*y for x,y in zip(POINTS,tally)))
        saved = json.loads(json.dumps(career.to_dict()))
        clone = Career.from_dict(saved, self.data)
        self.assertEqual(b, clone.seasons[-1]["ballon"])
        self.assertEqual(career.jury, clone.jury)
        legacy = dict(saved, seasons=[])
        legacy.pop("jury")
        self.assertEqual(Career.from_dict(legacy, self.data).jury, {})
        old = {"year": 2030, "top": [dict(b["top"][0], parts={"vote": .5})]}
        old["top"][0].pop("votes")
        html = ballon_html(old, self.data)
        self.assertIn(i18n.tr("vote.vote"), html)
        self.assertNotIn(i18n.tr("vote.results"), html)

    def test_jury_weights_can_change_the_winner_without_a_random_bonus(self):
        candidate = dict(pos="ST", nat="XXX", country="YYY", award_evidence={"results": [], "matches": []})
        striker = dict(candidate, name="Scorer", parts=dict(performance=42, titles=0, progress=0, deciding=0), pts=42)
        champ = dict(candidate, name="Champion", parts=dict(performance=22, titles=18, progress=0, deciding=0), pts=40,
                     award_evidence={"results": [{"code": "WC", "vote_points": 18}], "matches": []})
        ranked, ballots = vote([striker, champ], {"ENG": "individual", "BRA": "international", "ARG": "titles"}, 21)
        self.assertEqual(ranked[0]["name"], "Champion")
        self.assertEqual(ballots, {"ENG": [2, 1], "BRA": [1, 2], "ARG": [1, 2]})
        self.assertEqual(ranked[0]["votes"], 42)
        match = dict(code="WC", stage="F", goals=2, assists=0, minutes=90, cs=0)
        self.assertEqual(final_impact({"award_evidence": {"matches": [match, dict(match, code="UCL")]}}), .05)
        self.assertEqual(final_impact({"award_evidence": {"matches": [dict(match, stage="SF")]}}), 0)

    def test_ballot_ties_use_place_counts_then_nomination_order(self):
        nominees = [{"id": i} for i in range(10)]
        # 10 + 5 против 15 + 0. Сумма равна, второму отдали первое место.
        ranked, ballots = tally_ballots(nominees, {"A": [1, 2, 0], "B": [3, 4, 5, 6, 7, 0]})
        by_id = {p["id"]: i for i, p in enumerate(ranked)}
        self.assertEqual(ranked[by_id[0]]["votes"], ranked[by_id[1]]["votes"])
        self.assertLess(by_id[1], by_id[0])
        self.assertLess(by_id[1], by_id[3])
        self.assertEqual(ballots["A"][0], by_id[1] + 1)
        # 10 + 7 против 12 + 5. Первых мест нет, больше вторых у второго.
        ranked, _ = tally_ballots(nominees, {"A": [2, 1, 0], "B": [3, 4, 5, 6, 0, 1]})
        tied = [p["id"] for p in ranked if p["votes"] == 17]
        self.assertEqual(tied, [1, 0])

    def test_ballon_tournament_points_and_saved_breakdown(self):
        for code, stage, raw, points in (("UCL", "W", 25, 22), ("UCL", "F", 14, 6),
                                         ("UCL", "SF", 8, 3), ("UCL", "QF", 4, 2),
                                         ("WC", "W", 30, 25)):
            result = dict(code=code, stage=stage, points=raw, name_ru=code, name_en=code)
            evidence = dict(games=45, goals=30, assists=5, matches=[], results=[result])
            player = dict(name="Test", pos="ST", apps=45, ls=100, ovr=90,
                          award_rate=1, award_late=12, award_evidence=evidence)
            winner = rank_ballon([player])[0]
            parts = winner["parts"]
            self.assertEqual(parts["titles" if stage == "W" else "progress"], points)
            self.assertEqual(parts["deciding"], 14)
            self.assertIn(f"+{points:.1f}", award_breakdown_lines([winner])[0][1])
            self.assertNotIn("vote_points", result)
            self.assertIn(f"+{raw * 0.75:.1f}", award_breakdown_lines([dict(winner, award_evidence=evidence)])[0][1])

    def test_title_credit_is_tournament_specific_and_scales_double(self):
        comps = [dict(code=code, name_en=code, name_ru=code, team_games=12,
                      result={"rank": 1} if code == "league" else
                      {"stage": "W", "path": [{"stage": "F", "score": {"g": [2, 0]}}]})
                 for code in ("league", "UCL")]

        def score(games, goals, final, pos="ST", cs=0):
            results = club_award_results(comps, [dict(games=12, goals=20, assists=0, cs=10),
                                                  dict(games=games, goals=goals, assists=0, cs=cs)], 100, 1)
            matches = [dict(code="UCL", minutes=90, goals=1, assists=0, cs=1)] if final else []
            evidence = dict(games=45, goals=30, assists=5, matches=matches, results=results)
            player = dict(name="Test", pos=pos, apps=45, ls=100, ovr=90,
                          award_rate=1, award_late=0, award_evidence=evidence)
            return rank_ballon([player])[0]

        bench, starter, leader = score(3, 0, False), score(12, 0, False), score(12, 10, True)
        self.assertLess(bench["parts"]["titles"], starter["parts"]["titles"])
        self.assertLess(starter["parts"]["titles"], score(12, 10, False)["parts"]["titles"])
        self.assertLess(score(12, 10, False)["parts"]["titles"], leader["parts"]["titles"])
        self.assertLess(bench["parts"]["continental_double"], starter["parts"]["continental_double"])
        self.assertEqual(leader["parts"]["continental_double"], 3)
        self.assertEqual(leader["award_evidence"]["results"][1]["vote_points"], 22)
        self.assertIn("3/12", award_breakdown_lines([bench])[0][1])
        self.assertGreater(score(12, 0, False, "GK", 6)["parts"]["titles"],
                           score(12, 0, False, "GK", 0)["parts"]["titles"])

    def test_ballon_only_best_earned_combination_counts(self):
        def bonus(tier=1, **appearances):
            comps = [dict(code=code, name_en=code, name_ru=code, team_games=12,
                          result={"rank": 1} if code == "league" else {"stage": "W"})
                     for code in appearances]
            performances = [{"games": games} for games in appearances.values()]
            return ballon_title_bonus(club_award_results(comps, performances, 100, tier))

        self.assertEqual(bonus(league=12, cup=9), {"domestic_double": 1})
        self.assertEqual(bonus(league=12, UCL=9, cup=2), {"continental_double": 3})
        self.assertEqual(bonus(league=12, UCL=9, cup=9), {"treble": 5})
        for extra in ("USC", "supercup", "league_cup"):
            self.assertEqual(bonus(league=12, UCL=9, cup=9, **{extra: 9}), {"treble_plus": 6})
        self.assertEqual(bonus(league=12, UCL=9, cup=9, USC=3), {"treble": 5})
        self.assertEqual(bonus(league=6, UCL=9, cup=9, USC=9), {"treble_plus": 4})
        self.assertEqual(bonus(league=2, UCL=12, cup=12), {})
        self.assertEqual(bonus(league=12, cup=12, tier=2), {})

    def test_ballon_international_combinations_do_not_stack(self):
        def bonus(code, clubs, minutes=720, stage="W"):
            wins = [dict(code=k, stage="W", share=1, tier=1) for k in clubs]
            return ballon_title_bonus(wins + [dict(code=code, stage=stage, share=minutes / 720)])

        treble = ["league", "cup", "UCL"]
        for code, name, pair, triple in (("WC", "wc", 5, 10), ("EURO", "euro", 3, 6), ("CA", "copa", 2, 5)):
            self.assertEqual(bonus(code, ["UCL"]), {name + "_ucl": pair})
            self.assertEqual(bonus(code, treble), {name + "_treble": triple})
            self.assertEqual(bonus(code, ["UCL"], stage="F"), {})
            self.assertEqual(bonus(code, ["UCL"], minutes=179), {})
            self.assertEqual(bonus(code, ["league", "cup"]), {"domestic_double": 1})
        self.assertEqual(bonus("WC", ["league", "UCL"]), {"wc_league_ucl": 7})
        self.assertEqual(bonus("WC", treble + ["USC"], minutes=540), {"wc_treble": 10})
        self.assertEqual(bonus("WC", treble + ["USC"], minutes=180), {"treble_plus": 6})
        self.assertEqual(bonus("WC", ["UCL"], minutes=360), {"wc_ucl": 3.3})

    def test_finals_narrow_elite_gap_only(self):
        w = World(self.data, random.Random(1))
        w.nat.update(ESP=95, ARG=85, IRN=72)
        for opponent, gap in (("ARG", 4), ("IRN", 23)):
            home, away = w._nat_lam("ESP", opponent, finals=True)
            self.assertAlmostEqual(home, 1.25 * math.exp(.030 * gap))
            self.assertEqual((away, home), w._nat_lam(opponent, "ESP", finals=True))
        self.assertAlmostEqual(w._nat_lam("ESP", "ARG")[0], 1.25 * math.exp(.023 * 10))

    def test_wingers_share_reference_even_with_unequal_cohorts(self):
        common = dict(apps=42, ls=95, ovr=88, award_late=0,
                      award_evidence=dict(results=[], games=42, goals=20, assists=15))
        pool = [dict(common, pos=pos, award_rate=rate, id=pos+str(i))
                for pos, rates in (("LW", [2, 1, 1]), ("RW", [2, 3, 3]))
                for i, rate in enumerate(rates)]
        scores = {p["id"]: p["pts"] for p in rank_ballon(pool)}
        self.assertEqual(scores["LW0"], scores["RW0"])
        self.assertGreater(scores["LW0"], scores["LW1"])

    def test_world_cup_minutes_and_individual_performance(self):
        perf = dict(team_minutes=720, goals=0, assists=0, defensive_games=0, goals_against=0, shutouts=0)
        for minutes, time in ((0, 0), (71, 0), (72, 1), (180, 1), (288, 2), (432, 3), (540, 4), (648, 5)):
            parts = world_cup_points("ST", dict(perf, minutes=minutes), 8)
            self.assertEqual(parts["time"], time)
            self.assertEqual(parts["impact"], 0)
            self.assertEqual(parts["title"], round(min(8, minutes / 720 * 16), 1))
        full = dict(perf, minutes=720, defensive_games=8, shutouts=8)
        self.assertEqual(world_cup_points("ST", dict(full, goals=7), 8), {"title": 8, "time": 5, "impact": 19})
        self.assertEqual(world_cup_points("GK", full, 8)["impact"], 19)
        self.assertLess(world_cup_points("GK", dict(full, shutouts=2, goals_against=9), 8)["impact"], 8)
        self.assertGreater(world_cup_points("CM", dict(full, assists=3), 8)["impact"],
                           world_cup_points("CM", full, 8)["impact"])

    def test_national_squads_and_shared_scores(self):
        from collections import Counter
        from game.international import callups, play_finals
        from game.positions import GROUP
        c = Career(self.data, "Test Player", "IRN", "ST", seed=15)
        squads = callups(c)
        self.assertEqual(set(squads), set(c.world.nat))
        for nat, squad in squads.items():
            self.assertEqual(len({p["id"] for p in squad}), 26)
            self.assertEqual(Counter(GROUP[p["pos"]] for p in squad),
                             {"GK": 3, "DEF": 8, "MID": 8, "ATT": 7})
            self.assertTrue(all(p["club"] in c.world.club_league and p["nat"] == nat for p in squad))
        for nat, repeat in callups(c).items():
            self.assertCountEqual([p["id"] for p in squads[nat]], [p["id"] for p in repeat])
        seen = set()
        for year in range(2026, 2030):
            res = {"year": year, "nat": {}}
            c.world._national(res, stars.all_players(c.stars))
            play_finals(c, squads, res)
            for code, tournament in res["nat"].items():
                seen.add(code)
                awards = res["prizes"][code]
                self.assertEqual(sum(a[0] == "xi" for a in awards), 11)
                self.assertTrue({"keeper", "mvp"} <= {a[0] for a in awards})
                for nat in tournament["field"]:
                    event = next(e for e in res["nat_season"][nat]
                                 if e["code"] == code and e["kind"] in ("final", "unl"))
                    info = national_finals_comp(event)["result"]
                    games = info.get("group_matches", []) + info.get("path", [])
                    totals = [res["international"].get(p["id"], {}).get(code, {}) for p in squads[nat]]
                    goals = sum(m["score"]["g"][0] for m in games)
                    self.assertEqual(sum(s.get("goals", 0) for s in totals), goals)
                    self.assertLessEqual(sum(s.get("assists", 0) for s in totals), goals)
                    self.assertEqual(sum(s.get("minutes", 0) for s in totals),
                                     11 * sum(120 if m["score"].get("et") else 90 for m in games))
        self.assertEqual(seen, {"WC", "EURO", "CA", "GOLD", "AFCON", "ASIAN", "OFCNC", "UNL"})

    def test_international_prize_cap(self):
        evidence = dict(games=42, goals=20, assists=3, matches=[], results=[],
                        prizes=[["mvp", 6], ["scorer", 4], ["xi", 2]])
        player = dict(name="Test", pos="ST", apps=42, ls=90, ovr=82,
                      award_rate=1, award_late=0, award_evidence=evidence)
        winner = rank_ballon([player])[0]
        self.assertEqual(winner["parts"]["international"], 8)
        self.assertIn(i18n.tr("nat.mvp"), award_breakdown_lines([winner])[0][1])

    def test_world_cup_all_rounds_extra_time_and_breakdown(self):
        world = World(self.data, random.Random(22))
        res = {"year": 2029, "nat": {}}
        world._national(res)
        wc = res["nat"]["WC"]
        winner = wc["winner"]
        event = next(e for e in res["nat_season"][winner] if e["kind"] == "final" and e["code"] == "WC")
        comp = national_finals_comp(event)
        info = comp["result"]
        self.assertEqual(len(info["group_matches"]), 3)
        self.assertEqual(len(info["path"]), 5)
        info["path"][-1]["score"]["et"] = True
        minutes = 720 + 30 * sum(m["score"]["et"] for m in info["path"])
        perf = competition_performance(random.Random(3), "GK", 88, 85, comp, 1, world.nat_ovr)
        self.assertEqual((perf["minutes"], perf["team_minutes"]), (minutes, minutes))
        self.assertEqual(perf["games"], 8)
        self.assertEqual([m["stage"] for m in perf["matches"]], ["QF", "SF", "F"])
        result = national_award_result(comp, self.data.comps["WC"], perf, "GK")
        self.assertEqual(ballon_result_points(result), round(sum(result["wc_parts"].values()), 1))
        unused = dict(perf, games=0, minutes=0)
        self.assertIsNone(national_award_result(comp, self.data.comps["WC"], unused, "GK"))
        sub = dict(perf, games=1, minutes=10, defensive_games=0, shutouts=0, goals_against=0, goals=0, assists=0)
        self.assertLess(ballon_result_points(national_award_result(comp, self.data.comps["WC"], sub, "ST")), 1)
        evidence = dict(perf, results=[result])
        nominee = dict(name="Test", pos="GK", apps=40, ls=100, ovr=88, award_late=1, award_rate=1,
                       award_evidence=evidence)
        ranked = json.loads(json.dumps(rank_ballon([nominee])))
        self.assertEqual(ranked[0]["parts"]["titles"], ballon_result_points(result))
        previous = i18n.LANG
        try:
            for lang in ("ru", "en"):
                i18n.LANG = lang
                detail = award_breakdown_lines(ranked)[0][1]
                self.assertIn(i18n.tr("vote.wc_parts", **result["wc_parts"]), detail)
                self.assertIn(i18n.tr("vote.minutes", **result), detail)
        finally:
            i18n.LANG = previous

    def test_award_breakdown_limits_for_coaches_and_ballon(self):
        top = [{"name": f"Nominee {place}", "pts": 12 - place, "parts": {"club": 12 - place}}
               for place in range(1, 12)]
        expected = [f"{place}. Nominee {place} — {12 - place:.1f}" for place in range(1, 11)]
        self.assertEqual([label for label, _ in award_breakdown_lines(top)], expected[:5])
        self.assertEqual([label for label, _ in award_breakdown_lines(top, limit=10)], expected)

    def test_late_round_bonus_requires_playing_and_contributing(self):
        final = {"kind": "final", "code": "WC", "games": 1, "opp": 85,
                 "info": {"stage": "W", "path": [{"stage": "F", "vs": "FRA", "score": {"g": [1, 0]}}]}}
        comp = national_finals_comp(final)
        missed = competition_performance(random.Random(1), "GK", 90, 90, comp, 0, lambda _: 85)
        played = competition_performance(random.Random(1), "GK", 90, 90, comp, 1, lambda _: 85)
        self.assertEqual(missed["matches"], [])
        self.assertEqual(award_late_stage("GK", missed["matches"]), 0)
        self.assertEqual(played["games"], 1)
        self.assertGreater(award_late_stage("GK", played["matches"]), 0)
        self.assertEqual(played["cs"], sum(m["cs"] for m in played["matches"]))
        for seed in range(10):
            perf = competition_performance(random.Random(seed), "ST", 99, 95, comp, 1, lambda _: 70)
            self.assertLessEqual(perf["goals"] + perf["assists"], 1)

    def test_ballon_trophy_credit_requires_playing_in_that_tournament(self):
        league = {"code": "league", "team_games": 38, "result": {"rank": 1}, "name_en": "League", "name_ru": "Лига"}
        cup = {"code": "cup", "team_games": 6, "result": {"stage": "W"}, "name_en": "Cup", "name_ru": "Кубок"}
        comps = [league, cup]
        results = club_award_results(comps, [{"games": 38}, {"games": 0}], 100, 1)
        self.assertEqual([(r["code"], r["stage"], r["points"]) for r in results], [("league", "W", 14)])
        results = club_award_results(comps, [{"games": 38}, {"games": 2}], 100, 1)
        self.assertEqual([r["code"] for r in results], ["league", "cup"])

    def test_ballot_values_clean_sheets_relative_to_opposition(self):
        strong_team = award_match_rate("GK", 30, 0, 0, 15, expected_clean=18)
        underdog = award_match_rate("GK", 30, 0, 0, 15, expected_clean=6)
        self.assertGreater(underdog, strong_team)

    def test_club_and_national_champions_enter_coach_ballot(self):
        c = Career(self.data, "Coach test", "ENG", "ST", seed=50)
        res = c.world.simulate_season(c.year)
        champions = coaches.continental_champions(res)
        mine = next(cid for cid in c.world.club_league if cid not in champions)
        c.coach = {"club": mine, "rivals": []}
        res["nat"] = {"WC": {"winner": "ESP"}, "EURO": {"winner": "ESP"}}
        top, _ = coaches.season(c, res, dict.fromkeys(champions, 1), -99)
        self.assertEqual(set(champions), set(c.coach["other_club_coaches"]))
        self.assertEqual(top[0]["national_team"], "ESP")
        self.assertEqual({r["code"] for r in top[0]["results"]}, {"WC", "EURO"})
        html = best_coach_html({"best_coach": {"top": top}}, self.data)
        self.assertTrue(any(self.data.country_name("ESP", lang) in html for lang in ("en", "ru")))
        top_again, _ = coaches.season(c, res, dict.fromkeys(champions, 1), -99)
        self.assertEqual(top_again[0]["name"], top[0]["name"])

    def test_balanced_league_halves(self):
        world = World(self.data, random.Random(1))
        for lid, clubs in world.league_clubs.items():
            matches = world._league_start(lid)["matches"]
            pairs = Counter(frozenset((home, away)) for home, away, _ in matches)
            self.assertEqual(len(pairs), len(clubs) * (len(clubs) - 1) // 2)
            self.assertTrue(all(count == self.data.leagues[lid]["rounds"] for count in pairs.values()))
            for half in (1, 2):
                home = Counter(a for a, b, h in matches if h == half)
                away = Counter(b for a, b, h in matches if h == half)
                for club in clubs:
                    self.assertLessEqual(abs(home[club] - away[club]), 1, (lid, club, half))

    def test_previous_results_drive_next_season(self):
        world = World(self.data, random.Random(2))
        first = world.simulate_season(world.year)
        self.assertNotIn("USC", first["cont"])
        english = first["tables"][self.data.top_league["ENG"]]["order"]
        first["cups"]["ENG", "cup"]["winner"] = english[0]
        first["next_entries"] = world._continental_entries(first)
        world.advance(first)
        second = world.simulate_season(world.year)
        self.assertEqual(second["supercups"]["ENG"]["field"], english[:2])
        self.assertEqual(len(second["supercups"]["ESP"]["field"]), 4)
        self.assertEqual(len(second["supercups"]["ITA"]["field"]), 4)
        self.assertEqual(len(second["supercups"]["TUR"]["field"]), 4)
        self.assertNotIn("SCO", second["supercups"])
        self.assertEqual({c["games"] for c in second["supercups"]["COL"]["res"].values()}, {2})
        self.assertEqual(second["cont"]["USC"]["field"], [first["cont"][k]["winner"] for k in ("UCL", "UEL")])
        bonus = [club for club, entry in first["next_entries"].items() if entry["basis"] == "eps"]
        self.assertEqual(len(bonus), 2)
        self.assertTrue(set(bonus) <= set(second["cont"]["UCL"]["field"]))
        for club, entry in first["next_entries"].items():
            if entry["code"] in ("UCL", "UEL", "UECL"):
                actual = second["cont"][entry["code"]]["res"][club]
                qualifying = [m["stage"] for m in actual.get("path", []) if m["stage"] in UEFA_QUALIFYING]
                self.assertEqual(entry.get("stage"), qualifying[0] if qualifying else None, (club, entry))

    def test_league_entries_follow_country_rank_and_performance_spots(self):
        world = World(self.data, random.Random(63))
        res = world.begin_season(world.year)
        lid = self.data.top_league["SWE"]
        order = res["half"][lid]["order"]
        state = world.rng.getstate()
        winter = world.league_destinations(res, lid, provisional=True)
        self.assertEqual(state, world.rng.getstate())
        self.assertIn(winter[order[0]]["entry"]["stage"], UEFA_QUALIFYING)
        self.assertFalse(any(row["move"] for row in winter.values()))
        world.uefa_association_history = [{"SWE": 35}] * 5
        projected = world.league_destinations(res, lid, provisional=True)
        self.assertEqual(sum(x["entry"]["code"] == "UCL" for x in projected.values()), 4)
        self.assertTrue(all(projected[c]["entry"]["route"] == "direct" for c in order[:4]))
        res.update(tables=res["half"], division_places={}, uefa_access=world._next_uefa_access({"SWE": 22, "ENG": 21}))
        res["cups"]["SWE", "cup"] = {"winner": order[-1]}
        res["next_entries"] = world._continental_entries(res)
        final = world.league_destinations(res, lid)
        self.assertEqual(final[order[4]]["entry"]["basis"], "eps")
        self.assertEqual(final[order[4]]["entry"]["code"], "UCL")
        self.assertEqual(final[order[-1]]["entry"]["basis"], "cup")
        self.assertEqual(final[order[-1]]["entry"]["code"], "UEL")
        self.assertNotIn(order[-1], projected)

    def test_relegation_playoffs_and_actual_division_changes(self):
        for defender_wins in (True, False):
            world = World(self.data, random.Random(34))
            original = dict(world.club_league)
            sizes = {lid: len(ids) for lid, ids in world.league_clubs.items()}
            res = world.simulate_season(world.year)
            def tie(a, b):
                return (a if defender_wins else b), {}
            with patch.object(world, "_ko2", side_effect=tie):
                res["division_places"], res["moves"] = world._division_places(res["tables"], play=True)
            for country, i in (("GER", 0), ("GER", 1), ("FRA", 0)):
                upper, lower = self.data.pyramids[country][i:i+2]
                mid = world.league_destinations(res, upper, provisional=True)
                self.assertEqual(mid[res["half"][upper]["order"][-3]]["move"], "relegation_playoff")
                final = world.league_destinations(res, upper)
                order = res["tables"][upper]["order"]
                self.assertEqual(final[order[-3]]["move"], "survived" if defender_wins else "relegated_playoff")
                self.assertTrue(all(final[c]["move"] == "relegated" for c in order[-2:]))
                self.assertEqual(sum(dest == lower for c, dest in res["moves"].items() if original[c] == upper),
                                 2 if defender_wins else 3)
            changed = world.advance(res)
            self.assertEqual(sizes, {lid: len(ids) for lid, ids in world.league_clubs.items()})
            for cid, move in res["division_places"].items():
                if move.startswith(("relegated", "promoted")):
                    self.assertEqual(changed[cid], move.split("_")[0])
                    self.assertEqual(world.club_league[cid], res["moves"][cid])
                else:
                    self.assertEqual(world.club_league[cid], original[cid])

    def test_league_shows_cup_and_relegation_together_and_skips_reserves(self):
        world = World(self.data, random.Random(33))
        res = world.simulate_season(world.year)
        upper, lower = self.data.pyramids["ENG"][:2]
        club = res["tables"][upper]["order"][-1]
        res["cups"]["ENG", "cup"]["winner"] = club
        res["cont"] = {}
        res["next_entries"] = world._continental_entries(res)
        comp = world.club_comps(res, club)[0]
        self.assertNotIn("league routes", league_table_html(comp, self.data, club))
        comp["destinations"] = world.league_destinations(res, upper)
        labels = league_labels(comp["destinations"][club])
        self.assertEqual([code for code, label in labels], ["UEL", "relegated"])
        html = league_table_html(comp, self.data, club)
        for code, label in labels:
            self.assertIn(label, html)
        mid = world.league_destinations(res, lower, provisional=True)
        self.assertEqual(sum(x["move"] == "promotion_playoff" for x in mid.values()), 6)
        third = self.data.pyramids["GER"][2]
        order = res["tables"][third]["order"]
        with patch.dict(self.data.clubs[order[0]], reserve=True):
            places, _ = world._division_places(res["tables"])
            self.assertNotIn(order[0], places)
            self.assertEqual(places[next(c for c in order if not self.data.clubs[c]["reserve"])], "promoted")

    def test_league_report_keeps_destinations_after_save(self):
        career = Career(self.data, "Test Player", "ENG", "CM", seed=47)
        career.player.age = 20
        career.club_id = "eng-arsenal-fc"
        record = career.play_season()
        saved = json.loads(json.dumps(record))
        table = saved["comps"][0]
        self.assertEqual(record["comps"][0]["destinations"], table["destinations"])
        club = saved["club"]
        self.assertEqual(saved["next_entry"], table["destinations"][club]["entry"])
        text = qualification_text(saved, self.data)
        self.assertTrue(text)
        html = season_html(career, self.data, saved)
        self.assertEqual(html.count(text), 1)
        self.assertLess(html.index(text), html.index(i18n.tr("report.nat_title", c=self.data.country_name("ENG", i18n.LANG))))
        self.assertNotIn(text, season_winners_html(saved, self.data))

    def test_report_skills_survive_save_and_next_season(self):
        career = Career(self.data, "Максим Волков", "ENG", "GK", seed=15)
        career.player.age = 21
        career.club_id = "eng-hull-city"
        before = career.player.attrs()
        season = career.play_season()
        after = career.player.attrs()
        self.assertEqual(season["attrs_start"], before)
        self.assertEqual(season["attrs_end"], after)
        career.play_season()
        saved = Career.from_dict(json.loads(json.dumps(career.to_dict())), self.data)
        snapshot = saved.seasons[0]
        self.assertEqual(snapshot["attrs_end"], after)
        self.assertEqual(saved.name, "Максим Волков")
        self.assertEqual(report_name(saved.name), "Maksim Volkov")
        self.assertEqual(report_name("Vinícius Júnior"), "Vinícius Júnior")
        self.assertEqual([row[0] for row in attributes("GK", snapshot)], ["DIV", "HAN", "KIC", "REF", "SPD", "POS"])
        html = season_html(saved, self.data, snapshot)
        self.assertIn("Maksim Volkov", html)
        self.assertEqual(html.count('<div class="skill">'), 6)
        del snapshot["attrs_start"], snapshot["attrs_end"]
        old = season_html(saved, self.data, snapshot)
        self.assertIn(i18n.tr("season.missing"), old)
        self.assertNotIn('<div class="skill">', old)

    def test_badge_assets_cover_leagues_and_cups(self):
        self.assertFalse(set(self.data.leagues) - set(badges()))
        for file in badges().values():
            self.assertTrue((ROOT / "assets" / "competitions" / file).is_file(), file)
        self.assertEqual(badge_file("league", {"league": "eng-premier-league"}), "eng-premier-league.png")
        self.assertEqual(badge_file("cup", {"league_country": "ESP"}), "ESP-cup.png")
        self.assertEqual(badge_file("UCL", {}), "UCL.png")
        self.assertIsNone(badge_file("friendly", {}))
        for code, year in (("WC", 2026), ("EURO", 2028), ("CWC", 2025)):
            self.assertEqual(badge_file(code, {"year": year - 1}), code + ".png")
            icon = badge_file(code, {"year": year + 3})
            self.assertEqual(icon, code + "-cup.svg")
            self.assertTrue((ROOT / "assets" / "competitions" / icon).is_file())

    def test_national_brackets_follow_actual_matches(self):
        world = World(self.data, random.Random(8))
        seen = set()
        pens = False
        self.assertFalse(list(national_brackets({"winners": {}}, self.data)))
        for year in range(2026, 2030):
            res = dict(year=year, nat={}, tables={}, cups={}, supercups={}, cont={})
            world._national(res)
            saved = json.loads(json.dumps(world.season_winners(res, self.data.top_league["ENG"])))
            for code, _, champion, rounds in national_brackets(dict(year=year, winners=saved), self.data):
                seen.add(code)
                tournament = res["nat"][code]
                expected = tournament.get("bracket", tournament["field"])
                for _, games in rounds:
                    self.assertEqual([t for a, b, *_ in games for t in (a, b)], expected)
                    expected = []
                    for a, b, goals, winner, note in games:
                        event = next(e for e in res["nat_season"][a] if e["code"] == code and e["kind"] in ("unl", "final"))
                        path = event["info"]["final_path" if code == "UNL" else "path"]
                        game = next(m for m in path if m["vs"] == b)
                        self.assertEqual(winner, a if game["won"] else b)
                        self.assertEqual(goals, game["score"]["g"])
                        if game["score"]["et"]:
                            self.assertIn(i18n.tr("score.et"), note)
                        if "p" in game["score"]:
                            pens = True
                            x, y = game["score"]["p"]
                            self.assertIn(i18n.tr("score.pens", a=x, b=y), note)
                        expected.append(winner)
                self.assertEqual(expected, [champion])
        self.assertTrue(pens)
        self.assertEqual(seen, {"WC", "EURO", "CA", "GOLD", "AFCON", "ASIAN", "OFCNC", "UNL"})

    def test_group_tables_match_actual_qualification(self):
        world = World(self.data, random.Random(8))
        routes = set()
        for year in (2027, 2028, 2029, 2031):
            res = {"year": year, "nat": {}}
            world._national(res)
            for team, events in res["nat_season"].items():
                for event in events:
                    kind, info = event["kind"], event["info"]
                    if kind not in ("qual", "final", "unl"):
                        continue
                    rows = info["standings"]
                    rank = info.get("pos", info.get("gpos"))
                    code, w, d, l, gf, ga, points, route = rows[rank - 1]
                    self.assertEqual(team, code)
                    self.assertEqual(w + d + l, (len(rows) - 1) * (1 if kind == "final" else 2))
                    self.assertEqual(points, 3 * w + d)
                    self.assertEqual(points, info.get("pts", info.get("gpts")))
                    self.assertEqual(sum(r[4] - r[5] for r in rows), 0)
                    routes.add(route)
                    if kind == "unl":
                        self.assertEqual(route == "finals", "finals" in info)
                        if not info.get("finals"):
                            self.assertEqual(route, info.get("move", {}).get("dir", ""))
                        continue
                    tournament = res["nat"][event["code"]]
                    if kind == "final":
                        self.assertEqual(route == "knockout", team in tournament["bracket"])
                    else:
                        self.assertEqual([r[0] for r in rows], info["table"])
                        self.assertEqual(route in ("po", "po_ic"), "po" in info)
                        self.assertEqual(route in ("ic", "po_ic"), "ic" in info)
                        self.assertEqual(route == "direct", team in tournament["field"] and not (info.get("po") or info.get("ic")))
        self.assertTrue({"direct", "po", "ic", "up", "down", "finals", "knockout", ""} <= routes)

    def test_national_appearances_and_coach_preview(self):
        game = dict(kind="friendly", games=2, team_games=4, info={})
        season = dict(intl={"called": True}, nat_comps=[game])
        self.assertEqual(list(national_rows(season, self.data, str))[0][1], "2 / 4")
        game["games"] = 0
        self.assertEqual(list(national_rows(season, self.data, str))[0][1], "0 / 4")
        season["intl"]["called"] = False
        self.assertFalse(list(national_rows(season, self.data, str)))
        rows = [[str(i)] for i in range(1, 21)]
        self.assertEqual(table_preview(rows, "20"), rows[:5] + [rows[-1]])
        self.assertEqual(table_preview(rows, "1"), rows[:6])

    def test_country_coefficients_use_points_per_distinct_club(self):
        world = World(self.data, random.Random(7))
        qualifiers = [{"stage": "Q1", "score": {"g": [2, 0], "legs": [[2, 0], [0, 0]]}}]
        result = {"cont": {
            "UCL": {"res": {"eng-arsenal-fc": {"path": qualifiers, "lp_rank": 1, "lp_coefficient": 4},
                            "eng-tottenham-hotspur": {"path": qualifiers}}},
            "UEL": {"res": {"eng-tottenham-hotspur": {"lp_rank": 25, "lp_coefficient": 1},
                            "esp-real-madrid": {"lp_rank": 1, "lp_coefficient": 4}}},
        }}
        points = world._uefa_association_points(result)
        self.assertEqual(points, {"ENG": 10.0, "ESP": 10.0})
        initial = world._next_uefa_access({"KAZ": 45.0, "FRO": 30.0, "ENG": 10.0})
        self.assertEqual(initial["eps"], ["KAZ", "FRO"])
        self.assertEqual(initial["rank"], self.data.uefa_rank)
        world.uefa_association_history = [{"KAZ": 40.0, "ENG": 5.0}] * 5
        self.assertEqual(world._next_uefa_access({})["rank"]["KAZ"], 1)
        cloned = World(self.data, random.Random(8))
        cloned.load_dict(json.loads(json.dumps(world.to_dict())))
        self.assertEqual(cloned._next_uefa_access(points), world._next_uefa_access(points))

    def test_eps_adds_one_domestic_entry_without_displacing_cup_winner(self):
        world = World(self.data, random.Random(9))
        lid = self.data.top_league["ENG"]
        order = world.league_clubs[lid]
        result = {"tables": {lid: {"order": order}}, "cups": {("ENG", "cup"): {"winner": order[-1]}}}
        baseline = world._uefa_tickets(result)
        result["uefa_access"] = {"eps": ["ENG"]}
        bonus = world._uefa_tickets(result)
        self.assertEqual([cid for _, cid in bonus["UCL", "direct"]], order[:5])
        self.assertEqual(sum(map(len, bonus.values())), sum(map(len, baseline.values())) + 1)
        self.assertIn(order[-1], [cid for _, cid in bonus["UEL", "direct"]])
        holder = {"UEL": order[4]}
        held = world._uefa_tickets(result, holder)
        self.assertEqual(held["UCL", "direct"][-1][1], order[5])

    def test_preliminary_round_keeps_league_phase_at_capacity(self):
        world = World(self.data, random.Random(10))
        entrants = [(i, club) for i, club in enumerate(list(world.club_league)[:42])]
        paths = {}
        qualified, _ = world._qual_rounds(entrants, 2, ["Q1", "Q2", "Q3", "QPO"], paths, preview=True)
        self.assertEqual(len(qualified), 2)
        self.assertIn("QPRE", {record["entry_stage"] for record in paths.values()})

    def test_uefa_draw_constraints(self):
        teams = list(range(36))
        associations = {team: team % 12 for team in teams}
        for conference in (False, True):
            fixtures = draw_league_phase(random.Random(3), teams, associations, conference)
            self.assertEqual(len({frozenset(pair) for pair in fixtures}), len(fixtures))
            for club in teams:
                home = [opponent for local, opponent in fixtures if local == club]
                away = [opponent for opponent, visitor in fixtures if visitor == club]
                self.assertEqual(len(home), 3 if conference else 4)
                self.assertEqual(len(home), len(away))
                assoc_counts = Counter(associations[c] for c in home + away)
                self.assertNotIn(associations[club], assoc_counts)
                self.assertLessEqual(max(assoc_counts.values()), 2)
                if conference:
                    self.assertEqual(sorted(c // 6 for c in home + away), list(range(6)))
                    self.assertEqual(sorted(c // 12 for c in home), [0, 1, 2])
                    self.assertEqual(sorted(c // 12 for c in away), [0, 1, 2])
                else:
                    self.assertEqual(sorted(c // 9 for c in home), [0, 1, 2, 3])
                    self.assertEqual(sorted(c // 9 for c in away), [0, 1, 2, 3])

    def test_legacy_supercup_report(self):
        club = self.data.clubs_of_country("SCO")[0]
        season = {"league_country": "SCO", "winners": {"cups": {"supercup": club["id"]}}}
        self.assertIn("winner-rows", season_winners_html(season, self.data))

    def test_academy_loan_has_parent_contract(self):
        career = Career(self.data, "Test", "ENG", "ST", seed=1)
        career.choose_academy(career.academy_ids[0])
        career.player.age = 18
        career.player.core = 64
        career.last_share = 0.1
        career.contract_left = 0
        career._begin_offers("academy_end")
        i = next(i for i, o in enumerate(career.offers) if o["kind"] == "loan")
        parent = career.club_id
        self.assertEqual(career.offers[i]["parent_years"], 3)
        career.accept(i)
        self.assertEqual(career.parent_id, parent)
        self.assertEqual(career.contract_left, 3)
        career.play_period()
        self.assertEqual(career.club_id, parent)
        self.assertEqual(career.contract_left, 2)

    def test_winter_checkpoint_and_loan_expiry(self):
        career = Career.new_coach(self.data, "Test", "ENG", 35, seed=0)
        coach = career.coaching()
        club = "eng-arsenal-fc"
        coach.s["offers"] = [coach._offer(club)]
        coach.accept(0)
        window = coach.window()
        window.open("summer")
        player = next(p for p in squad.squad(career) if window.loan_out(p["id"]))
        coach.begin_season()
        coach.window().open("winter")
        saved = json.loads(json.dumps(career.to_dict()))
        reloaded = Career.from_dict(saved, self.data)
        expected = coach.finish_season("balanced")
        actual = reloaded.coaching().finish_season("balanced")
        self.assertEqual(json.loads(json.dumps(expected)), json.loads(json.dumps(actual)))
        self.assertEqual(player["club"], club)
        self.assertNotIn("loan_until", player)
        self.assertTrue(coach.s["expired_loans"][club][0])


if __name__ == "__main__":
    unittest.main()
