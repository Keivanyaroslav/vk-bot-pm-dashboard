"""Клавиатуры VK-бота (разметка кнопок через vkbottle.Keyboard)."""

from vkbottle import Keyboard, KeyboardButtonColor, Text


def main_keyboard() -> Keyboard:
    """Главная клавиатура: «Создать запрос», «Мои запросы», «Дашборд»."""

    keyboard = Keyboard(one_time=False, inline=False)
    keyboard.add(Text("Создать запрос"), color=KeyboardButtonColor.POSITIVE)
    keyboard.row()
    keyboard.add(Text("Мои запросы"), color=KeyboardButtonColor.PRIMARY)
    keyboard.add(Text("Дашборд"), color=KeyboardButtonColor.PRIMARY)
    return keyboard


def issue_type_keyboard() -> Keyboard:
    """Клавиатура выбора типа запроса: Баг / Доработка / Задача."""

    keyboard = Keyboard(one_time=True, inline=False)
    keyboard.add(Text("Баг"), color=KeyboardButtonColor.PRIMARY)
    keyboard.add(Text("Доработка"), color=KeyboardButtonColor.PRIMARY)
    keyboard.row()
    keyboard.add(Text("Задача"), color=KeyboardButtonColor.PRIMARY)
    return keyboard


def priority_keyboard() -> Keyboard:
    """Клавиатура выбора приоритета: Низкий / Средний / Высокий / Критический."""

    keyboard = Keyboard(one_time=True, inline=False)
    keyboard.add(Text("Низкий"), color=KeyboardButtonColor.PRIMARY)
    keyboard.add(Text("Средний"), color=KeyboardButtonColor.PRIMARY)
    keyboard.row()
    keyboard.add(Text("Высокий"), color=KeyboardButtonColor.PRIMARY)
    keyboard.add(Text("Критический"), color=KeyboardButtonColor.NEGATIVE)
    return keyboard


def get_assignee_keyboard(developers: dict[str, str]) -> Keyboard:
    """Клавиатура выбора исполнителя из списка разработчиков."""

    keyboard = Keyboard(one_time=True, inline=False)
    names = list(developers.values())
    for i, name in enumerate(names):
        keyboard.add(Text(name), color=KeyboardButtonColor.PRIMARY)
        if i % 2 == 1:
            keyboard.row()
    return keyboard