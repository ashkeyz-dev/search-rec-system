# Run the app

From the repo root, with Python 3.11+:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows PowerShell, use `py -m venv .venv` and `.venv\Scripts\Activate.ps1`.

The four tabs are Search, Browse Spaces, Results, and About. Browse Spaces lists the catalog. Submit the Search form, then open Results to see ranked matches and the facilities they satisfy.

## Data and ranking

`app.py` owns the Streamlit interface. `search.py` defines the app's search request and result types. `space_search.py` builds one BM25 index from `spaces.json` and applies the filters and preference bonuses.

Visit filtering uses published Pacific-time hours in `hours.json` for December 6–12, 2026. The whole visit must fit within an open interval.

After hard filtering, keyword relevance is divided by the highest eligible BM25 score. The preference score is the fraction of requested nice-to-haves matched, with required facilities excluded from that calculation. When both inputs are present, the final score weights keyword relevance at 75% and preferences at 25%. With one input, its score is used directly. Results are paginated after sorting.

## Quiet and group study

The original `quiet` and `conversation` fields remain source-based. The search index
adds two independent suitability flags from each record. `quiet_study` includes
designated quiet areas and rooms or booths that can be used for solo work.
`group_study` requires documented capacity of at least two and either a
room/booth or documented permission to talk; explicitly silent spaces are
excluded. These flags suggest uses, not noise guarantees. Pick the documented
filters when a designation or permission is essential. The phrases “quiet
study” and “group study” use the same flags in keyword search.

## Searching with phrases or sentences

Try `study room in Foster for four people with outlets, whiteboard would be nice`.
Search results show the recognized library, room type, headcount, required
features, and preferences. Use the visit date and time controls for hours.
The text parser supports common phrasing, not arbitrary natural language.
For unsupported wording, use the form filters. If a query asks for a quiet
room, only rooms documented as quiet qualify; quiet study is a broader mode.