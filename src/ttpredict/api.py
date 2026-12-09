"""A small, polite, cached client for the Chess.com Published Data API.

Every response is stored gzipped under data/raw/<api path>.json.gz, so reruns are offline
and the exact inputs of a result can be inspected. 404/410 responses are cached as a marker.
"""

from __future__ import annotations

import gzip
import json
import threading
import time
from pathlib import Path

import requests

from .config import RAW_DIR, USER_AGENT

BASE = "https://api.chess.com/pub/"
_MISSING = {"__status__": "missing"}


class Client:
    def __init__(self, cache_dir: Path = RAW_DIR, offline: bool = False, min_interval: float = 0.1):
        self.cache_dir = Path(cache_dir)
        self.offline = offline
        self.min_interval = min_interval
        self._local = threading.local()
        self.network_calls = 0

    def _session(self) -> requests.Session:
        s = getattr(self._local, "session", None)
        if s is None:
            s = requests.Session()
            s.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
            self._local.session = s
        return s

    def cache_path(self, path: str) -> Path:
        path = path.removeprefix(BASE).strip("/")
        return self.cache_dir / f"{path}.json.gz"

    def is_cached(self, path: str) -> bool:
        return self.cache_path(path).exists()

    def get(self, path: str) -> dict | None:
        """Return the JSON at BASE/path, or None if the API says it does not exist."""
        cp = self.cache_path(path)
        if cp.exists():
            with gzip.open(cp, "rt", encoding="utf-8") as f:
                data = json.load(f)
            return None if data == _MISSING else data
        if self.offline:
            raise FileNotFoundError(f"not cached and offline: {path}")

        url = BASE + path.removeprefix(BASE).strip("/")
        delay = 2.0
        for attempt in range(8):
            try:
                r = self._session().get(url, timeout=60)
            except requests.RequestException:
                r = None
            self.network_calls += 1
            if r is not None and r.status_code == 200:
                data = r.json()
                break
            if r is not None and r.status_code in (404, 410):
                data = _MISSING
                break
            time.sleep(delay)  # 429 (rate limit), 5xx or a network error: back off and retry
            delay = min(delay * 2, 60)
        else:
            raise RuntimeError(f"giving up on {url}")
        time.sleep(self.min_interval)

        cp.parent.mkdir(parents=True, exist_ok=True)
        tmp = cp.with_suffix(".tmp")
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            json.dump(data, f)
        tmp.replace(cp)
        return None if data == _MISSING else data
