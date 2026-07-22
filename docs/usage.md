# 启动与使用说明

## 启动

```bash
docker compose up -d --build
```

容器启动后，若无 token 会进入空闲等待：

```bash
docker compose logs -f
# 输出: no token found — waiting for CLI to trigger login
```

---

## 登录

在另一个终端执行：

```bash
docker compose exec -it corn uv run python cli.py login
```

终端会显示 ASCII 二维码，用**微信扫一扫**登录。成功后 token 自动保存，服务自动启动。

---

## 注册用户

```bash
docker compose exec -it corn uv run python cli.py register 账号 姓名
```

注册后给 Bot 发一条微信消息即可自动绑定。

也可以在微信中直接发 `/register 账号 姓名`。

---

## 微信命令

| 命令 | 说明 |
|------|------|
| 任意文字 | 返回 "服务活着喵~" |
| `/daily` | 填报日报（分步引导） |
| `/register 账号 姓名` | 注册新用户 |
| `/cancel` | 取消日报填报 |

---

## 日报填报流程

```
用户: /daily
Bot:  请输入今日工作内容：
用户: 完成了XX项目模块开发
Bot:  请输入遇到的问题：
用户: websocket连接不稳定
Bot:  请输入明日计划：
用户: 继续优化接口性能
Bot:  日报提交结果: code=200, msg=提交成功
```

---

## 定时任务（北京时间）

| 时间 | 任务 |
|------|------|
| 09:30 | 自动 checkin → 结果推微信 |
| 18:00 | 日报提醒 |
| 20:00 | 自动 checkout → 结果推微信 |
| 21:00 | 日报提醒 |

---

## 数据文件

所有数据存于 `./data/`（挂载到容器 `/app/data/`）：

- `config.json` — 微信 token、HRM 地址
- `users.json` — 用户注册信息
- `qr.png` — 登录二维码图片

---

## 停止

```bash
docker compose down
```
