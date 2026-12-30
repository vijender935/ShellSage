# Agent — Cloud MCP Agent for Grok

Cloud-hosted **file + shell agent** exposed through a Streamable HTTP MCP endpoint. It is designed to run directly on Render, so it does not require Termux, Ubuntu/proot, ngrok, or Cloudflare Tunnel.

```
Grok → Render → MCP server → sandboxed workspace / shell
```

## Architecture

```
Agent/
├── core/
│   ├── workspace.py      # Path sandbox
│   ├── safety.py         # Risky command detection
│   ├── agy_setup.py      # Antigravity CLI runtime setup
│   └── tools/
│       ├── filesystem.py
│       ├── shell.py
│       └── __init__.py   # Tool registry
├── mcp_local/
│   ├── auth.py           # Bearer token middleware
│   └── server.py         # Streamable HTTP MCP server
├── security/
│   ├── confirmation.py   # Local-agent confirmation
│   ├── audit.py          # JSONL audit logging
│   └── redact.py         # Secret redaction for logs
├── scripts/
│   └── setup_agy.sh      # Idempotent agy install + settings
├── agent/                # Optional local Grok agent
├── config/settings.py
├── run_mcp_server.py
└── requirements.txt
```

## Render deployment

Use these Render settings:

- **Runtime:** Python
- **Build command:** `pip install -r requirements.txt && bash scripts/setup_agy.sh`
- **Start command:** `python run_mcp_server.py --http --host 0.0.0.0 --port $PORT`
- **Region:** Singapore
- **Plan:** Free (upgrade if you need persistent/high-throughput service)

Render supplies the `PORT` environment variable automatically.

The start command can stay the same: on boot the server prepends the `agy` install directory to `PATH` and writes `~/.gemini/antigravity-cli/settings.json`. If you prefer an explicit runtime refresh after a spin-down, you can use:

`bash scripts/setup_agy.sh --runtime-only && python run_mcp_server.py --http --host 0.0.0.0 --port $PORT`

### Required / recommended environment variables

| Variable | Purpose |
|---|---|
| `AGENT_API_TOKEN` | Shared secret for HTTP MCP auth. When set and non-empty, clients must send `Authorization: Bearer <token>`. Already defined on the Render service; keep it secret. |
| `AGENT_WORKSPACE` | Workspace directory. Already defined on the Render service. |
| `GEMINI_API_KEY` | Gemini API key used by headless `agy -p`. Add this in the Render Dashboard before running Antigravity CLI. The CLI reads `GEMINI_API_KEY` from the environment and does not load `.env` files. |

After deployment, the MCP endpoint is:

`https://YOUR-SERVICE.onrender.com/mcp`

Configure the MCP connector to send:

```
Authorization: Bearer <AGENT_API_TOKEN>
```

Do not merge/deploy the auth change until the connector header is updated, or existing unauthenticated clients will start receiving HTTP 401.

## Google Antigravity CLI (`agy`)

Headless runs use:

```bash
agy -p "your prompt"
```

Official Linux install method:

```bash
curl -fsSL https://antigravity.google/cli/install.sh | bash
```

`scripts/setup_agy.sh` runs that installer with `--dir` pointing at `.local/bin` inside the project so the binary is part of the Render build artifact. The script is idempotent and non-fatal if the installer is unavailable, unless `AGY_SETUP_REQUIRED=1`.

Headless Gemini API auth requires both:

1. `"modelProvider": "gemini"` in `~/.gemini/antigravity-cli/settings.json`
2. `GEMINI_API_KEY` in the process environment

The setup script and server startup write the `modelProvider` setting. They never write `GEMINI_API_KEY` to disk.

`run_command` accepts timeouts up to 300 seconds so `agy -p` is not cut off by the previous 90 second cap. Pass `"timeout": 300` for longer Antigravity runs.

Example MCP `run_command` payload:

```json
{
  "command": "agy -p \"Summarize this workspace\"",
  "timeout": 300
}
```

## Available MCP tools

| Tool | Description |
|---|---|
| `list_files` | List files/folders |
| `create_folder` | Create a folder |
| `create_file` | Create/replace a text file |
| `read_file` | Read a text file |
| `write_file` | Update a text file |
| `copy_file` | Copy a file |
| `move_file` | Move/rename a file or folder |
| `delete_path` | Delete a file/folder recursively |
| `run_command` | Run a shell command in the workspace |
| `agent_status` | Return service status, including whether auth is enabled |

Clipboard/Android/Termux integrations have been removed from the cloud version.

## Security model

When `AGENT_API_TOKEN` is set and non-empty, the HTTP MCP endpoint requires `Authorization: Bearer <token>`. Missing or invalid tokens receive HTTP 401. Comparison is constant-time. When the variable is unset or empty, auth stays disabled so local development still works.

`agent_status` reports `Auth: ENABLED` or `Auth: DISABLED` and never includes the token value.

`AGENT_API_TOKEN` and `GEMINI_API_KEY` are redacted from `.agent_audit.jsonl` and are not written to server access logs.

The filesystem layer still enforces the workspace sandbox, and shell commands retain the project's risky-command detection. Audit logging remains enabled by default.

## Workspace

By default the cloud service uses:

`/app/workspace`

You can override it with:

`AGENT_WORKSPACE=/some/path`

Additional allowed roots can be supplied through `AGENT_EXTRA_ROOTS` using the platform path separator.

## Optional local Grok agent

The `agent/` package remains available for running the xAI/Grok multi-step loop separately. The Render MCP service itself does not require an xAI API key.

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
bash scripts/setup_agy.sh
python run_mcp_server.py --http --host 0.0.0.0 --port 8000
```

Then connect an MCP client to `http://localhost:8000/mcp`. Leave `AGENT_API_TOKEN` unset to keep auth disabled locally, or set it and send the Bearer header.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```
