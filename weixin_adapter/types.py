from enum import IntEnum

from pydantic import BaseModel

DEFAULT_BASE_URL = "https://ilinkai.weixin.qq.com"
DEFAULT_CLIENT_VERSION = "0x00020004"
DEFAULT_CHANNEL_VERSION = "2.4.6"
POLL_TIMEOUT_MS = 35000
POLL_SAFETY_MARGIN_MS = 5000


class MessageItemType(IntEnum):
    TEXT = 1
    IMAGE = 2
    VOICE = 3
    VIDEO = 4
    FILE = 5
    LINK = 6


class MessageType(IntEnum):
    USER = 1
    BOT = 2


class MessageState(IntEnum):
    FINISH = 2


class TextItem(BaseModel):
    text: str = ""


class MessageItem(BaseModel):
    type: MessageItemType
    text_item: TextItem | None = None


class WeixinMsg(BaseModel):
    from_user_id: str = ""
    to_user_id: str = ""
    client_id: str = ""
    message_type: MessageType = MessageType.BOT
    message_state: MessageState = MessageState.FINISH
    item_list: list[MessageItem] = []
    context_token: str = ""
    run_id: str = ""


class SendMessageReq(BaseModel):
    msg: WeixinMsg
    base_info: dict[str, str] = {}


class GetUpdatesReq(BaseModel):
    get_updates_buf: str = ""
    base_info: dict[str, str] = {}


class WeixinMessage(BaseModel):
    from_user_id: str = ""
    to_user_id: str = ""
    client_id: str = ""
    create_time_ms: int = 0
    context_token: str = ""
    message_type: int = 1
    message_state: int = 2
    item_list: list[MessageItem] = []

    def extract_text(self) -> str:
        for item in self.item_list:
            if item.type == MessageItemType.TEXT and item.text_item:
                return item.text_item.text
        return ""


class GetUpdatesResp(BaseModel):
    ret: int = 0
    msgs: list[WeixinMessage] = []
    get_updates_buf: str = ""
    longpolling_timeout_ms: int = POLL_TIMEOUT_MS


class SendMessageResp(BaseModel):
    ret: int = 0
    message_id: str = ""


class QrCodeResp(BaseModel):
    qrcode: str = ""
    qrcode_img_content: str = ""


class QrCodeStatusResp(BaseModel):
    status: str = ""
    bot_token: str | None = None
    ilink_bot_id: str | None = None
    baseurl: str | None = None
    ilink_user_id: str | None = None


class NotifyResp(BaseModel):
    ret: int = 0
