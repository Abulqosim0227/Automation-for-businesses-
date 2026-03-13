import httpx

from app.config import settings


class AIUnavailableError(Exception):
    pass


class AIClient:
    async def chat(self, message: str, preferred_url: str | None = None) -> dict:
        urls_to_try = []
        if preferred_url:
            urls_to_try.append(preferred_url)
        for url in [settings.ai_primary_url, settings.ai_fallback_url]:
            if url not in urls_to_try:
                urls_to_try.append(url)

        last_error = None
        for url in urls_to_try:
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.get(url, params={"message": message})
                    resp.raise_for_status()
                    data = resp.json()
                    if data.get("success"):
                        model = "gpt5-nano" if "GPT-5" in url else "grok"
                        return {
                            "response": data["response"],
                            "model": model,
                            "response_length": data.get("response_length", len(data.get("response", ""))),
                        }
            except Exception as e:
                last_error = e
                continue

        raise AIUnavailableError(f"Both AI endpoints failed: {last_error}")


class AIHealthChecker:
    def __init__(self):
        self.primary_healthy: bool = True
        self.fallback_healthy: bool = True
        self._primary_fail_count: int = 0
        self._fallback_fail_count: int = 0

    async def check_health(self):
        self.primary_healthy = await self._ping(settings.ai_primary_url)
        if self.primary_healthy:
            self._primary_fail_count = 0
        else:
            self._primary_fail_count += 1
        # Only check fallback if primary is down
        if not self.primary_healthy:
            self.fallback_healthy = await self._ping(settings.ai_fallback_url)
            if self.fallback_healthy:
                self._fallback_fail_count = 0
            else:
                self._fallback_fail_count += 1

    async def _ping(self, url: str) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.head(url)
                return resp.status_code < 500
        except Exception:
            return False

    def get_preferred_url(self) -> str | None:
        if self.primary_healthy:
            return settings.ai_primary_url
        if self.fallback_healthy:
            return settings.ai_fallback_url
        return None

    def mark_failed(self, url: str):
        if url == settings.ai_primary_url:
            self.primary_healthy = False
            self._primary_fail_count += 1
        elif url == settings.ai_fallback_url:
            self.fallback_healthy = False
            self._fallback_fail_count += 1


ai_client = AIClient()
health_checker = AIHealthChecker()
