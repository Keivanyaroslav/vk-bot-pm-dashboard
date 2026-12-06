"""Состояния конечного автомата (FSM) для оформления запроса на изменение ПО.

Используется встроенный в vkbottle BaseStateGroup (Enum).
"""

from vkbottle.dispatch import BaseStateGroup


class RequestStates(BaseStateGroup):
    """Группа состояний диалога создания запроса и назначения исполнителя."""

    WAITING_ISSUE_TYPE = "waiting_issue_type"
    WAITING_DESCRIPTION = "waiting_description"
    WAITING_PRIORITY = "waiting_priority"
    WAITING_ASSIGNEE = "waiting_assignee"