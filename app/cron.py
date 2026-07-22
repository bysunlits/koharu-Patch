import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import PENDING_KEY, HrmConfig
from app.services import check_in, check_out
from weixin_adapter.client import WeixinClient

logger = logging.getLogger(__name__)


class CronApp:
    def __init__(self, client: WeixinClient, users: dict[str, HrmConfig]) -> None:
        self._client = client
        self._users = users
        self._scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")

    def start(self) -> None:
        self._scheduler.add_job(
            self._run_for_all(self._do_checkin, "checkin"),
            "cron",
            hour=9,
            minute=30,
            id="checkin",
            replace_existing=True,
        )
        self._scheduler.add_job(
            self._run_for_all(self._remind_report, "report_reminder_18"),
            "cron",
            hour=18,
            minute=0,
            id="report_reminder_18",
            replace_existing=True,
        )
        self._scheduler.add_job(
            self._run_for_all(self._do_checkout, "checkout"),
            "cron",
            hour=20,
            minute=0,
            id="checkout",
            replace_existing=True,
        )
        self._scheduler.add_job(
            self._run_for_all(self._remind_report, "report_reminder_21"),
            "cron",
            hour=21,
            minute=0,
            id="report_reminder_21",
            replace_existing=True,
        )
        self._scheduler.start()
        logger.info("cron scheduler started (Asia/Shanghai)")

    def stop(self) -> None:
        self._scheduler.shutdown(wait=False)

    def _run_for_all(self, fn, label: str):
        async def wrapper() -> None:
            for user_id, hrm in list(self._users.items()):
                if user_id == PENDING_KEY:
                    continue
                try:
                    await fn(user_id, hrm)
                except Exception as e:
                    logger.error("%s failed for %s: %s", label, user_id, e)

        return wrapper

    async def _do_checkin(self, user_id: str, hrm: HrmConfig) -> None:
        result = await check_in(hrm)
        text = _format_result(f"[{hrm.account}] checkin", result)
        await self._client.send_text_message(user_id, text)

    async def _do_checkout(self, user_id: str, hrm: HrmConfig) -> None:
        result = await check_out(hrm)
        text = _format_result(f"[{hrm.account}] checkout", result)
        await self._client.send_text_message(user_id, text)

    async def _remind_report(self, user_id: str, _hrm: HrmConfig) -> None:
        await self._client.send_text_message(user_id, "该写日报了")


def _format_result(action: str, result: dict) -> str:
    msg = result.get("msg", "") or str(result)
    code = result.get("code", "")
    if code:
        return f"{action} 结果: code={code}, msg={msg}"
    return f"{action} 结果: {msg}"
