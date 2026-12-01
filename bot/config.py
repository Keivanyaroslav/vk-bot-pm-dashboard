"""Загрузка конфигурации из .env через python-dotenv.

Все секретные значения берутся исключительно из переменных окружения.
Никаких хардкодов токенов и ID.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Подгружаем .env из корня проекта (если файл существует)
ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=ENV_PATH)

VK_TOKEN: str | None = os.getenv("VK_TOKEN")

DEVELOPER_IDS: list[int] = [
    int(item) for item in (os.getenv("DEVELOPER_IDS") or "").split(",") if item.strip()
]

GITHUB_TOKEN: str | None = os.getenv("GITHUB_TOKEN")
GITHUB_REPO: str | None = os.getenv("GITHUB_REPO")