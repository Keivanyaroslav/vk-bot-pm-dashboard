# VK-Bot PM Dashboard

## О продукте
Учебный проект по предметной области «Приём и обработка запросов на изменение ПО (SDLC)».
ВК-бот на freamwork vkbottle принимает заявки (баги, доработки, задачи) через FSM-диалог,
сохраняет их в JSON-хранилище, позволяет обновлять статус (для разработчиков),
выдаёт текстовую сводку по метрикам (Lead Time, WIP, воронка статусов) и одноразовую
ссылку на веб-дашборд Dash.

**Характеристики:**
- Фреймворк: vkbottle (async/await, bot.run_forever())
- Хранилище: JSON-файл `data/requests.json` (без БД)
- FSM: встроенный StateMachine / StatesGroup vkbottle
- Дашборд: существующий Dash-дашборд (не переписывается), graceful degradation
- Конфигурация: `.env` через python-dotenv

**Стек:** Python 3.11+, vkbottle, python-dotenv.

## Быстрый старт
1. Клонируйте репозиторий.
2. Установите зависимости: `pip install -r requirements.txt`
3. Скопируйте `.env.example` в `.env` и заполните реальными значениями (`VK_TOKEN`, `DEVELOPER_IDS`, ...).
4. Запустите бота: `python -m bot`
5. (Опционально) запустите дашборд отдельно: `python dashboard/app.py` — будет доступен на http://127.0.0.1:8050

## Работа с ВК-ботом

| Команда | Описание |
|---------|----------|
| /start | Приветствие и главная клавиатура |
| /new | Создать заявку (FSM: тип → описание → приоритет) |
| /status <id> <status> | Обновить статус заявки (только разработчики) |
| /dashboard | Текстовая сводка по метрикам |
| /link | Одноразовая ссылка на веб-дашборд (TTL 15 мин) |
| /my | Мои заявки |

## Формат requests.json
Массив объектов заявок. Пример:
```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "author_id": 123456789,
    "type": "Баг",
    "description": "...",
    "priority": "Высокий",
    "status": "new",
    "timestamp": "2024-01-01T00:00:00"
  }
]
```

## Структура проекта
```
vk-bot-pm-dashboard/
├── bot/                # исходный код бота
├── dashboard/          # Dash-дашборд (не переписывается)
├── data/               # JSON-хранилище и CSV метрик
├── docs/               # BPMN-диаграмма
├── .env.example        # плейсхолдеры переменных окружения
├── .gitignore
├── requirements.txt
└── README.md
```

## Ссылки и контакты
- Профиль GitHub: https://github.com/Keivanyaroslav
- Репозиторий: https://github.com/Keivanyaroslav/vk-bot-pm-dashboard
