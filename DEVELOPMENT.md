# Run the app

From the repo root, with Python 3.11+:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows PowerShell, use `py -m venv .venv` to create the environment and `.\.venv\Scripts\Activate.ps1` to activate it.

The app has three tabs: **Search**, **Browse Spaces**, and **About**. In **Search**, enter a query and choose any filters, then click **Find spaces**. Ranked matches appear below the form. **Browse Spaces** lets you explore the catalog by library.


## Data and ranking

`app.py` runs the Streamlit interface. `search.py` defines search requests and results. `space_search.py` builds a BM25 index from `data/spaces.json` and applies the filters and ranking logic.

The app uses the saved Pacific-time hours in `data/hours.json` for December 6–12, 2026. When no exact date is available, it uses the most recent saved schedule for that weekday and labels the hours as estimated. The entire visit must fit within one open interval. Building hours do not indicate whether a room is available to book.

After applying required filters, the app normalizes keyword relevance by dividing each eligible space's BM25 score by the highest eligible score, when that score is nonzero. The preference score is the fraction of requested nice-to-haves the space matches. Facilities already marked as required are excluded from that calculation.

When both a keyword query and preferences are supplied, the final score combines **75% keyword relevance** and **25% preference match**. If only one is supplied, the app uses that score directly.

Run `python3 evaluate.py` to compare BM25 alone, BM25 with required filters, and BM25 with required filters and preference ranking. Detailed results are written to `results/scenario_metrics.csv`. Run `python3 ranking_demo.py` to print the three rankings for a full-sentence variant of the Engineering Library screen scenario.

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

## Optional AI keyword matching

Set `OPENAI_API_KEY` in the server environment before starting Streamlit.
The Search form then offers **Use AI keyword matching**. It sends only the
keyword portion of a submitted query to the OpenAI Responses API. The default
model is `gpt-4o-mini` and can be changed with `OPENAI_KEYWORD_MODEL`.
The rewrite is limited to terms in the existing index. Required conditions
and preferences still come from the parser and form. If the API call fails
or returns no usable terms, search uses the original keywords.
`evaluate.py` continues to run the deterministic benchmark without API calls.
