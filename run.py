import asyncio
import logging
import os
import signal

from app.config import (
    DEFAULT_CONFIG_PATH,
    Config,
    load_config,
    load_users,
)
from app.cron import CronApp
from app.handler import HandlerContext, handle_message
from weixin_adapter.client import WeixinClient
from weixin_adapter.longpoll import longpoll_loop

logger = logging.getLogger("run")

_shutdown_event: asyncio.Event | None = None
_cron_app: CronApp | None = None
_config_path_mtime: float = 0


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)


async def _longpoll_task(handler_ctx: HandlerContext) -> None:
    global _shutdown_event
    logger.info("longpoll loop started")
    try:
        async for msg in longpoll_loop(handler_ctx.client):
            if _shutdown_event and _shutdown_event.is_set():
                break
            try:
                await handle_message(msg, handler_ctx)
            except Exception as e:
                logger.error("handle_message error: %s", e)
    except asyncio.CancelledError:
        logger.info("longpoll loop cancelled")
    except Exception as e:
        logger.error("longpoll loop crashed: %s", e)


async def _ensure_login(config: Config) -> WeixinClient:
    client = WeixinClient(
        base_url=config.weixin.base_url,
        token=config.weixin.token,
    )
    await client.notify_start()
    return client


async def _idle_loop() -> tuple[Config, dict] | None:
    """Wait until config.json gains a token (written by cli.py login)."""
    global _shutdown_event, _config_path_mtime

    logger.info("no token found — waiting for CLI to trigger login")
    logger.info("run in another terminal:")
    logger.info("  docker compose exec -it corn uv run python cli.py login")
    logger.info(
        "  docker compose exec -it corn uv run python cli.py register 账号 姓名"
    )

    while True:
        if _shutdown_event and _shutdown_event.is_set():
            return None

        try:
            mtime = os.path.getmtime(DEFAULT_CONFIG_PATH)
        except OSError:
            mtime = 0

        if mtime != _config_path_mtime:
            _config_path_mtime = mtime
            config = load_config()
            if config.weixin.token:
                logger.info("token detected, starting services...")
                users = load_users()
                return config, users

        await asyncio.sleep(3)


async def _run_services(config: Config, users: dict) -> None:
    global _shutdown_event, _cron_app

    client = await _ensure_login(config)

    _cron_app = CronApp(client, users)
    _cron_app.start()

    handler_ctx = HandlerContext(client, config, users)
    poll_task = asyncio.create_task(_longpoll_task(handler_ctx))

    try:
        await poll_task
    except asyncio.CancelledError:
        pass
    finally:
        if _cron_app:
            _cron_app.stop()


async def main() -> None:
    global _shutdown_event, _cron_app, _config_path_mtime

    setup_logging()
    logger.info("corn_script starting...")

    _shutdown_event = asyncio.Event()

    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _shutdown_event.set)
        except NotImplementedError:
            signal.signal(sig, lambda s, f: _shutdown_event.set())

    config = load_config()
    if config.weixin.token:
        _config_path_mtime = os.path.getmtime(DEFAULT_CONFIG_PATH)

    users = load_users()

    if not config.weixin.token:
        result = await _idle_loop()
        if result is None:
            return
        config, users = result

    while True:
        await _run_services(config, users)

        if _shutdown_event.is_set():
            break

        config = load_config()
        users = load_users()

    logger.info("corn_script stopped")


if __name__ == "__main__":
    asyncio.run(main())
