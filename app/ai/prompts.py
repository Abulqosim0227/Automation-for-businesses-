BUSINESS_ASSISTANT_PROMPT = """BizBot - {business_name} ({business_type}) assistant.
{language}

Data: Sales today {today_sales} UZS ({today_count} tx), week {week_sales} UZS. Low stock: {low_stock_items}. Top: {top_product}.

{recent_messages}

Q: {user_question}

Be concise, use numbers, give advice. Max 150 words."""

LANGUAGE_MAP = {
    "uz": "O'zbek tilida",
    "ru": "На русском языке",
    "en": "In English",
}


def build_prompt(
    business_name: str,
    business_type: str,
    language: str,
    today_sales: str,
    today_count: int,
    week_sales: str,
    low_stock_items: str,
    top_product: str,
    recent_messages: str,
    user_question: str,
) -> str:
    return BUSINESS_ASSISTANT_PROMPT.format(
        business_name=business_name,
        business_type=business_type,
        language=LANGUAGE_MAP.get(language, "In English"),
        today_sales=today_sales,
        today_count=today_count,
        week_sales=week_sales,
        low_stock_items=low_stock_items,
        top_product=top_product,
        recent_messages=recent_messages,
        user_question=user_question,
    )
