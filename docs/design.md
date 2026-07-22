# Corn Script 服务端设计文档

## 目标

在 Docker 中部署一个 Python 服务，定时执行 checkin / checkout，并通过微信 Bot 向用户推送提醒和结果。  
**不涉及 AI 大模型，不需要 OpenClaw 框架。**

---

## 整体架构

```
用户微信
   ↕
腾讯微信 Bot 服务 (ilinkai.weixin.qq.com)
   ↕  HTTP + JSON（getUpdates / sendMessage / QR登录）
我们的 Python 服务 (Docker)
   ├── 定时调度 checkin / checkout
   ├── 微信消息收发（腾讯 Bot API 客户端）
   └── 日报提醒生成
```

我们是腾讯 API 的**合法客户端**——拥有通过 QR 登录获取的正式 bot_token，请求格式完全合规，不存在伪造。

---

## 腾讯 Bot 是谁的？

不需要用户事先注册。流程是：

1. 服务首次启动，调用腾讯 `get_bot_qrcode` 接口获取二维码
2. 用户在终端扫二维码（用微信扫）
3. 扫完即创建一个 Bot，腾讯返回 `bot_token`
4. 后续就用这个 token 收发消息

**这个 Bot 归用户所有**，是腾讯微信 Bot 开放平台的标准流程，`openclaw-weixin` 插件也是走同一个流程。

---

## 项目结构

```
corn_script/
├── weixin_adapter/                 # 通用腾讯 Bot API 客户端（可复用）
│   ├── __init__.py
│   ├── client.py                 # send_message, get_updates
│   ├── login.py                  # QR 登录流程
│   ├── types.py                  # 请求/响应类型定义
│   ├── headers.py                # 请求头构建
│   └── longpoll.py               # 长轮询 loop
│
├── app/                          # 业务逻辑
│   ├── __init__.py
│   ├── cron.py                   # 定时任务注册 + 调度
│   ├── services.py               # checkin / checkout / report HTTP 调用
│   └── handler.py                # 收到微信消息时的处理逻辑
│
├── config.json                   # token 等持久化配置（首次运行时生成）
├── run.py                        # 启动入口
├── pyproject.toml
├── Dockerfile
└── docker-compose.yml
```

`weixin_adapter/` 是通用层——与具体打卡业务无关，任何需要对接腾讯微信 Bot API 的项目都可以直接复用。

---

## weixin_adapter 通用层设计

### 请求头（全部统一）

```
Content-Type: application/json
AuthorizationType: ilink_bot_token
Authorization: Bearer <token>
X-WECHAT-UIN: <随机 uint32，base64>
iLink-App-Id: bot
iLink-App-ClientVersion: <uint32>
```

### 端点

| 端点 | 方向 | 说明 |
|------|------|------|
| `POST /ilink/bot/get_bot_qrcode?bot_type=3` | 出站 | 获取登录二维码 |
| `GET /ilink/bot/get_qrcode_status?qrcode=...` | 出站 | 轮询扫码状态 |
| `POST /ilink/bot/getupdates` | 出站 | 长轮询拉消息 |
| `POST /ilink/bot/sendmessage` | 出站 | 推送消息到用户微信 |
| `POST /ilink/bot/msg/notifystart` | 出站 | 启动通知 |

全部是**客户端出站请求**，合法合规——每个请求带 bot_token，腾讯服务器只校验 token 有效性和请求体格式。和 openclaw-weixin 插件发送的请求没有任何区别。

### QR 登录

首次启动或 token 过期时，终端输出二维码（ASCII），用户微信扫码即可：

```
POST /ilink/bot/get_bot_qrcode?bot_type=3
  body: { "local_token_list": [] }
↓ 响应
{ "qrcode": "uuid-xxx", "qrcode_img_content": "base64..." }
↓ 轮询
GET /ilink/bot/get_qrcode_status?qrcode=uuid-xxx
↓ confirmed
{ "status": "confirmed", "bot_token": "...", "bot_user_id": "..." }
↓ 保存到 config.json
```

### 发消息

```json
{
  "msg": {
    "from_user_id": "",
    "to_user_id": "user@im.wechat",
    "client_id": "corn_script_001",
    "message_type": 2,
    "message_state": 2,
    "item_list": [
      { "type": 1, "text_item": { "text": "✅ checkin 成功" } }
    ]
  },
  "base_info": { "channel_version": "2.4.6", "bot_agent": "CornScript" }
}
```

### 长轮询收消息

后台常驻 loop：`getUpdates → 处理消息 → 更新游标 → 下一次 getUpdates`。  
超时 ~35s 返回空列表是正常的，立刻再发下一次即可。

---

## 定时任务

> 时区：北京时间 (Asia/Shanghai)

| 时间 | 任务 | 逻辑 |
|------|------|------|
| 09:30 | checkin | 调 checkin API → 结果推微信 |
| 18:00 | 日报提醒 | 推微信 |
| 20:00 | checkout | 调 checkout API → 结果推微信 |
| 21:00 | 日报提醒 | 推微信 |

调度实现：`apscheduler` (AsyncIOScheduler)

---

## 启动流程

```
run.py
  ├── 读 config.json
  │   ├── 有 token → 跳过登录
  │   └── 无 token → QR 登录 → 存 token
  ├── 启动 longpoll loop（收微信消息，缓存 to_user_id）
  └── 启动 cron scheduler（定时打卡 + 提醒推送）
```

---

## 依赖

```
[project]
name = "corn-script"
requires-python = ">=3.13"
dependencies = [
    "httpx>=0.28",
    "apscheduler>=3.10",
    "qrcode[pil]>=7.4",
    "pydantic>=2.10",
]
```

无 FastAPI / uvicorn——整个服务是出站客户端，不需要暴露端口。

---

## Dockerfile

```dockerfile
FROM python:3.13-slim
WORKDIR /app
RUN pip install uv
COPY pyproject.toml uv.lock* ./
RUN uv sync --frozen
COPY . .
ENV TZ=Asia/Shanghai
CMD ["uv", "run", "python", "run.py"]
```
