import asyncio
import logging
import pathlib
from dataclasses import dataclass

import httpx
import qrcode

from weixin_adapter.types import (
    DEFAULT_BASE_URL,
    QrCodeResp,
    QrCodeStatusResp,
)

logger = logging.getLogger(__name__)

QR_POLL_INTERVAL = 2.0
QR_POLL_TIMEOUT = 120.0


@dataclass
class QrLoginResult:
    token: str
    bot_user_id: str
    base_url: str


async def _fetch_qr_code() -> QrCodeResp:
    url = f"{DEFAULT_BASE_URL}/ilink/bot/get_bot_qrcode?bot_type=3"
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
        resp = await client.post(
            url,
            json={"local_token_list": []},
            headers={"Content-Type": "application/json"},
        )
        resp.raise_for_status()
        return QrCodeResp.model_validate(resp.json())


async def _poll_qr_status(
    qrcode: str, timeout: float = QR_POLL_TIMEOUT
) -> QrCodeStatusResp | None:
    url = f"{DEFAULT_BASE_URL}/ilink/bot/get_qrcode_status"
    deadline = asyncio.get_event_loop().time() + timeout

    while True:
        remaining = deadline - asyncio.get_event_loop().time()
        if remaining <= 0:
            logger.error("QR login timed out")
            return None

        poll_timeout = max(remaining, 5.0)
        async with httpx.AsyncClient(timeout=httpx.Timeout(poll_timeout)) as client:
            resp = await client.get(url, params={"qrcode": qrcode})
            resp.raise_for_status()
            data = QrCodeStatusResp.model_validate(resp.json())

        status = data.status.lower()
        if status == "confirmed":
            return data
        if status in ("expired", "canceled", "rejected"):
            logger.error("QR login failed, status=%s", status)
            return None

        logger.info("QR status: %s, waiting...", status)
        await asyncio.sleep(QR_POLL_INTERVAL)


async def qr_login(
    qr_output_path: pathlib.Path = pathlib.Path("data/qr.png"),
) -> QrLoginResult:
    logger.info("fetching QR code URL...")
    qr_data = await _fetch_qr_code()

    qr_url = qr_data.qrcode_img_content
    logger.info("QR URL: %s", qr_url)

    qr = qrcode.QRCode()
    qr.add_data(qr_url)
    qr.make()

    print()
    qr.print_ascii()
    print()
    print(f"If the QR code is not visible, open this link: {qr_url}")

    qr_output_path.parent.mkdir(parents=True, exist_ok=True)
    img = qr.make_image()
    img.save(qr_output_path)
    print(f"QR image saved to: {qr_output_path.resolve()}")

    logger.info("waiting for scan...")
    result = await _poll_qr_status(qr_data.qrcode)
    if not result:
        raise RuntimeError("QR login failed")

    token = result.bot_token
    base_url = result.baseurl or DEFAULT_BASE_URL
    bot_user_id = result.ilink_bot_id or ""

    if not token:
        raise RuntimeError("No token returned from QR login")

    logger.info("login success, bot_user_id=%s", bot_user_id)
    return QrLoginResult(token=token, bot_user_id=bot_user_id, base_url=base_url)
