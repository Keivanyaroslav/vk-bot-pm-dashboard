"""Обработчики команд VK-бота: /start, /new, /status, /dashboard, /link, /my.

Регистрируются через функцию register(bot) в bot/main.py.
"""

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from vkbottle import Bot
from vkbottle.bot import Message

from bot.config import DEVELOPER_IDS, DEVELOPERS

# Ссылка на экземпляр бота (устанавливается в register()), нужен для state_dispenser
_bot: Bot | None = None
from bot.keyboard import (
    get_assignee_keyboard,
    issue_type_keyboard,
    main_keyboard,
    priority_keyboard,
)
from bot.states import RequestStates
from bot.storage import (
    add_request,
    get_requests_by_author,
    get_requests_by_assignee,
    load_requests,
    save_requests,
    update_request_assignee,
    update_request_status,
)
from dashboard.metrics import (
    STATUS_LABELS,
    average_lead_time,
    count_by_status,
    csv_average_cycle_time,
    csv_average_lead_time,
    csv_total_commits,
    load_dev_metrics,
    total_count,
    wip_count,
)

logger = logging.getLogger(__name__)

# Хранилище одноразовых токенов для /link: token -> {expires_at: datetime}
_LINK_TOKENS: dict[str, dict[str, Any]] = {}

# Идентификаторы типов запросов, соответствующие кнопкам клавиатуры
ISSUE_TYPES = ("Баг", "Доработка", "Задача")
PRIORITIES = ("Низкий", "Средний", "Высокий", "Критический")
STATUSES = ("new", "in_progress", "review", "done")
STATUS_LABELS_RU = {
    "new": "Новый",
    "in_progress": "В работе",
    "review": "На проверке",
    "done": "Готово",
}


def _user_id(message: Message) -> int | None:
    """Возвращает ID пользователя (from_id, иначе peer_id)."""

    return message.from_id or message.peer_id


def _is_developer(user_id: int | None) -> bool:
    """Проверяет, является ли пользователь разработчиком (из DEVELOPER_IDS)."""

    return user_id is not None and user_id in DEVELOPER_IDS


async def cmd_start(message: Message) -> None:
    """Приветствие + главная клавиатура."""

    logger.info("Команда /start от пользователя %s", _user_id(message))
    try:
        await message.answer(
            "Привет! Я бот для приёма запросов на изменение ПО (SDLC).\n"
            "Выберите действие на клавиатуре ниже.",
            keyboard=main_keyboard(),
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Ошибка в /start: %s", exc)
        await message.answer("Произошла ошибка при обработке команды /start.")


async def cmd_new(message: Message) -> None:
    """Начало FSM-диалога создания запроса (шаг 1: тип запроса)."""

    logger.info("Команда /new от пользователя %s", _user_id(message))
    try:
        if _bot is None:
            await message.answer("Ошибка внутреннего состояния бота.")
            return
        await _bot.state_dispenser.set(
            message.peer_id, RequestStates.WAITING_ISSUE_TYPE
        )
        await message.answer(
            "Шаг 1 из 3. Выберите тип запроса:",
            keyboard=issue_type_keyboard(),
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Ошибка в /new: %s", exc)
        await message.answer("Произошла ошибка при запуске создания запроса.")


async def cmd_status(message: Message) -> None:
    """Обновление статуса заявки (только для разработчиков)."""

    user_id = _user_id(message)
    logger.info("Команда /status от пользователя %s", user_id)
    try:
        if not _is_developer(user_id):
            await message.answer(
                "Эта команда доступна только разработчикам (DEVELOPER_IDS)."
            )
            return

        parts = (message.text or "").split()
        if len(parts) != 3:
            await message.answer(
                "Использование: /status <id> <status>\n"
                f"Допустимые статусы: {', '.join(STATUSES)}"
            )
            return

        _, request_id, status = parts
        status = status.lower()
        if status not in STATUSES:
            await message.answer(
                f"Недопустимый статус: {status}\n"
                f"Допустимые: {', '.join(STATUSES)}"
            )
            return

        if update_request_status(request_id, status):
            await message.answer(
                f"Статус заявки {request_id} изменён на «{STATUS_LABELS_RU[status]}»."
            )
        else:
            await message.answer(f"Заявка с id {request_id} не найдена.")
    except Exception as exc:  # noqa: BLE001
        logger.error("Ошибка в /status: %s", exc)
        await message.answer("Произошла ошибка при обновлении статуса заявки.")


async def cmd_assign(message: Message) -> None:
    """Назначить исполнителя на заявку (только для разработчиков).

    Использование:
      /assign <id> <vk_id> — назначить напрямую по vk_id
      /assign <id>         — выбрать исполнителя из списка кнопок
    """

    user_id = _user_id(message)
    logger.info("Команда /assign от пользователя %s", user_id)
    try:
        if not _is_developer(user_id):
            await message.answer(
                "Эта команда доступна только разработчикам (DEVELOPER_IDS)."
            )
            return

        parts = (message.text or "").split()
        if len(parts) == 2:
            # Только id заявки — предлагаем выбрать исполнителя из списка
            _, request_id = parts
            if _bot is None:
                await message.answer("Ошибка внутреннего состояния бота.")
                return
            await _bot.state_dispenser.set(
                message.peer_id,
                RequestStates.WAITING_ASSIGNEE,
                request_id=request_id,
            )
            await message.answer(
                f"Выберите исполнителя для заявки {request_id}:",
                keyboard=get_assignee_keyboard(DEVELOPERS),
            )
            return

        if len(parts) != 3:
            await message.answer(
                "Использование: /assign <id> <vk_id>\n"
                "Или: /assign <id> — для выбора исполнителя из списка."
            )
            return

        _, request_id, assignee_id_str = parts
        try:
            assignee_id = int(assignee_id_str)
        except ValueError:
            await message.answer(f"Некорректный vk_id: {assignee_id_str}")
            return

        if update_request_assignee(request_id, assignee_id):
            dev_name = DEVELOPERS.get(str(assignee_id), f"id={assignee_id}")
            await message.answer(
                f"Исполнитель заявки {request_id} назначен: {dev_name} (id={assignee_id})."
            )
        else:
            await message.answer(f"Заявка с id {request_id} не найдена.")
    except Exception as exc:  # noqa: BLE001
        logger.error("Ошибка в /assign: %s", exc)
        await message.answer("Произошла ошибка при назначении исполнителя.")


async def _process_assignee(message: Message) -> None:
    """FSM-шаг: выбран исполнитель из списка кнопок."""

    if _bot is None:
        await message.answer("Ошибка внутреннего состояния бота.")
        return

    selected_name = (message.text or "").strip()
    # Ищем vk_id по имени разработчика
    assignee_id_str = None
    for vid, name in DEVELOPERS.items():
        if name == selected_name:
            assignee_id_str = vid
            break

    if assignee_id_str is None:
        await message.answer(
            "Пожалуйста, выберите исполнителя из списка кнопок."
        )
        return

    # Получаем id заявки из состояния FSM
    state = await _bot.state_dispenser.get(message.peer_id)
    payload = state.payload or {}
    request_id = payload.get("request_id")
    if not request_id:
        await message.answer("Не найден id заявки в состоянии. Попробуйте /assign снова.")
        await _bot.state_dispenser.delete(message.peer_id)
        return

    assignee_id = int(assignee_id_str)
    if update_request_assignee(request_id, assignee_id):
        await _bot.state_dispenser.delete(message.peer_id)
        await message.answer(
            f"Исполнитель заявки {request_id} назначен: {selected_name} (id={assignee_id}).",
            keyboard=main_keyboard(),
        )
    else:
        await message.answer(f"Заявка с id {request_id} не найдена.")
        await _bot.state_dispenser.delete(message.peer_id)


async def cmd_dashboard(message: Message) -> None:
    """Текстовая сводка по метрикам из data/requests.json и data/dev_metrics.csv."""

    logger.info("Команда /dashboard от пользователя %s", _user_id(message))
    try:
        requests = load_requests()
        counts = count_by_status(requests)
        total = total_count(requests)
        avg_lt = average_lead_time(requests)
        wip = wip_count(requests)

        # Метрики из dev_metrics.csv (общий источник данных с веб-дашбордом)
        df = load_dev_metrics()
        csv_avg_lt = csv_average_lead_time(df)
        csv_avg_ct = csv_average_cycle_time(df)
        csv_commits = csv_total_commits(df)

        # Заявки с назначенным исполнителем
        assigned_count = sum(1 for req in requests if req.get("assignee") is not None)

        text = (
            "📊 Дашборд запросов\n"
            f"Всего: {total}\n"
            f"{STATUS_LABELS['new']}: {counts['new']}\n"
            f"{STATUS_LABELS['in_progress']}: {counts['in_progress']}\n"
            f"{STATUS_LABELS['review']}: {counts['review']}\n"
            f"{STATUS_LABELS['done']}: {counts['done']}\n"
            f"👤 Назначено исполнителей: {assigned_count}\n"
            f"⏱ Средний Lead Time (заявки): {avg_lt} дн.\n"
            f"📦 WIP: {wip}\n"
            f"⏱ Средний Lead Time (CSV): {csv_avg_lt} дн.\n"
            f"⏱ Средний Cycle Time (CSV): {csv_avg_ct} дн.\n"
            f"💼 Всего коммитов (CSV): {csv_commits}"
        )
        await message.answer(text)
    except Exception as exc:  # noqa: BLE001
        logger.error("Ошибка в /dashboard: %s", exc)
        await message.answer("Произошла ошибка при формировании сводки дашборда.")


async def cmd_link(message: Message) -> None:
    """Одноразовая ссылка на веб-дашборд с токеном TTL 15 минут."""

    logger.info("Команда /link от пользователя %s", _user_id(message))
    try:
        # Генерируем одноразовый токен
        token = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
        _LINK_TOKENS[token] = {"expires_at": expires_at, "used": False}

        link = f"http://127.0.0.1:8050/?token={token}"

        # Проверяем доступность дашборда (graceful degradation)
        dashboard_available = _is_dashboard_available()
        if dashboard_available:
            await message.answer(
                f"Одноразовая ссылка на дашборд (действительна 15 мин):\n{link}"
            )
        else:
            await message.answer(
                "⚠️ Веб-дашборд в данный момент недоступен (не запущен на 127.0.0.1:8050).\n"
                f"Ссылка всё равно сформирована (одноразовая, 15 мин):\n{link}"
            )
    except Exception as exc:  # noqa: BLE001
        logger.error("Ошибка в /link: %s", exc)
        await message.answer("Произошла ошибка при генерации ссылки на дашборд.")


def _is_dashboard_available() -> bool:
    """Проверяет, доступен ли веб-дашборд на http://127.0.0.1:8050.

    Graceful degradation: не выбрасывает исключений, просто возвращает False.
    """

    import urllib.error
    import urllib.request

    try:
        req = urllib.request.Request(
            "http://127.0.0.1:8050/", method="HEAD", timeout=2
        )
        with urllib.request.urlopen(req) as response:
            return response.status < 500
    except Exception:  # noqa: BLE001
        return False


async def cmd_my(message: Message) -> None:
    """Список заявок текущего пользователя."""

    user_id = _user_id(message)
    logger.info("Команда /my от пользователя %s", user_id)
    try:
        requests = get_requests_by_author(user_id)
        if not requests:
            await message.answer("У вас пока нет созданных заявок.")
            return

        lines = ["📋 Ваши заявки:"]
        for req in requests:
            req_id = req.get("id", "—")
            req_type = req.get("type", "—")
            status = req.get("status", "new")
            status_ru = STATUS_LABELS_RU.get(status, status)
            assignee = req.get("assignee")
            assignee_str = f", исполнитель=id={assignee}" if assignee else ", исполнитель не назначен"
            lines.append(f"• id={req_id}, тип={req_type}, статус={status_ru}{assignee_str}")
        await message.answer("\n".join(lines))
    except Exception as exc:  # noqa: BLE001
        logger.error("Ошибка в /my: %s", exc)
        await message.answer("Произошла ошибка при получении списка ваших заявок.")


# ---------------------------------------------------------------------------
# FSM-обработчики диалога создания запроса
# ---------------------------------------------------------------------------


async def _process_issue_type(message: Message) -> None:
    """Шаг 1: сохраняет тип запроса, запрашивает описание."""

    if _bot is None:
        await message.answer("Ошибка внутреннего состояния бота.")
        return

    text = (message.text or "").strip()
    if text not in ISSUE_TYPES:
        await message.answer(
            "Пожалуйста, выберите тип запроса кнопкой: Баг / Доработка / Задача."
        )
        return

    await _bot.state_dispenser.set(
        message.peer_id,
        RequestStates.WAITING_DESCRIPTION,
        issue_type=text,
    )
    await message.answer(
        "Шаг 2 из 3. Введите описание запроса (минимум 10 символов):"
    )


async def _process_description(message: Message) -> None:
    """Шаг 2: валидирует описание, запрашивает приоритет."""

    if _bot is None:
        await message.answer("Ошибка внутреннего состояния бота.")
        return

    text = (message.text or "").strip()
    if len(text) < 10:
        await message.answer(
            "Описание слишком короткое (минимум 10 символов). Пожалуйста, введите ещё раз."
        )
        return

    state = await _bot.state_dispenser.get(message.peer_id)
    payload = state.payload or {}
    await _bot.state_dispenser.set(
        message.peer_id,
        RequestStates.WAITING_PRIORITY,
        issue_type=payload.get("issue_type"),
        description=text,
    )
    await message.answer(
        "Шаг 3 из 3. Выберите приоритет:",
        keyboard=priority_keyboard(),
    )


async def _process_priority(message: Message) -> None:
    """Шаг 3: сохраняет приоритет, создаёт заявку в JSON и завершает FSM."""

    if _bot is None:
        await message.answer("Ошибка внутреннего состояния бота.")
        return

    text = (message.text or "").strip()
    if text not in PRIORITIES:
        await message.answer(
            "Пожалуйста, выберите приоритет кнопкой: Низкий / Средний / Высокий / Критический."
        )
        return

    state = await _bot.state_dispenser.get(message.peer_id)
    payload = state.payload or {}
    issue_type = payload.get("issue_type", "—")
    description = payload.get("description", "—")

    request = {
        "id": str(uuid.uuid4()),
        "author_id": _user_id(message),
        "type": issue_type,
        "description": description,
        "priority": text,
        "status": "new",
        "assignee": None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    add_request(request)

    await _bot.state_dispenser.delete(message.peer_id)

    await message.answer(
        "✅ Запрос успешно создан!\n"
        f"• ID: {request['id']}\n"
        f"• Тип: {issue_type}\n"
        f"• Приоритет: {text}\n"
        f"• Статус: Новый",
        keyboard=main_keyboard(),
    )


def register(bot: Bot) -> None:
    """Регистрирует все обработчики команд и FSM-состояний на экземпляре бота."""

    global _bot
    _bot = bot

    from vkbottle.dispatch.rules.base import CommandRule, StateRule

    # Команды
    bot.on.message(CommandRule("start"))(cmd_start)
    bot.on.message(CommandRule("new"))(cmd_new)
    bot.on.message(CommandRule("status"))(cmd_status)
    bot.on.message(CommandRule("assign"))(cmd_assign)
    bot.on.message(CommandRule("dashboard"))(cmd_dashboard)
    bot.on.message(CommandRule("link"))(cmd_link)
    bot.on.message(CommandRule("my"))(cmd_my)

    # Текстовые кнопки главной клавиатуры (дублируют команды /new, /my, /dashboard)
    bot.on.message(text="Создать запрос")(cmd_new)
    bot.on.message(text="Мои запросы")(cmd_my)
    bot.on.message(text="Дашборд")(cmd_dashboard)

    # FSM-шаги создания запроса и назначения исполнителя
    bot.on.message(StateRule(RequestStates.WAITING_ISSUE_TYPE))(_process_issue_type)
    bot.on.message(StateRule(RequestStates.WAITING_DESCRIPTION))(_process_description)
    bot.on.message(StateRule(RequestStates.WAITING_PRIORITY))(_process_priority)
    bot.on.message(StateRule(RequestStates.WAITING_ASSIGNEE))(_process_assignee)

    logger.info("Все обработчики команд и FSM зарегистрированы.")