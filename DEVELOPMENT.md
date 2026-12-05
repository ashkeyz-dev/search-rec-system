# Run the app

From the repo root, with Python 3.11+:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows PowerShell, use `py -m venv .venv` and `.venv\Scripts\Activate.ps1`.

The four tabs are Search, Browse Spaces, Results, and About. The controls on Search show the planned inputs. The Search button is disabled, and Browse Spaces and Results show placeholders until the catalog and search are connected.

## Where to build next

- **App experience:** `app.py` owns the form and result area. Add visit inputs, cards, and distinct empty states as the search contract expands.
- **Data and search:** `search.py` defines what the UI sends to the search function and what it gets back. Agree on feature keys and the catalog schema before connecting data, hard filters, and ranking.
- **Evaluation:** Write scenarios for must-haves vs. optional preferences and missing hours. Once the search is implemented, compare BM25 with the same filters against preference ranking.

The catalog, visit-hours logic, ranking, and evaluation are follow-up work. The existing README remains the project proposal.
