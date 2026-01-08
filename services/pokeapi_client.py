import requests


# User-friendly exception for API issues shown in the GUI.
class PokeApiError(Exception):
    pass


# Simple data containers used by the UI.
class PokemonSummary:
    # Holds a name for list displays in the browse page.
    def __init__(self, name):
        self.name = name


class PokemonData:
    # Full Pokemon details used by detail and compare pages.
    def __init__(
        self,
        pid,
        name,
        height_m,
        weight_kg,
        types,
        abilities,
        stats,
        sprite_url,
        official_artwork_url,
        species_url,
        top_moves,
    ):
        self.id = pid
        self.name = name
        self.height_m = height_m
        self.weight_kg = weight_kg
        self.types = types
        self.abilities = abilities
        self.stats = stats
        self.sprite_url = sprite_url
        self.official_artwork_url = official_artwork_url
        self.species_url = species_url
        self.top_moves = top_moves


# Client wrapper for PokeAPI with simple caching and parsing helpers.
class PokeApiClient:
    BASE_URL = "https://pokeapi.co/api/v2"

    def __init__(self, timeout=10):
        self.timeout = timeout
        self._cache = {}

    def _get_json(self, path_or_url):
        # Centralized GET with caching and error handling.
        url = path_or_url
        if not url.startswith("http"):
            url = f"{self.BASE_URL}{path_or_url}"

        if url in self._cache:
            return self._cache[url]

        try:
            resp = requests.get(url, timeout=self.timeout)
        except requests.RequestException as e:
            raise PokeApiError(f"Network error: {e}") from e

        if resp.status_code == 404:
            raise PokeApiError("Not found. Check spelling, or try a different value.")
        if resp.status_code != 200:
            raise PokeApiError(f"API error (status {resp.status_code}). Please try again.")

        data = resp.json()
        self._cache[url] = data
        return data

    # ----- Endpoints -----
    def get_pokemon(self, name_or_id):
        value = str(name_or_id).strip().lower()
        return self._get_json(f"/pokemon/{value}")

    def list_pokemon(self, limit=20, offset=0):
        return self._get_json(f"/pokemon?limit={int(limit)}&offset={int(offset)}")

    def get_type(self, type_name_or_id):
        value = str(type_name_or_id).strip().lower()
        return self._get_json(f"/type/{value}")

    def list_types(self):
        data = self._get_json("/type?limit=1000")
        return [r["name"] for r in data.get("results", [])]

    def get_ability(self, ability_name_or_id):
        value = str(ability_name_or_id).strip().lower()
        return self._get_json(f"/ability/{value}")

    def get_species_by_url(self, url):
        return self._get_json(url)

    def get_evolution_chain_by_url(self, url):
        return self._get_json(url)

    # ----- Parsing helpers for the UI -----
    @staticmethod
    def parse_pokemon(pokemon_json):
        # PokeAPI units: height in decimetres, weight in hectograms.
        pid = int(pokemon_json["id"])
        name = str(pokemon_json["name"])
        height_m = float(pokemon_json.get("height", 0)) / 10.0
        weight_kg = float(pokemon_json.get("weight", 0)) / 10.0

        types = [t["type"]["name"] for t in pokemon_json.get("types", [])]
        abilities = [a["ability"]["name"] for a in pokemon_json.get("abilities", [])]

        stats = {}
        for s in pokemon_json.get("stats", []):
            stats[s["stat"]["name"]] = int(s["base_stat"])

        sprites = pokemon_json.get("sprites") or {}
        sprite_url = sprites.get("front_default")
        other = sprites.get("other") or {}
        official = (other.get("official-artwork") or {}).get("front_default")

        species_url = ((pokemon_json.get("species") or {}).get("url"))

        # Moves can be huge, so keep a small slice for the GUI.
        moves = []
        for m in pokemon_json.get("moves", [])[:10]:
            mv = (m.get("move") or {}).get("name")
            if mv:
                moves.append(str(mv))

        return PokemonData(
            pid=pid,
            name=name,
            height_m=height_m,
            weight_kg=weight_kg,
            types=types,
            abilities=abilities,
            stats=stats,
            sprite_url=sprite_url,
            official_artwork_url=official,
            species_url=species_url,
            top_moves=moves,
        )

    # ----- Evolution helpers -----
    @staticmethod
    def evolution_paths(chain_json):
        # The evolution chain is a tree; we flatten it into separate paths.
        root = chain_json.get("chain") or {}
        paths = []

        def dfs(node, current):
            species = (node.get("species") or {}).get("name")
            if species:
                current = current + [str(species)]

            children = node.get("evolves_to") or []
            if not children:
                if current:
                    paths.append(current)
                return
            for child in children:
                if isinstance(child, dict):
                    dfs(child, current)

        if isinstance(root, dict):
            dfs(root, [])
        return paths

    @staticmethod
    def evolution_lines_from_chain(chain_json):
        # Build display lines while removing duplicates.
        paths = PokeApiClient.evolution_paths(chain_json)
        lines = []
        for p in paths:
            lines.append(" -> ".join([name.replace("-", " ").title() for name in p]))

        seen = set()
        unique = []
        for line in lines:
            if line not in seen:
                unique.append(line)
                seen.add(line)
        return unique

    @staticmethod
    def evolution_species(chain_json):
        # Flatten paths into a unique ordered list of species names.
        paths = PokeApiClient.evolution_paths(chain_json)
        ordered = []
        seen = set()
        for path in paths:
            for name in path:
                if name not in seen:
                    ordered.append(name)
                    seen.add(name)
        return ordered

    # ----- Browse helpers -----
    @staticmethod
    def summaries_from_type(type_json, max_items=200):
        # type_json["pokemon"] is a list of {pokemon: {name,url}, slot: ...}
        items = type_json.get("pokemon", [])
        out = []
        for entry in items[:max_items]:
            p = entry.get("pokemon") or {}
            if "name" in p and "url" in p:
                out.append(PokemonSummary(name=p["name"]))
        return out

    @staticmethod
    def summaries_from_ability(ability_json, max_items=200):
        items = ability_json.get("pokemon", [])
        out = []
        for entry in items[:max_items]:
            p = entry.get("pokemon") or {}
            if "name" in p and "url" in p:
                out.append(PokemonSummary(name=p["name"]))
        return out

    @staticmethod
    def english_ability_effect(ability_json):
        for e in ability_json.get("effect_entries", []):
            lang = (e.get("language") or {}).get("name")
            if lang == "en":
                return str(e.get("short_effect") or e.get("effect") or "").strip()
        return "No English effect text available."
