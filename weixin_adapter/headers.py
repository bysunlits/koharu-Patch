import base64
import random
import struct

from weixin_adapter.types import DEFAULT_CLIENT_VERSION


def _rand_uint32() -> int:
    return random.randint(0, 0xFFFFFFFF)


def generate_x_wechat_uin() -> str:
    uin = _rand_uint32()
    buf = struct.pack(">I", uin)
    return base64.b64encode(buf).decode()


def build_headers(token: str) -> dict[str, str]:
    return {
        "Content-Type": "application/json",
        "AuthorizationType": "ilink_bot_token",
        "Authorization": f"Bearer {token}",
        "X-WECHAT-UIN": generate_x_wechat_uin(),
        "iLink-App-Id": "bot",
        "iLink-App-ClientVersion": DEFAULT_CLIENT_VERSION,
    }
