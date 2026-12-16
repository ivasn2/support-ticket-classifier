"""Проверяет таблицу правил приоритезации и сохраняет Markdown-отчёт."""
from pathlib import Path

try:
    from .prioritization import calculate_priority
    from .priority_test_cases import PRIORITY_TEST_CASES
except ImportError:
    from prioritization import calculate_priority
    from priority_test_cases import PRIORITY_TEST_CASES


BASE_DIR = Path(__file__).resolve().parent
REPORT_PATH = BASE_DIR / "priority_evaluation_report.md"


def main() -> int:
    rows = []
    failed = 0

    for category, sentiment, expected in PRIORITY_TEST_CASES:
        actual = calculate_priority(category, sentiment)
        passed = actual == expected
        failed += not passed
        result = "PASS" if passed else "FAIL"
        rows.append(
            f"| {category} | {sentiment} | {expected} | {actual} | {result} |"
        )

    passed_count = len(PRIORITY_TEST_CASES) - failed
    report = [
        "# Отчёт проверки логики приоритезации",
        "",
        f"Проверено сочетаний: **{len(PRIORITY_TEST_CASES)}**.",
        f"Успешно: **{passed_count}**; ошибок: **{failed}**.",
        "",
        "| Категория | Тональность | Ожидалось | Получено | Результат |",
        "|---|---|---|---|---|",
        *rows,
        "",
        "Правила соответствуют таблице приоритезации в `prod/prioritization.py`.",
    ]
    REPORT_PATH.write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    print(f"\nОтчёт сохранён: {REPORT_PATH}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
