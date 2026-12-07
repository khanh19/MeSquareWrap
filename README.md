# MeSquare Wrap

A "Repo Wrapped" recap of the four MeSquare repositories (MeSquareFE, MeSquareBE, MeSquareMLEngine, MeSquareAssistantBot): story, dashboard and share card.

- `index.html` is the built page. Open it in a browser.
- `lowrap-original.html` is the lowrap page used as the template.
- `gen.py` reads git history from all branches of the four repos and writes `index.html`.

## Rebuild

Clone this repo as `wrap/` next to the four MeSquare repos, then run:

```bash
python3 wrap/gen.py
```
