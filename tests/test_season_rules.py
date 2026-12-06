"""Regression checks for the season transition, UEFA draw and coaching checkpoints."""
import json
import random
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from game.career import Career
from game.data import GameData
from game.euro_draw import draw_league_phase
from game import squad
from game.stats import award_late_stage, award_match_rate, rank_ballon
from game.text import award_breakdown_lines
from game.web.report import season_winners_html
from game.world import World, UEFA_QUALIFYING


class SeasonRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData()

    def test_ballon_compares_positions_and_shows_score_components(self):
        class NoNoise:
            @staticmethod
            def gauss(mean, deviation):
                return mean

        common = {"apps": 45, "ls": 100, "ovr": 88, "award_club": 0, "award_national": 0, "award_late": 0}
        keeper = dict(common, name="Keeper", pos="GK", award_rate=award_match_rate("GK", 45, 0, 0, 34))
        striker = dict(common, name="Striker", pos="ST", award_rate=award_match_rate("ST", 45, 19, 2, 0))
        ranked = rank_ballon([striker, keeper], NoNoise())
        self.assertEqual(ranked[0]["name"], "Keeper")
        self.assertEqual(ranked[0]["pts"], round(sum(ranked[0]["parts"].values()), 1))
        self.assertEqual(len(award_breakdown_lines(ranked)), 2)
        self.assertEqual(award_breakdown_lines([{"name": "Old save"}]), [])

    def test_award_breakdown_displays_the_first_five_places(self):
        top = [{"name": f"Nominee {place}", "pts": 10 - place, "parts": {"club": 10 - place}}
               for place in range(1, 7)]
        labels = [label for label, _ in award_breakdown_lines(top)]
        self.assertEqual(labels, [f"{place}. Nominee {place} — {10 - place:.1f}" for place in range(1, 6)])

    def test_late_round_bonus_requires_playing_and_contributing(self):
        final = {"code": "UCL", "team_games": 13, "result": {"path": [{"stage": "F", "score": {"g": [1, 0]}}]}}
        self.assertGreater(award_late_stage("ST", final, 10, 7, 1, 0), 0)
        self.assertEqual(award_late_stage("ST", final, 0, 0, 0, 0), 0)
        self.assertEqual(award_late_stage("ST", final, 10, 0, 0, 0), 0)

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
