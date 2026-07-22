import asyncio
import logging
from collections.abc import AsyncIterator

import httpx

from weixin_adapter.client import WeixinClient
from weixin_adapter.types import WeixinMessage

logger = logging.getLogger(__name__)

RECONNECT_DELAY = 10.0
MAX_CONSECUTIVE_ERRORS = 5


async def longpoll_loop(
    client: WeixinClient,
    cursor: str = "",
) -> AsyncIterator[WeixinMessage]:
    consecutive_errors = 0

    while True:
        try:
            resp = await client.get_updates(cursor)
            consecutive_errors = 0

            new_cursor = resp.get_updates_buf
            if new_cursor:
                cursor = new_cursor

            for msg in resp.msgs:
                yield msg

        except httpx.TimeoutException:
            logger.debug("getUpdates timed out (normal)")
        except httpx.HTTPStatusError as e:
            consecutive_errors += 1
            logger.warning(
                "getUpdates HTTP %d (consecutive=%d): %s",
                e.response.status_code,
                consecutive_errors,
                e.response.text[:200],
            )
        except Exception as e:
            consecutive_errors += 1
            logger.error(
                "getUpdates error (consecutive=%d): %s",
                consecutive_errors,
                e,
            )

        if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
            logger.error(
                "too many consecutive errors, reconnecting in %ds", RECONNECT_DELAY
            )
            await asyncio.sleep(RECONNECT_DELAY)
            consecutive_errors = 0
