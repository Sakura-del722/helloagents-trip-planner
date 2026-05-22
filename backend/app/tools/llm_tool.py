import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from app.config import settings


class LLMTool:
    """OpenAI-compatible text generation wrapper with mock fallback."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        use_mock: bool | None = None,
    ) -> None:
        self.api_key = api_key or settings.llm_api_key
        self.base_url = (base_url or settings.llm_base_url or "").rstrip("/")
        self.model = model or settings.llm_model or "mock-model"
        self.use_mock = settings.use_mock_tools if use_mock is None else use_mock

    def generate_text(self, prompt: str) -> str:
        if self.use_mock or not self.api_key or not self.base_url:
            return self._mock_text(prompt)

        try:
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7,
            }
            request = Request(
                f"{self.base_url}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urlopen(request, timeout=10) as response:
                data = json.loads(response.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
        except (OSError, URLError, ValueError, KeyError, IndexError):
            return self._mock_text(prompt)

    def _mock_text(self, prompt: str) -> str:
        preview = prompt.strip().replace("\n", " ")[:60]
        return f"这是 mock LLM 文本，用于占位后续真实模型调用。提示词摘要：{preview}"
