"""Функции расчёта метрик из data/requests.json и data/dev_metrics.csv.

Не переписывает dashboard/app.py (веб-дашборд на Dash), а только считает
агрегированные показатели для команды /dashboard бота.
"""

from pathlib import Path
from typing import Any

import pandas as pd

# Допустимые статусы заявок (как в FSM / статусе)
VALID_STATUSES = ("new", "in_progress", "review", "done")

# человеккочитаемые метки для вывода в сводке
STATUS_LABELS = {
    "new": "🆕 Новых",
    "in_progress": "⚙️ В работе",
    "review": "🔍 На проверке",
    "done": "✅ Готово",
}

# Путь к CSV с метриками разработки (лабораторная работа №5)
DEV_METRICS_PATH = Path(__file__).resolve().parents[1] / "data" / "dev_metrics.csv"


def count_by_status(requests: list[dict[str, Any]]) -> dict[str, int]:
    """Возвращает количество заявок по каждому допустимому статусу."""

    result = {status: 0 for status in VALID_STATUSES}
    for req in requests:
        status = req.get("status", "new")
        if status in result:
            result[status] += 1
    return result


def average_lead_time(requests: list[dict[str, Any]]) -> float:
    """Возвращает средний Lead Time в днях по заявкам из requests.json (0.0, если данных нет)."""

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


def load_dev_metrics() -> pd.DataFrame:
    """Читает data/dev_metrics.csv в DataFrame.

    Возвращает пустой DataFrame, если файл отсутствует или не удалось прочитать.
    """

    try:
        return pd.read_csv(DEV_METRICS_PATH)
    except Exception:  # noqa: BLE001
        return pd.DataFrame()


def csv_average_lead_time(df: pd.DataFrame | None = None) -> float:
    """Возвращает средний Lead Time (lead_time_days) из dev_metrics.csv."""

    if df is None:
        df = load_dev_metrics()
    if df.empty or "lead_time_days" not in df.columns:
        return 0.0
    return round(float(df["lead_time_days"].mean()), 1)


def csv_total_commits(df: pd.DataFrame | None = None) -> int:
    """Возвращает общее количество коммитов (commits) из dev_metrics.csv."""

    if df is None:
        df = load_dev_metrics()
    if df.empty or "commits" not in df.columns:
        return 0
    return int(df["commits"].sum())


def csv_total_tasks(df: pd.DataFrame | None = None) -> int:
    """Возвращает общее количество задач (строк) из dev_metrics.csv."""

    if df is None:
        df = load_dev_metrics()
    if df.empty:
        return 0
    return len(df)


def csv_total_bugs(df: pd.DataFrame | None = None) -> int:
    """Возвращает общее количество исправленных багов (bugs_fixed) из dev_metrics.csv."""

    if df is None:
        df = load_dev_metrics()
    if df.empty or "bugs_fixed" not in df.columns:
        return 0
    return int(df["bugs_fixed"].sum())


def csv_average_story_points(df: pd.DataFrame | None = None) -> float:
    """Возвращает среднее значение story_points из dev_metrics.csv."""

    if df is None:
        df = load_dev_metrics()
    if df.empty or "story_points" not in df.columns:
        return 0.0
    return round(float(df["story_points"].mean()), 1)