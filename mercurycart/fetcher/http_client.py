import random
import time
from typing import Dict, Optional
import requests
from mercurycart.config.settings import settings

UA_POOL = [ua.strip() for ua in (settings.ua_pool or "").split("|") if ua.strip()]

BASE_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "DNT": "1",
    "Upgrade-Insecure-Requests": "1",
}

class HttpClient:
    def __init__(self, rate_limit_per_sec: float | None = None, timeout: int | None = None):
        self.rate_limit_per_sec = rate_limit_per_sec or settings.rate_limit_per_sec
        self.timeout = timeout or settings.request_timeout
        self._last_ts = 0.0
        self.session = requests.Session()

    def _respect_rate(self):
        if self._last_ts <= 0:
            self._last_ts = time.time()
            return
        min_interval = 1.0 / max(0.1, self.rate_limit_per_sec)
        elapsed = time.time() - self._last_ts
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed + 0.1 + random.uniform(0.0, 0.3))
        self._last_ts = time.time()

    def get(self, url: str, headers: Optional[Dict[str, str]] = None, params: Optional[Dict[str, str]] = None) -> requests.Response:
        self._respect_rate()
        h = BASE_HEADERS.copy()
        h["User-Agent"] = random.choice(UA_POOL) if UA_POOL else "Mozilla/5.0"
        if headers:
            h.update(headers)
        resp = self.session.get(url, headers=h, params=params, timeout=self.timeout)
        return resp
