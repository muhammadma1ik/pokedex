# Pokédex Utility Suite (Tkinter + PokéAPI)

## Features
- Search Pokémon by name/ID
- Random Pokémon
- Browse by Type (dropdown loaded from the API) or Ability
- Detail view (sprite, types, abilities, size, base stats, top moves)
- Evolution chain (on-demand load)
- Favourites (persistent JSON) + export to CSV
- Compare two Pokémon base stats

## Setup
```bash
python -m venv .venv
source .venv/bin/activate    # mac/linux
# .venv\Scripts\activate   # windows
pip install -r requirements.txt
python main.py
```

## Notes
- Images require Pillow. If you don't install Pillow, the app still runs but will show a placeholder instead of sprites.
- Favourites are saved to `data/favourites.json`.
- CSV export is written to `data/favourites_export.csv`.
