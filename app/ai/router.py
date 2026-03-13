import hashlib
import uuid

from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.openrouter_client import AIUnavailableError, ai_client, health_checker
from app.ai.prompts import build_prompt
from app.config import settings
from app.models.business import Business
from app.models.invoice import AIConversation
from app.services.inventory import inventory_service
from app.services.reports import reports_service

PLAN_LIMITS = {
    "free": settings.ai_free_daily_tokens,
    "basic": settings.ai_basic_daily_tokens,
    "pro": settings.ai_pro_daily_tokens,
}


async def check_token_budget(redis: Redis, business_id: str, plan: str) -> tuple[bool, int]:
    from datetime import datetime
    today = datetime.now().strftime("%Y-%m-%d")
    key = f"ai_tokens:{business_id}:{today}"
    used = int(await redis.get(key) or 0)
    limit = PLAN_LIMITS.get(plan, PLAN_LIMITS["free"])
    return used < limit, limit - used


async def record_token_usage(redis: Redis, business_id: str, chars_used: int):
    from datetime import datetime
    today = datetime.now().strftime("%Y-%m-%d")
    key = f"ai_tokens:{business_id}:{today}"
    await redis.incrby(key, chars_used)
    await redis.expire(key, 86400)


async def get_cached_response(redis: Redis, business_id: str, question_hash: str) -> str | None:
    key = f"ai_cache:{business_id}:{question_hash}"
    result = await redis.get(key)
    return result.decode() if result else None


async def cache_response(redis: Redis, business_id: str, question_hash: str, response: str):
    key = f"ai_cache:{business_id}:{question_hash}"
    await redis.setex(key, 1800, response)  # 30 min cache


async def get_conversation_context(db: AsyncSession, business_id: uuid.UUID, limit: int = 4) -> str:
    result = await db.execute(
        select(AIConversation)
        .where(AIConversation.business_id == business_id)
        .order_by(AIConversation.created_at.desc())
        .limit(limit)
    )
    messages = list(reversed(result.scalars().all()))
    if not messages:
        return "No previous conversation."
    return "\n".join(
        f"{'User' if m.role == 'user' else 'Assistant'}: {m.message}" for m in messages
    )


async def process_question(
    db: AsyncSession,
    redis: Redis,
    business: Business,
    question: str,
) -> str:
    # Check budget (admins bypass)
    if business.owner_telegram_id not in settings.admin_telegram_ids:
        allowed, remaining = await check_token_budget(redis, str(business.id), business.subscription_plan)
        if not allowed:
            return "Daily AI limit reached. Resets tomorrow at midnight."

    # Check cache
    q_hash = hashlib.md5(question.lower().strip().encode()).hexdigest()
    cached = await get_cached_response(redis, str(business.id), q_hash)
    if cached:
        return cached

    # Build context
    daily = await reports_service.get_daily_summary(db, business.id)
    weekly = await reports_service.get_weekly_summary(db, business.id)
    low_stock = await inventory_service.get_low_stock(db, business.id)
    top_products = await reports_service.get_top_products(db, business.id, days=7, limit=1)
    conversation = await get_conversation_context(db, business.id)

    low_stock_str = ", ".join(f"{p.name} ({p.quantity})" for p in low_stock[:5]) or "None"
    top_product_str = top_products[0]["name"] if top_products else "N/A"

    prompt = build_prompt(
        business_name=business.name,
        business_type=business.type,
        language=business.language,
        today_sales=str(daily["total_sales"]),
        today_count=daily["transaction_count"],
        week_sales=str(weekly["total_sales"]),
        low_stock_items=low_stock_str,
        top_product=top_product_str,
        recent_messages=conversation,
        user_question=question,
    )

    # Call AI
    try:
        preferred = health_checker.get_preferred_url()
        result = await ai_client.chat(prompt, preferred)
        response_text = result["response"]
        model = result["model"]
        response_length = result["response_length"]
    except AIUnavailableError:
        return await fallback_response(db, business, question)

    # Store conversation
    db.add(AIConversation(business_id=business.id, role="user", message=question))
    db.add(AIConversation(
        business_id=business.id, role="assistant", message=response_text,
        model_used=model, tokens_used=response_length,
    ))
    await db.flush()

    # Update budget + cache
    await record_token_usage(redis, str(business.id), response_length)
    await cache_response(redis, str(business.id), q_hash, response_text)

    return response_text


async def fallback_response(db: AsyncSession, business: Business, question: str) -> str:
    keywords_sales = {"sales", "revenue", "sotish", "sotuv", "продажи", "выручка"}
    keywords_stock = {"stock", "inventory", "zaxira", "склад", "товар", "mahsulot", "ombor"}
    q_lower = question.lower()

    if any(kw in q_lower for kw in keywords_sales):
        data = await reports_service.get_daily_summary(db, business.id)
        return f"Today: {data['total_sales']} UZS from {data['transaction_count']} transactions."

    if any(kw in q_lower for kw in keywords_stock):
        low = await inventory_service.get_low_stock(db, business.id)
        if low:
            items = "\n".join(f"- {p.name}: {p.quantity} left" for p in low[:5])
            return f"Low stock items:\n{items}"
        return "All products are well-stocked."

    return "AI is temporarily unavailable. Please try again later."


async def generate_weekly_insights(db: AsyncSession, business: Business, weekly_data: dict) -> str:
    prompt = build_prompt(
        business_name=business.name,
        business_type=business.type,
        language=business.language,
        today_sales=str(weekly_data["total_sales"]),
        today_count=weekly_data["transaction_count"],
        week_sales=str(weekly_data["total_sales"]),
        low_stock_items="N/A",
        top_product="N/A",
        recent_messages="",
        user_question="Give a brief weekly business summary with actionable tips.",
    )
    try:
        preferred = health_checker.get_preferred_url()
        result = await ai_client.chat(prompt, preferred)
        return result["response"]
    except AIUnavailableError:
        return f"Weekly summary: {weekly_data['total_sales']} UZS from {weekly_data['transaction_count']} transactions."
