import unittest

from search import SearchRequest, search_spaces as app_search
from space_search import SCHEDULES, hours_for_date, search_spaces, spaces, visit_minutes


class ReleaseTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len({row["id"] for row in spaces}), len(spaces))
        for row in spaces:
            self.assertTrue(row["source"].startswith("https://"))
            self.assertTrue(row.get("hours_key") is None or row["hours_key"] in SCHEDULES)
            self.assertTrue(all(value is None or type(value) is bool
                                for value in row["features"].values()))

    def test_library_alias_and_open_area_booking(self):
        matches = app_search(SearchRequest(query="quiet, foaster business"))
        self.assertTrue(matches)
        self.assertEqual({row.library for row in matches}, {"Foster Business Library"})
        self.assertTrue(all("quiet_study" in row.study_modes for row in matches))
        foster = app_search(SearchRequest(query="Foster"))
        self.assertTrue(any(row.reservation_url for row in foster))
        area = next(row for row in foster if "Open Study Areas" in row.name)
        self.assertFalse(area.reservation_url)
        self.assertTrue(area.source_url)

    def test_future_hours_and_midnight(self):
        self.assertEqual(hours_for_date("Art Library", "2026-12-12"), ([], False))
        self.assertEqual(hours_for_date("Art Library", "2026-12-19"), ([], True))
        self.assertEqual(visit_minutes("2026-12-23", "23:30", "00:00"), (1410, 1440))
        matches = search_spaces(visit_date="2026-12-23", start_time="08:30",
                                end_time="18:30", must_have=["outlets"])
        self.assertEqual(len(matches), 18)
        self.assertTrue(all(row["estimated_hours"] for row in matches))

    def test_rankers_share_candidate_eligibility(self):
        kwargs = {"group_size": 4, "must_have": ["display"], "nice_to_have": ["whiteboard"]}
        results = [search_spaces("screen in Engineering Library", ranking=method, **kwargs)
                   for method in ("keyword", "bm25", "hybrid")]
        self.assertTrue(results[0])
        self.assertEqual(*[{row["id"] for row in rows} for rows in results[:2]])
        self.assertEqual({row["id"] for row in results[0]}, {row["id"] for row in results[2]})
