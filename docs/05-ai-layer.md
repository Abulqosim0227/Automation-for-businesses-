> **RULES — READ BEFORE EVERY FILE**
> 1. Never write code without asking permission first. Explain what you will write and why before writing it.
> 2. After writing code, explain it, then ask permission before moving to the next function/file.
> 3. State which file you are starting with before touching it.
> 4. Code must be: clean, fast, understandable. No unnecessary comments. No emojis. No bloat.
> 5. Shorter and cleaner is better than longer. Every line must earn its place.
> 6. Top priority: privacy and security. Users' data depends on us.
> 7. Check your own code after writing it. Alert on any concerns.
> 8. Never skip or forget these rules.

# 05 — AI Layer

## Overview
Dual-API AI layer using GPT-5 Nano (primary) and Grok (fallback) with health checks, automatic failover, token budget management, graceful degradation, response caching, and rate limiting.

## Architecture Decisions
- **Two AI endpoints**: GPT-5 Nano as primary, Grok as fallback — both via simple GET API
- **Health checks**: Periodic ping to both endpoints; auto-switch if primary is unhealthy
- **Fallback chain**: GPT-5 Nano → Grok → raw DB data (graceful degradation)
- **Token budget**: Per-business daily limits by subscription plan (free: 1K, basic: 10K, pro: 100K)
- **Response caching**: Identical queries cached in Redis for 5 min
- **Rate limiting**: Redis-based per-business hourly rate limits

## AI Endpoints

| Role | Model | URL | Method |
|------|-------|-----|--------|
| Primary | GPT-5 Nano | `https://viscodev.x10.mx/GPT-5-NANO/api.php` | GET `?message=` |
| Fallback | Grok | `https://viscodev.x10.mx/GROK/api.php` | GET `?message=` |

### API Contract (both endpoints share the same format)
**Request**: `GET ?message=<url-encoded text>`
**Response**:
```json
{
  "success": true,
  "message": "original message",
  "response": "AI response text here",
  "timestamp": "2026-02-22 12:00:42",
  "response_length": 193
}
```

## AI Router Flow

```
User Question
     │
     ▼
┌─────────────────────┐
│  Check token budget  │ ─── Over limit? → Return budget exceeded message
└──────────┬──────────┘
           │
     ┌─────▼──────┐
     │ Check cache │ ─── Cached? → Return cached response
     └─────┬──────┘
           │
     ┌─────▼──────┐
     │ Rate limit  │ ─── Over rate? → Return rate limit message
     └─────┬──────┘
           │
     ┌─────▼──────────┐
     │ Build context   │ ← Business data from DB
     │ (system prompt  │ ← Recent conversation history
     │  + user query)  │ ← Relevant metrics
     └─────┬──────────┘
           │
     ┌─────▼──────────────────┐
     │  GPT-5 Nano (primary)  │ ─── Error/timeout?
     └─────┬──────────────────┘            │
           │                         ┌─────▼────────┐
           │                         │ Grok (fallback)│ ─── Error? → Graceful degradation
           │                         └─────┬────────┘
           │◀──────────────────────────────┘
     ┌─────▼──────────┐
     │ Store response  │ → ai_conversations table
     │ Update tokens   │ → Redis counter
     │ Cache response   │ → Redis (5 min TTL)
     └────────────────┘
```

## Health Check System

Periodic health check runs every `AI_HEALTH_CHECK_INTERVAL` seconds (default 300 = 5 min):

```python
class AIHealthChecker:
    """Tracks health status of both AI endpoints."""

    def __init__(self):
        self.primary_healthy: bool = True
        self.fallback_healthy: bool = True
        self.last_check: datetime | None = None

    async def check_health(self):
        """Ping both endpoints with a simple 'ping' message."""
        self.primary_healthy = await self._ping(settings.ai_primary_url)
        self.fallback_healthy = await self._ping(settings.ai_fallback_url)
        self.last_check = datetime.now()

    async def _ping(self, url: str, timeout: float = 5.0) -> bool:
        """Send a lightweight test request."""
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.get(url, params={"message": "ping"})
                data = resp.json()
                return data.get("success") is True
        except Exception:
            return False

    def get_preferred_url(self) -> str | None:
        """Return the best available endpoint URL."""
        if self.primary_healthy:
            return settings.ai_primary_url
        if self.fallback_healthy:
            return settings.ai_fallback_url
        return None  # Both down → graceful degradation
```

## AI Client (ai/openrouter_client.py → renamed to ai/ai_client.py conceptually)

```python
class AIClient:
    """Calls GPT-5 Nano or Grok via GET ?message= API."""

    async def chat(self, message: str, preferred_url: str | None = None) -> dict:
        """
        Send message to AI endpoint.
        Returns: {"response": str, "model": str, "response_length": int}
        Raises: AIUnavailableError if both endpoints fail.
        """
        urls_to_try = []
        if preferred_url:
            urls_to_try.append(preferred_url)
        # Always try both in order
        for url in [settings.ai_primary_url, settings.ai_fallback_url]:
            if url not in urls_to_try:
                urls_to_try.append(url)

        last_error = None
        for url in urls_to_try:
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.get(url, params={"message": message})
                    resp.raise_for_status()
                    data = resp.json()
                    if data.get("success"):
                        model = "gpt5-nano" if "GPT-5" in url else "grok"
                        return {
                            "response": data["response"],
                            "model": model,
                            "response_length": data.get("response_length", 0),
                        }
            except Exception as e:
                last_error = e
                continue

        raise AIUnavailableError(f"Both AI endpoints failed: {last_error}")
```

## System Prompts (ai/prompts.py)

### Business Assistant Context
Since both APIs use a simple `?message=` parameter (not chat/completions format), we build a single prompt string that includes context:

```
You are BizBot, an AI business assistant for small businesses in Uzbekistan.

Business: {business_name} ({business_type})
Currency: UZS (Uzbekistani som)
Language: Respond in {language}

Recent data:
- Today's sales: {today_sales} UZS ({today_count} transactions)
- This week: {week_sales} UZS
- Low stock items: {low_stock_items}
- Top product: {top_product}

Conversation history:
{recent_messages}

User question: {user_question}

Instructions:
- Reference specific numbers from the data above
- Give actionable advice
- Keep response concise (under 200 words)
```

## Token Budget Management

```python
PLAN_LIMITS = {
    "free": settings.ai_free_daily_tokens,      # 1,000
    "basic": settings.ai_basic_daily_tokens,     # 10,000
    "pro": settings.ai_pro_daily_tokens,         # 100,000
}

async def check_token_budget(redis, business_id: str, plan: str) -> tuple[bool, int]:
    """Check if business has remaining token budget today."""
    today = datetime.now().strftime("%Y-%m-%d")
    key = f"ai_tokens:{business_id}:{today}"
    used = int(await redis.get(key) or 0)
    limit = PLAN_LIMITS.get(plan, PLAN_LIMITS["free"])
    return used < limit, limit - used

async def record_token_usage(redis, business_id: str, chars_used: int):
    """Increment daily token counter (using response_length as proxy)."""
    today = datetime.now().strftime("%Y-%m-%d")
    key = f"ai_tokens:{business_id}:{today}"
    await redis.incrby(key, chars_used)
    await redis.expire(key, 86400)  # 24h TTL
```

## Graceful Degradation

When both AI endpoints are down or budget is exceeded:
```python
async def fallback_response(business_id, question, db, language):
    """Provide raw DB data when AI is unavailable."""
    keywords_sales = {"sales", "revenue", "sotish", "продажи", "выручка", "sotuv"}
    keywords_stock = {"stock", "inventory", "zaxira", "склад", "товар", "mahsulot"}

    question_lower = question.lower()

    if any(kw in question_lower for kw in keywords_sales):
        stats = await reports_service.get_daily_summary(db, business_id)
        return format_sales_fallback(stats, language)

    if any(kw in question_lower for kw in keywords_stock):
        low = await inventory_service.get_low_stock(db, business_id)
        return format_stock_fallback(low, language)

    return get_translation(language, "ai_unavailable")
```

## Conversation History

```python
async def get_conversation_context(db, business_id, limit=10):
    """Get recent conversation for context window."""
    messages = await db.execute(
        select(AIConversation)
        .where(AIConversation.business_id == business_id)
        .order_by(AIConversation.created_at.desc())
        .limit(limit)
    )
    return [
        f"{'User' if m.role == 'user' else 'Assistant'}: {m.message}"
        for m in reversed(messages.scalars().all())
    ]
```

## Response Caching

```python
async def get_cached_response(redis, business_id: str, question_hash: str):
    key = f"ai_cache:{business_id}:{question_hash}"
    return await redis.get(key)

async def cache_response(redis, business_id: str, question_hash: str, response: str):
    key = f"ai_cache:{business_id}:{question_hash}"
    await redis.setex(key, 300, response)  # 5 min TTL
```
