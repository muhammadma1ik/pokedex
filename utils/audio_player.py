from pathlib import Path
import threading

import requests

try:
    import pygame
except Exception:
    pygame = None


# Custom error for audio playback/download issues.
class AudioPlayerError(Exception):
    pass


# Small helper that downloads and plays Pokemon cries with caching.
class CryPlayer:
    BASE_URL = "https://raw.githubusercontent.com/PokeAPI/cries/master"

    def __init__(self, cache_dir="data/cries"):
        self.cache_dir = Path(cache_dir)
        self._init_lock = threading.Lock()
        self._mixer_ready = False

    def _ensure_mixer(self):
        if pygame is None:
            raise AudioPlayerError("pygame is not installed. Install requirements to play cries.")
        with self._init_lock:
            if not self._mixer_ready:
                pygame.mixer.init()
                self._mixer_ready = True

    def _download_cry(self, pokemon_id, variant):
        out = self.cache_dir / f"{variant}_{pokemon_id}.ogg"
        if out.exists():
            return out
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        url = f"{self.BASE_URL}/cries/pokemon/{variant}/{pokemon_id}.ogg"
        resp = requests.get(url, timeout=15)
        if resp.status_code != 200:
            raise AudioPlayerError(f"Failed to download cry ({variant}).")
        out.write_bytes(resp.content)
        return out

    def get_cry_path(self, pokemon_id):
        # Try latest first, then fallback to legacy.
        last_error = None
        for variant in ("latest", "legacy"):
            try:
                return self._download_cry(pokemon_id, variant)
            except Exception as e:
                last_error = e
        raise AudioPlayerError(str(last_error) if last_error else "Cry download failed.")

    def play_cry(self, pokemon_id):
        self._ensure_mixer()
        path = self.get_cry_path(pokemon_id)
        pygame.mixer.music.stop()
        pygame.mixer.music.load(str(path))
        pygame.mixer.music.play()
