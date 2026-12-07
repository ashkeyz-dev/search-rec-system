import unittest

from space_search import SpaceIndex, search_spaces


def ids(query="", **filters):
    return {space["id"] for space in search_spaces(query, **filters)}


class SearchTests(unittest.TestCase):
    def test_room_matches_both_study_modes(self):
        for mode in ("quiet", "group"):
            self.assertIn("11916", ids(f"{mode} study", group_size=1))
            self.assertIn("11916", ids(must_have=(f"{mode}_study",)))

    def test_designation_and_permission_are_independent(self):
        self.assertIn("oa-szl-reading-room", ids("quiet study"))
        self.assertNotIn("oa-szl-reading-room", ids("group study"))
        self.assertNotIn("11916", ids(must_have=("quiet",)))
        self.assertNotIn("11916", ids(must_have=("conversation",)))
        self.assertNotIn("oa-ougl-pods", ids("group study"))

    def test_group_size_and_hours_filters(self):
        self.assertNotIn("11916", ids("group study", group_size=7))
        self.assertIn("10088", ids("group study", visit_date="2026-12-08",
                                   start_time="18:00", end_time="20:00"))
        self.assertNotIn("10088", ids("group study", visit_date="2026-12-11",
                                      start_time="18:00", end_time="20:00"))
        with self.assertRaises(ValueError):
            ids(visit_date="2026-12-08", start_time="18:00")

    def test_aliases_in_source_description(self):
        index = SpaceIndex([dict(id="x", name="Room X", description="Monitor",
                                 features={"display": None})])
        self.assertEqual([item["id"] for item in index.search("screen")], ["x"])

    def test_optional_equipment_does_not_remove_results(self):
        required = ("outlets",)
        self.assertEqual(ids("group study", must_have=required),
                         ids("group study", must_have=required, nice_to_have=("whiteboard",)))
