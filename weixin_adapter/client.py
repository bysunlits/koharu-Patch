import logging
import uuid

import httpx

from weixin_adapter.headers import build_headers
from weixin_adapter.types import (
    DEFAULT_CHANNEL_VERSION,
    POLL_SAFETY_MARGIN_MS,
    POLL_TIMEOUT_MS,
    GetUpdatesReq,
    GetUpdatesResp,
    MessageItem,
    MessageItemType,
    MessageState,
    MessageType,
    NotifyResp,
    SendMessageReq,
    SendMessageResp,
    TextItem,
    WeixinMsg,
)

logger = logging.getLogger(__name__)


class WeixinClient:
    def __init__(self, base_url: str, token: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._token = token

    def _build_headers(self) -> dict[str, str]:
        return build_headers(self._token)

    def _gen_client_id(self) -> str:
        return f"corn_script_{uuid.uuid4().hex[:12]}"

    def _build_base_info(self) -> dict[str, str]:
        return {
            "channel_version": DEFAULT_CHANNEL_VERSION,
            "bot_agent": "CornScript",
        }

    async def send_text_message(
        self, to_user_id: str, text: str, context_token: str = ""
    ) -> str:
        msg = WeixinMsg(
            from_user_id="",
            to_user_id=to_user_id,
            client_id=self._gen_client_id(),
            message_type=MessageType.BOT,
            message_state=MessageState.FINISH,
            item_list=[
                MessageItem(type=MessageItemType.TEXT, text_item=TextItem(text=text))
            ],
            context_token=context_token,
        )
        req = SendMessageReq(msg=msg, base_info=self._build_base_info())

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self._base_url}/ilink/bot/sendmessage",
                json=req.model_dump(exclude_none=True),
                headers=self._build_headers(),
            )
            resp.raise_for_status()
            data = SendMessageResp.model_validate(resp.json())
            logger.debug("sendmessage ok, message_id=%s", data.message_id)
            return data.message_id

    async def get_updates(self, cursor: str) -> GetUpdatesResp:
        body = GetUpdatesReq(
            get_updates_buf=cursor,
            base_info=self._build_base_info(),
        )
        timeout = (POLL_TIMEOUT_MS + POLL_SAFETY_MARGIN_MS) / 1000

        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                f"{self._base_url}/ilink/bot/getupdates",
                json=body.model_dump(exclude_none=True),
                headers=self._build_headers(),
            )
            resp.raise_for_status()
            return GetUpdatesResp.model_validate(resp.json())

    async def notify_start(self) -> None:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self._base_url}/ilink/bot/msg/notifystart",
                json={},
                headers=self._build_headers(),
            )
            resp.raise_for_status()
            data = NotifyResp.model_validate(resp.json())
            logger.debug("notifystart ok, ret=%d", data.ret)

    async def notify_stop(self) -> None:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self._base_url}/ilink/bot/msg/notifystop",
                json={},
                headers=self._build_headers(),
            )
            resp.raise_for_status()
            data = NotifyResp.model_validate(resp.json())
            logger.debug("notifystop ok, ret=%d", data.ret)
