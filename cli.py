import argparse
import asyncio

from app.config import (
    PENDING_KEY,
    add_user,
    load_config,
    load_users,
    save_config,
    save_users,
)
from weixin_adapter.login import qr_login


async def cmd_login() -> None:
    config = load_config()
    if config.weixin.token:
        print(f"Already logged in (bot_user_id={config.weixin.bot_user_id}).")
        print("To re-login, delete data/config.json and retry.")
        return

    print("Fetching QR code...\n")
    result = await qr_login()

    config.weixin.token = result.token
    config.weixin.base_url = result.base_url
    config.weixin.bot_user_id = result.bot_user_id
    save_config(config)

    print(f"\nLogin successful! bot_user_id={result.bot_user_id}")
    print("The bot service will detect the token and start automatically.")


async def cmd_register(account: str, user_name: str, role: str) -> None:
    users = load_users()

    add_user(users, PENDING_KEY, account, user_name, role)
    save_users(users)

    print(f"Registered as pending: account={account}, name={user_name}, role={role}")
    print("Send any message to the bot in WeChat to complete binding.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="cli", description="corn_script CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("login", help="QR code login")

    reg = sub.add_parser(
        "register", help="Register a user (pending until bound via WeChat)"
    )
    reg.add_argument("account", help="HRM account number")
    reg.add_argument("name", help="Display name")
    reg.add_argument("--role", default="user", choices=["user", "admin"])

    args = parser.parse_args()

    if args.command == "login":
        asyncio.run(cmd_login())
    elif args.command == "register":
        asyncio.run(cmd_register(args.account, args.name, args.role))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
