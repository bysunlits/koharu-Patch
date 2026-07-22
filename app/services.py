import json
import logging
from urllib.parse import quote

import httpx

from app.config import HrmConfig

logger = logging.getLogger(__name__)


def _url_encode(s: str) -> str:
    return "".join(quote(c) for c in s)


def _build_check_headers() -> dict[str, str]:
    return {
        "Accept-Language": "zh-CN,zh;q=0.9",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
        "Content-Type": "application/json",
        "Accept": "*/*",
        "Origin": "",
        "Referer": "",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }


def _build_report_headers() -> dict[str, str]:
    return {
        "Accept-Language": "zh-CN,zh;q=0.9",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
        "Accept": "*/*",
        "Origin": "",
        "Referer": "",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }


def _build_cookies(hrm: HrmConfig) -> dict[str, str]:
    return {
        "account": hrm.account,
        "userName": _url_encode(hrm.user_name),
        "userRole": hrm.user_role,
    }


async def check_in(hrm: HrmConfig) -> dict:
    url = f"{hrm.base_url}/api/record/checkIn"
    headers = _build_check_headers()
    headers["Origin"] = hrm.base_url
    headers["Referer"] = f"{hrm.base_url}/dashboard"
    cookies = _build_cookies(hrm)
    data = {"account": hrm.account}

    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, cookies=cookies, json=data)
        resp.raise_for_status()
        logger.info("checkIn [%s]: %s", hrm.account, resp.text[:200])
        try:
            return resp.json()
        except Exception:
            return {"raw": resp.text}


async def check_out(hrm: HrmConfig) -> dict:
    url = f"{hrm.base_url}/api/record/checkOut"
    headers = _build_check_headers()
    headers["Origin"] = hrm.base_url
    headers["Referer"] = f"{hrm.base_url}/dashboard"
    cookies = _build_cookies(hrm)
    data = {"account": hrm.account}

    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, cookies=cookies, json=data)
        resp.raise_for_status()
        logger.info("checkOut [%s]: %s", hrm.account, resp.text[:200])
        try:
            return resp.json()
        except Exception:
            return {"raw": resp.text}


async def submit_report(
    hrm: HrmConfig,
    work_content: str,
    problems: str,
    plan: str,
) -> dict:
    url = f"{hrm.base_url}/api/report/reportSubmit"
    headers = _build_report_headers()
    headers["Origin"] = hrm.base_url
    headers["Referer"] = f"{hrm.base_url}/dashboard"
    cookies = _build_cookies(hrm)

    file_data = {
        "workContent": work_content,
        "problems": problems,
        "plan": plan,
        "account": hrm.account,
    }
    files = {
        "reportJson": (None, json.dumps(file_data, ensure_ascii=False)),
    }

    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, cookies=cookies, files=files)
        resp.raise_for_status()
        logger.info("reportSubmit [%s]: %s", hrm.account, resp.text[:200])
        try:
            return resp.json()
        except Exception:
            return {"raw": resp.text}
