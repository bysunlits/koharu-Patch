import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CONFIG_PATH = Path("data/config.json")
DEFAULT_USERS_PATH = Path("data/users.json")

logger = logging.getLogger(__name__)

PENDING_KEY = "__pending__"


@dataclass
class HrmConfig:
    base_url: str = "http://172.22.236.90"
    account: str = ""
    user_name: str = ""
    user_role: str = "user"


@dataclass
class WeixinConfig:
    token: str = ""
    base_url: str = ""
    bot_user_id: str = ""


@dataclass
class Config:
    weixin: WeixinConfig = field(default_factory=WeixinConfig)
    hrm_base_url: str = "http://172.22.236.90"


def _hrm_base_url() -> str:
    return os.getenv("HRM_BASE_URL", "http://172.22.236.90")


def _ensure_data_dir() -> None:
    DEFAULT_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> Config:
    _ensure_data_dir()
    if not path.exists():
        return Config(hrm_base_url=_hrm_base_url())

    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    wx_raw = raw.get("weixin", {})
    return Config(
        weixin=WeixinConfig(
            token=wx_raw.get("token", ""),
            base_url=wx_raw.get("base_url", ""),
            bot_user_id=wx_raw.get("bot_user_id", ""),
        ),
        hrm_base_url=raw.get("hrm_base_url") or _hrm_base_url(),
    )


def save_config(config: Config, path: Path = DEFAULT_CONFIG_PATH) -> None:
    _ensure_data_dir()
    raw = {
        "weixin": {
            "token": config.weixin.token,
            "base_url": config.weixin.base_url,
            "bot_user_id": config.weixin.bot_user_id,
        },
        "hrm_base_url": config.hrm_base_url,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=2)
    logger.debug("config saved to %s", path.resolve())


def load_users(path: Path = DEFAULT_USERS_PATH) -> dict[str, HrmConfig]:
    _ensure_data_dir()
    if not path.exists():
        return {}

    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    users: dict[str, HrmConfig] = {}
    for uid, data in raw.items():
        users[uid] = HrmConfig(
            base_url=data.get("base_url", "http://172.22.236.90"),
            account=data.get("account", ""),
            user_name=data.get("user_name", ""),
            user_role=data.get("user_role", "user"),
        )
    return users


def save_users(users: dict[str, HrmConfig], path: Path = DEFAULT_USERS_PATH) -> None:
    _ensure_data_dir()
    raw: dict[str, dict] = {}
    for uid, u in users.items():
        raw[uid] = {
            "base_url": u.base_url,
            "account": u.account,
            "user_name": u.user_name,
            "user_role": u.user_role,
        }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, indent=2)
    logger.debug("users saved to %s, count=%d", path.resolve(), len(users))


def add_user(
    users: dict[str, HrmConfig],
    user_id: str,
    account: str,
    user_name: str,
    user_role: str = "user",
    base_url: str = "http://172.22.236.90",
) -> None:
    users[user_id] = HrmConfig(
        base_url=base_url,
        account=account,
        user_name=user_name,
        user_role=user_role,
    )
    save_users(users)


def try_bind_pending(users: dict[str, HrmConfig], user_id: str) -> bool:
    if PENDING_KEY not in users:
        return False

    pending = users.pop(PENDING_KEY)
    pending.base_url = pending.base_url or "http://172.22.236.90"
    pending.user_role = pending.user_role or "user"
    users[user_id] = pending
    save_users(users)
    logger.info("bound pending user to %s", user_id)
    return True
