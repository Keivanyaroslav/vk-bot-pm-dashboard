"""Хранение заявок в JSON-файле data/requests.json (без базы данных)."""

import json
from pathlib import Path
from typing import Any

REQUESTS_PATH = Path(__file__).resolve().parents[1] / "data" / "requests.json"


def load_requests() -> list[dict[str, Any]]:
    """Читает список заявок из JSON. Возвращает [] при отсутствии/ошибке файла."""

    try:
        with REQUESTS_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if isinstance(data, list):
            return data
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return []


def save_requests(requests: list[dict[str, Any]]) -> None:
    """Записывает список заявок в JSON-файл."""

    REQUESTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REQUESTS_PATH.open("w", encoding="utf-8") as file:
        json.dump(requests, file, ensure_ascii=False, indent=2)


def add_request(request: dict[str, Any]) -> None:
    """Добавляет новую заявку в хранилище и сохраняет файл."""

    requests = load_requests()
    requests.append(request)
    save_requests(requests)


def update_request_status(request_id: str, status: str) -> bool:
    """Обновляет статус заявки по id. Возвращает True, если заявка найдена."""

    requests = load_requests()
    for req in requests:
        if req.get("id") == request_id:
            req["status"] = status
            save_requests(requests)
            return True
    return False


def get_requests_by_author(author_id: int) -> list[dict[str, Any]]:
    """Возвращает список заявок указанного пользователя (по author_id)."""

    requests = load_requests()
    return [req for req in requests if req.get("author_id") == author_id]


def update_request_assignee(request_id: str, assignee_id: int) -> bool:
    """Назначает исполнителя (assignee) на заявку по id.

    Возвращает True, если заявка найдена и обновлена, иначе False.
    """

    requests = load_requests()
    for req in requests:
        if req.get("id") == request_id:
            req["assignee"] = assignee_id
            save_requests(requests)
            return True
    return False


def get_requests_by_assignee(assignee_id: int) -> list[dict[str, Any]]:
    """Возвращает список заявок, назначенных на пользователя (по assignee)."""

    requests = load_requests()
    return [req for req in requests if req.get("assignee") == assignee_id]