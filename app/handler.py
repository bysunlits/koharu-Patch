import logging

from app.config import Config, HrmConfig, add_user, try_bind_pending
from app.services import submit_report
from app.user_state import (
    cancel_daily,
    cancel_register,
    collect_report,
    feed_register,
    feed_text,
    is_in_daily,
    is_in_register,
    start_daily,
    start_register,
)
from weixin_adapter.client import WeixinClient
from weixin_adapter.types import WeixinMessage

logger = logging.getLogger(__name__)


class HandlerContext:
    def __init__(
        self,
        client: WeixinClient,
        config: Config,
        users: dict[str, HrmConfig],
    ) -> None:
        self.client = client
        self.config = config
        self.users = users


async def handle_message(msg: WeixinMessage, ctx: HandlerContext) -> None:
    text = msg.extract_text().strip()
    user_id = msg.from_user_id

    if not user_id:
        logger.debug("message has no from_user_id, skipping")
        return

    if not text:
        logger.debug("empty text message, skipping")
        return

    logger.info("received message from %s: %s", user_id, text)

    try_bind_pending(ctx.users, user_id)

    if is_in_register(user_id):
        await _handle_register_input(ctx, user_id, text)
        return

    if is_in_daily(user_id):
        await _handle_daily_input(ctx, user_id, text)
        return

    if text.startswith("/"):
        await _handle_command(ctx, user_id, text)
        return

    await ctx.client.send_text_message(user_id, "服务活着喵~")


async def _handle_command(ctx: HandlerContext, user_id: str, text: str) -> None:
    parts = text.split()
    cmd = parts[0].lower()

    if cmd == "/daily":
        await _cmd_daily(ctx, user_id)
    elif cmd == "/register":
        await _cmd_register(ctx, user_id)
    elif cmd in ("/cancel", "/q"):
        await _cmd_cancel(ctx, user_id)
    else:
        await ctx.client.send_text_message(
            user_id, "未知命令。可用命令: /daily, /register, /cancel"
        )


async def _cmd_daily(ctx: HandlerContext, user_id: str) -> None:
    if user_id not in ctx.users:
        await ctx.client.send_text_message(user_id, "请先注册。发送 /register 开始注册")
        return

    start_daily(user_id)
    await ctx.client.send_text_message(user_id, "请输入今日工作内容：")


async def _cmd_register(ctx: HandlerContext, user_id: str) -> None:
    if user_id in ctx.users:
        await ctx.client.send_text_message(
            user_id,
            f"您已注册：{ctx.users[user_id].account} {ctx.users[user_id].user_name}",
        )
        return

    start_register(user_id)
    await ctx.client.send_text_message(user_id, "请输入您的账号：")


async def _cmd_cancel(ctx: HandlerContext, user_id: str) -> None:
    if is_in_daily(user_id):
        cancel_daily(user_id)
        await ctx.client.send_text_message(user_id, "已取消日报填报")
        return
    if is_in_register(user_id):
        cancel_register(user_id)
        await ctx.client.send_text_message(user_id, "已取消注册")
        return
    await ctx.client.send_text_message(user_id, "当前没有进行中的操作")


async def _handle_register_input(
    ctx: HandlerContext,
    user_id: str,
    text: str,
) -> None:
    if text.startswith("/"):
        cancel_register(user_id)
        await _handle_command(ctx, user_id, text)
        return

    done, prompt, info = feed_register(user_id, text)

    if prompt:
        await ctx.client.send_text_message(user_id, prompt)
        return

    if done and info:
        account, name = info
        base_url = ctx.config.hrm_base_url
        add_user(ctx.users, user_id, account, name, base_url=base_url)
        await ctx.client.send_text_message(user_id, f"注册成功：{account} {name}")


async def _handle_daily_input(
    ctx: HandlerContext,
    user_id: str,
    text: str,
) -> None:
    if text.startswith("/"):
        await _handle_command(ctx, user_id, text)
        return

    done, prompt = feed_text(user_id, text)

    if prompt:
        await ctx.client.send_text_message(user_id, prompt)
        return

    if done:
        content = collect_report(user_id)
        if not content:
            await ctx.client.send_text_message(user_id, "日报内容为空")
            return

        work, problems, plan = content
        hrm = ctx.users.get(user_id)
        if not hrm:
            await ctx.client.send_text_message(user_id, "未找到用户信息，请先注册")
            return

        try:
            result = await submit_report(hrm, work, problems, plan)
            msg = result.get("msg", "") or str(result)
            code = result.get("code", "")
            if code:
                await ctx.client.send_text_message(
                    user_id, f"日报提交结果: code={code}, msg={msg}"
                )
            else:
                await ctx.client.send_text_message(user_id, f"日报提交结果: {msg}")
        except Exception as e:
            logger.error("report submit failed: %s", e)
            await ctx.client.send_text_message(user_id, f"日报提交失败: {e}")
