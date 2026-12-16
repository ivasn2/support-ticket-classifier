"""Business rules for calculating ticket priority."""

PRIORITY_RULES = {
    "Баг": {"Негативная": "Critical", "default": "High"},
    "Документация": {"Негативная": "High", "default": "Medium"},
    "Новая функция": {"default": "Low"},
}


def calculate_priority(category: str, sentiment: str) -> str:
    """Return an English priority label based on category and sentiment.

    Unknown sentiment uses the category's default rule. An unknown category
    raises ValueError because it indicates a missing business rule.
    """
    rules = PRIORITY_RULES.get(category)
    if rules is None:
        raise ValueError(f"No priority rule for category: {category!r}")
    return rules.get(sentiment, rules["default"])
