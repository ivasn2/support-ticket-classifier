"""Бизнес-правила расчёта приоритета обращения."""

PRIORITY_RULES = {
    "Баг": {"Негативная": "Критический", "default": "Высокий"},
    "Документация": {"Негативная": "Высокий", "default": "Средний"},
    "Новая функция": {"default": "Низкий"},
}


def calculate_priority(category: str, sentiment: str) -> str:
    """Возвращает приоритет по категории и тональности.

    Неизвестная тональность использует правило default для соответствующей
    категории. Неизвестная категория считается ошибкой конфигурации правил.
    """
    rules = PRIORITY_RULES.get(category)
    if rules is None:
        raise ValueError(f"нет правила для категории: {category!r}")
    return rules.get(sentiment, rules["default"])
