"""Точка входа VK-бота. Запуск: python -m bot.

Настраивает логирование, создаёт экземпляр Bot из vkbottle, регистрирует
обработчики команд и запускает bot.run_forever().

SSL-проверка отключена (SingleAiohttpClient + TCPConnector(verify_ssl=False))
для корректной работы за корпоративными прокси / с самоподписанными сертификатами.
"""

import logging

import aiohttp
from aiohttp import TCPConnector

from bot.config import VK_TOKEN
from bot.handlers import register

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    """Настраивает базовое логирование (INFO для команд, ERROR для исключений)."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def main() -> None:
    """Создаёт бота, регистрирует хендлеры и запускает bot.run_forever()."""

    setup_logging()
    if not VK_TOKEN:
        logger.error("VK_TOKEN не найден в окружении. Бот не может быть запущен.")
        return

    from vkbottle import Bot
    from vkbottle.api import API
    from vkbottle.http.aiohttp import SingleAiohttpClient

    # Отключаем проверку SSL (graceful для корпоративных прокси / самоподписанных сертификатов)
    connector = TCPConnector(verify_ssl=False)
    session = aiohttp.ClientSession(connector=connector)
    http_client = SingleAiohttpClient(session=session)

    api = API(token=VK_TOKEN, http_client=http_client)
    bot = Bot(api=api)
    register(bot)

    logger.info("VK-бот запущен. Ожидание событий...")
    bot.run_forever()


if __name__ == "__main__":
    main()