import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.config import settings


class UnsplashTool:
    """Image search wrapper prepared for Unsplash, isolated from the trip response for now."""

    def __init__(self, access_key: str | None = None, use_mock: bool | None = None) -> None:
        self.access_key = access_key or settings.unsplash_access_key
        self.use_mock = settings.use_mock_tools if use_mock is None else use_mock

    def search_images(self, query: str, count: int = 3) -> list[dict]:
        if self.use_mock or not self.access_key:
            return self._mock_images(query, count)

        try:
            params = urlencode({"query": query, "per_page": count})
            request = Request(
                f"https://api.unsplash.com/search/photos?{params}",
                headers={"Authorization": f"Client-ID {self.access_key}"},
            )
            with urlopen(request, timeout=5) as response:
                data = json.loads(response.read().decode("utf-8"))
            images = [
                {
                    "url": item.get("urls", {}).get("regular", ""),
                    "alt": item.get("alt_description") or query,
                    "source": "unsplash",
                }
                for item in data.get("results", [])
                if item.get("urls", {}).get("regular")
            ]
            return images
        except (OSError, URLError, ValueError, KeyError):
            return self._mock_images(query, count)

    def _mock_images(self, query: str, count: int) -> list[dict]:
        safe_count = max(count, 0)
        return [
            {
                "url": "",
                "alt": f"{query} mock image {index + 1}",
                "source": "mock",
            }
            for index in range(safe_count)
        ]
