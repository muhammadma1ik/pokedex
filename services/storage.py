import csv
import json
from pathlib import Path


# Simple data class for a favourite Pokemon entry.
class Favourite:
    def __init__(self, pid, name):
        self.id = pid
        self.name = name

    def to_dict(self):
        return {"id": self.id, "name": self.name}


# Simple JSON persistence for favourites.
class FavouritesStore:
    def __init__(self, path):
        self.path = Path(path)
        self.items = []

    def load(self):
        # Load favourites from disk; reset to empty if file is missing/corrupt.
        if not self.path.exists():
            self.items = []
            return self.items

        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.items = [Favourite(int(x["id"]), str(x["name"])) for x in data]
        except Exception:
            self.items = []
        return self.items

    def save(self):
        # Save favourites to disk in a simple JSON list.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [x.to_dict() for x in self.items]
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def add(self, fav):
        # Add only if not already present by id.
        if any(x.id == fav.id for x in self.items):
            return False
        self.items.append(fav)
        self.items.sort(key=lambda x: x.id)
        self.save()
        return True

    def remove_by_id(self, pid):
        # Remove a favourite by id; returns False if it was not found.
        before = len(self.items)
        self.items = [x for x in self.items if x.id != pid]
        if len(self.items) == before:
            return False
        self.save()
        return True

    def clear(self):
        self.items = []
        self.save()

    def export_csv(self, path):
        # Export favourites to a CSV file for spreadsheets.
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "name"])
            for item in self.items:
                writer.writerow([item.id, item.name])
        return out_path
