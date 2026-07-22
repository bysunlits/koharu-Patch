from dataclasses import dataclass
from enum import Enum


class DailyStep(Enum):
    IDLE = "idle"
    AWAITING_WORK = "work"
    AWAITING_PROBLEMS = "problems"
    AWAITING_PLAN = "plan"


class RegisterStep(Enum):
    IDLE = "idle"
    AWAITING_ACCOUNT = "account"
    AWAITING_NAME = "name"


@dataclass
class UserSession:
    daily_step: DailyStep = DailyStep.IDLE
    reg_step: RegisterStep = RegisterStep.IDLE
    reg_account: str = ""
    reg_name: str = ""
    work_content: str = ""
    problems: str = ""
    plan: str = ""


_sessions: dict[str, UserSession] = {}


def get_session(user_id: str) -> UserSession:
    if user_id not in _sessions:
        _sessions[user_id] = UserSession()
    return _sessions[user_id]


def start_daily(user_id: str) -> None:
    _sessions[user_id] = UserSession(daily_step=DailyStep.AWAITING_WORK)


def cancel_daily(user_id: str) -> None:
    _sessions[user_id] = UserSession(daily_step=DailyStep.IDLE)


def feed_text(user_id: str, text: str) -> tuple[bool, str | None]:
    """Return (is_finished, reply_text_or_none)."""
    s = get_session(user_id)

    if s.daily_step == DailyStep.AWAITING_WORK:
        s.work_content = text
        s.daily_step = DailyStep.AWAITING_PROBLEMS
        return False, "请输入遇到的问题："

    if s.daily_step == DailyStep.AWAITING_PROBLEMS:
        s.problems = text
        s.daily_step = DailyStep.AWAITING_PLAN
        return False, "请输入明日计划："

    if s.daily_step == DailyStep.AWAITING_PLAN:
        s.plan = text
        s.daily_step = DailyStep.IDLE
        return True, None

    return False, None


def collect_report(user_id: str) -> tuple[str, str, str] | None:
    s = get_session(user_id)
    if not s.work_content and not s.problems and not s.plan:
        return None
    return s.work_content, s.problems, s.plan


def is_in_daily(user_id: str) -> bool:
    return get_session(user_id).daily_step != DailyStep.IDLE


def start_register(user_id: str) -> None:
    s = get_session(user_id)
    s.reg_step = RegisterStep.AWAITING_ACCOUNT


def cancel_register(user_id: str) -> None:
    s = get_session(user_id)
    s.reg_step = RegisterStep.IDLE


def feed_register(user_id: str, text: str) -> tuple[bool, str | None, str | None]:
    s = get_session(user_id)

    if s.reg_step == RegisterStep.AWAITING_ACCOUNT:
        s.reg_account = text.strip()
        s.reg_step = RegisterStep.AWAITING_NAME
        return False, "请输入您的姓名：", None

    if s.reg_step == RegisterStep.AWAITING_NAME:
        s.reg_name = text.strip()
        s.reg_step = RegisterStep.IDLE
        return True, None, (s.reg_account, s.reg_name)

    return False, None, None


def is_in_register(user_id: str) -> bool:
    return get_session(user_id).reg_step != RegisterStep.IDLE
