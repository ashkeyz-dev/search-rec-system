# Data snapshot

`spaces.json` is the app’s source of truth: **76 records across 12 catalog location groups**. Suzzallo and Allen share a catalog building name; the app can display them separately when there is location evidence. The collection includes 46 bookable rooms or booths, 18 open areas, 10 other rooms, a pod entry, and a computer lab.

- **Space sources:** follow `source` in each row for the UW Libraries, UW LibCal, or UW Health Sciences library listing. `checked_at` records collection time when present. `raw_file` values are legacy collection identifiers; the app does not depend on those archived HTML files.
- **Hours:** `hours.json` records a Dec. 6–12, 2026 snapshot from [UW Libraries hours](https://cal.lib.uw.edu/hours/), checked Dec. 4. Hours use minutes after midnight in Pacific time. An empty array is a recorded closure; a missing schedule is unknown. Future dates reuse the most recent saved schedule for that weekday as an estimate. One catalog record (Douglas Fir Quiet Study Area) has no hours key.
- **Amenities:** `true` means documented, `false` means explicitly absent, and `null` means unknown. Unknown entries do not satisfy a required filter. Unknown capacity does not satisfy a seat requirement.
- **Booking:** some legacy `reservation_url` values are informational links. Only records marked bookable by the catalog surface a booking action. The app does not know occupancy or whether a reservation slot is free.
- **Exports:** `spaces.csv` flattens documented amenities for spreadsheet review; blanks are unknown. `coverage.json` counts documented, absent, and unknown values. Regenerate both with `python export_data.py`.

The release carries forward the team’s existing snapshot. It does not add invented records or claim the source pages were refreshed.
