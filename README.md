# WhatsApp MCP Server

A Model Context Protocol (MCP) server for the **WhatsApp Cloud API**, built in Python using **FastMCP** and **FastAPI**. It provides tools and resources for managing contacts, active conversations, and messages, while exposing a webhook endpoint to receive incoming WhatsApp messages in real-time.

This build was verified end-to-end: server boot, DB init, webhook GET verification, webhook POST ingestion + persistence, the `/mcp/sse` MCP endpoint, and all 7 tools / 3 resources register correctly. A 14-test pytest suite is included and passes.

## Features

- **Webhooks**: Handles Meta's webhook challenge verification (`GET /webhook`) and incoming message event payloads (`POST /webhook`).
- **Database Persistence**: Stores all contacts, active conversations, and message histories locally in a SQLite database using SQLAlchemy.
- **FastMCP Tools**:
  - `send_message`: Sends text messages to a phone number.
  - `send_template`: Sends pre-approved template messages.
  - `send_media`: Sends media (image, document, video, audio) via URL or ID.
  - `get_messages`: Retrieves chronological message history with a contact.
  - `list_conversations`: Lists active conversations.
  - `get_contact`: Retrieves specific contact details.
  - `search_messages`: Keyword search across all message bodies.
- **FastMCP Resources** (Read-Only):
  - `conversations://list`
  - `contacts://list`
  - `messages://{phone}` (Dynamic message history)

---

## Tech Stack

- Python 3.11+
- FastMCP 3.x
- FastAPI & Uvicorn
- SQLAlchemy (SQLite database)
- HTTPX (Asynchronous HTTP requests)
- Pydantic v2 / pydantic-settings

---

## Project Structure

```text
whatsapp_mcp/
├── app.py                     # Entry point (FastAPI server + FastMCP mounting)
├── config.py                  # Pydantic Settings env loader
├── requirements.txt           # Project dependencies
├── pytest.ini
├── .env.example
│
├── mcp_server/                # MCP implementation
│   ├── server.py              # FastMCP instance
│   ├── registry.py            # Imports all tools/resources to register them
│   ├── tools/
│   │   ├── messages.py        # Text, template, media tool definitions
│   │   └── contacts.py        # Contacts & conversations list tools
│   └── resources/
│       └── whatsapp_resources.py  # Read-only resource handlers
│
├── whatsapp/                  # WhatsApp Cloud API wrappers
│   ├── client.py               # HTTP client to send messages
│   ├── webhook.py              # Webhook validation helper
│   ├── parser.py               # Webhook payload parser
│   └── types.py                # Pydantic schemas for webhook payloads
│
├── services/                  # Business logic layer
│   ├── message_service.py
│   ├── conversation_service.py
│   └── contact_service.py
│
├── database/                  # SQLite storage layer
│   ├── database.py             # SQLite connection setup
│   ├── models.py                # SQLAlchemy database tables
│   └── crud.py                  # Database select/insert queries
│
├── routes/                    # FastAPI HTTP endpoints
│   ├── webhook.py              # Webhook endpoints (GET/POST)
│   └── health.py                # Service health endpoint (GET /health)
│
├── utils/                     # Shared helper functions
│   ├── logger.py                # Structured stdout logging
│   └── validators.py            # Phone sanitization and validation
│
└── tests/                     # Test suite (14 tests, all passing)
```

---

## Getting Started

### 1. Installation

Open the folder in VS Code, then in an integrated terminal:

```bash
cd whatsapp_mcp
```

Create a virtual environment and activate it:

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux/macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

### 2. Environment Configuration

Copy the sample environment variables file to a new `.env` file:

```bash
cp .env.example .env
```

Open `.env` and fill in your details:

- `WHATSAPP_PHONE_NUMBER_ID`: The ID of your Meta developer-registered phone number.
- `WHATSAPP_ACCESS_TOKEN`: Your Meta permanent (or temporary) system user access token.
- `WHATSAPP_WEBHOOK_VERIFY_TOKEN`: A secret string of your choice (e.g. `my_secret_token_123`) to verify your webhook subscription on Meta's dashboard.
- `WHATSAPP_API_VERSION`: Graph API version, e.g. `v20.0`.
- `DATABASE_URL`: Set to `sqlite:///./whatsapp_mcp.db` for local development.

If you skip this step, the app still boots with harmless placeholder values — only outbound-send calls to the real Graph API will fail until you fill in real credentials.

---

## Running the Server

Start the server with:

```bash
python app.py
```

The gateway starts on `http://localhost:8000` with auto-reload enabled. On startup, SQLAlchemy automatically creates the database tables in `whatsapp_mcp.db`.

Exposed endpoints:
- `GET  http://localhost:8000/health` — health status.
- `GET/POST http://localhost:8000/webhook` — WhatsApp webhook integration.
- `GET  http://localhost:8000/mcp/sse` — FastMCP Server-Sent-Events endpoint.
- `GET  http://localhost:8000/docs` — interactive FastAPI/Swagger docs for the REST routes.

### Connect Your Agent / MCP Clients

To connect custom scripts, Cursor, or Claude Desktop, configure your MCP client to connect to the SSE endpoint:

**URL Endpoint:** `http://localhost:8000/mcp/sse`

Example `claude_desktop_config.json` entry (via an SSE-capable MCP client shim, or any client that supports the `url` transport):

```json
{
  "mcpServers": {
    "whatsapp": {
      "url": "http://localhost:8000/mcp/sse"
    }
  }
}
```

### Expose Webhooks for WhatsApp Integration (Ngrok)

Meta's WhatsApp API requires a public `HTTPS` URL for delivery of incoming webhook messages.

Use **ngrok** to create a secure tunnel:

```bash
ngrok http 8000
```

Copy the forwarding HTTPS URL provided by ngrok (e.g., `https://xxxx.ngrok-free.app`).

1. Go to your **Meta App Dashboard** → **WhatsApp** → **Configuration**.
2. Click **Edit** under **Webhook**.
3. Set your Callback URL to: `https://xxxx.ngrok-free.app/webhook`
4. Set your Verify Token to the `WHATSAPP_WEBHOOK_VERIFY_TOKEN` defined in your `.env` file.
5. Click **Verify and save**.
6. Under **Webhook fields**, click **Manage** and subscribe to **`messages`**.

Incoming messages sent to your WhatsApp number will now be parsed and recorded in the database in real-time.

---

## Quick Manual Test (no real Meta account needed)

You can sanity-check the webhook ingestion and DB layer without any real WhatsApp credentials:

```bash
# 1. Verify the webhook handshake
curl "http://localhost:8000/webhook?hub.mode=subscribe&hub.verify_token=my_secret_token_123&hub.challenge=abc123"
# -> abc123

# 2. Simulate an inbound WhatsApp message
curl -X POST http://localhost:8000/webhook -H "Content-Type: application/json" -d '{
  "object": "whatsapp_business_account",
  "entry": [{
    "id": "WABA_ID",
    "changes": [{
      "value": {
        "messaging_product": "whatsapp",
        "metadata": {"phone_number_id": "PHONE_ID"},
        "contacts": [{"profile": {"name": "Alice"}, "wa_id": "15551234567"}],
        "messages": [{"from": "15551234567", "id": "wamid.TEST1", "timestamp": "1700000000", "text": {"body": "hello!"}, "type": "text"}]
      },
      "field": "messages"
    }]
  }]
}'
# -> {"status":"received","messages_stored":1,"statuses_updated":0}
```

Sending real messages (`send_message`, `send_template`, `send_media`) requires valid `WHATSAPP_PHONE_NUMBER_ID` / `WHATSAPP_ACCESS_TOKEN` values in `.env`.

---

## Testing

Run the automated test suite (14 tests covering validators, CRUD, webhook parsing, and webhook verification) with `pytest`:

```bash
python -m pytest
```
