import unittest

from search import SearchRequest, search_spaces as app_search
from space_search import interpret_query, search_spaces


class QueryIntentTests(unittest.TestCase):
    def test_words_order_and_sentence_filler_dont_change_requirements(self):
        phrases = [
            "study room in Foster with outlets and a whiteboard",
            "I need a study room with outlets and a whiteboard in Foster",
            "Can you find me a study room in Foster with outlets and a whiteboard?",
            "study room outlets whiteboard in Foster",
        ]
        expected = None
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                matches = search_spaces(phrase)
                self.assertTrue(matches)
                for row in matches:
                    self.assertEqual(row["building"], "Foster Business Library")
                    self.assertTrue(row["name"].startswith("Study Room"))
                    self.assertIs(row["features"]["outlets"], True)
                    self.assertIs(row["features"]["whiteboard"], True)
                current = [row["id"] for row in matches]
                if expected is None:
                    expected = current
                self.assertEqual(current, expected)

    def test_outlets_and_room_requirements_survive_sentence_variations(self):
        expected = [row["id"] for row in search_spaces("study room with outlets")]
        self.assertTrue(expected)
        for query in ("a study room that has outlets", "study room with outlets please",
                      "study room with outlets and a window"):
            with self.subTest(query=query):
                self.assertEqual([row["id"] for row in search_spaces(query)], expected)
        foster = search_spaces("study room, Foster, with outlets")
        self.assertTrue(foster)
        self.assertEqual({row["building"] for row in foster}, {"Foster Business Library"})
        self.assertTrue(all(row["id"] in expected for row in foster))

    def test_preferably_keeps_outlets_optional(self):
        query = "study room for four people with a whiteboard and preferably outlets"
        matches = app_search(SearchRequest(query=query))
        self.assertTrue(matches)
        self.assertTrue(all(row.capacity >= 4 and row.matched_required == ("whiteboard",)
                            for row in matches))
        self.assertEqual(matches[0].matched_preferred, ("outlets",))
        self.assertTrue(any(not row.matched_preferred for row in matches))

    def test_preference_keeps_rooms_without_outlets(self):
        required = app_search(SearchRequest(query="study room with outlets"))
        preferred = app_search(SearchRequest(query="study room, prefer to have outlets"))
        self.assertTrue(required)
        self.assertGreater(len(preferred), len(required))
        self.assertTrue(all(s.matched_required == ("outlets",) for s in required))
        self.assertEqual([s.space_id for s in preferred if s.matched_preferred],
                         [s.space_id for s in required])
        self.assertFalse(any("Booth" in s.name or "Area" in s.name for s in preferred))

    def test_sentence_merges_capacity_and_keeps_optional_feature_separate(self):
        query = "Find me a study room for eight people with outlets and a whiteboard would be nice"
        _, _, rooms, required, preferred, capacity = interpret_query(query)
        self.assertEqual((rooms, required, preferred, capacity),
                         (True, ("outlets",), ("whiteboard",), 8))
        matches = search_spaces(query)
        self.assertTrue(matches)
        self.assertTrue(all(row["capacity"] >= 8 for row in matches))

    def test_unsupported_constraints_are_not_silently_ignored(self):
        for query in ("study room without outlets", "study room with outlets or a screen",
                      "room tonight", "room between 6pm and 8pm", "room near Foster"):
            with self.subTest(query=query), self.assertRaises(ValueError):
                search_spaces(query)

    def test_zero_matches_do_not_relax_room_or_quiet_requirements(self):
        matches = search_spaces("quiet room for four people with outlets")
        self.assertTrue(all(row["features"]["quiet"] is True for row in matches))
        self.assertTrue(all(row["space_type"] != "open_area" for row in matches))
        self.assertEqual(search_spaces("study room for 100 people with outlets"), [])
