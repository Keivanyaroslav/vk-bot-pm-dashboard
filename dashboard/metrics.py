"""Функции расчёта метрик из data/requests.json для текстового дашборда.

Не переписывает dashboard/app.py (веб-дашборд на Dash), а только считает
агрегированные показатели для команды /dashboard бота.
"""

from typing import Any

# Допустимые статусы заявок (как в FSM / статусе)
VALID_STATUSES = ("new", "in_progress", "review", "done")

# человеккочитаемые метки для вывода в сводке
STATUS_LABELS = {
    "new": "🆕 Новых",
    "in_progress": "⚙️ В работе",
    "review": "🔍 На проверке",
    "done": "✅ Готово",
}


def count_by_status(requests: list[dict[str, Any]]) -> dict[str, int]:
    """Возвращает количество заявок по каждому допустимому статусу."""

    result = {status: 0 for status in VALID_STATUSES}
    for req in requests:
        status = req.get("status", "new")
        if status in result:
            result[status] += 1
    return result


def average_lead_time(requests: list[dict[str, Any]]) -> float:
    """Возвращает средний Lead Time в днях (0.0, если данных нет)."""

    times = [
        req.get("lead_time_days")
        for req in requests
        if req.get("lead_time_days") is not None
    ]
    if not times:
        return 0.0
    return round(sum(times) / len(times), 1)


def wip_count(requests: list[dict[str, Any]]) -> int:
    """Возвращает WIP — количество заявок в работе или на проверке."""

    return sum(1 for req in requests if req.get("status") in ("in_progress", "review"))


def total_count(requests: list[dict[str, Any]]) -> int:
    """Возвращает общее количество заявок."""

    return len(requests)