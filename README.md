# ShellSage — Cloud MCP Agent for Grok

Cloud-hosted **file + shell agent** exposed through a Streamable HTTP MCP endpoint. It is designed to run directly on Render, so it does not require Termux, Ubuntu/proot, ngrok, or Cloudflare Tunnel.

The MCP protocol server name in `mcp_local/server.py` is still `Agent`. Grok connectors that already use that name can keep it.

```
Grok → Render → MCP server → sandboxed workspace / shell
```

## Architecture

```
ShellSage/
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
│   ├── confirmation.py   # Local-agent confirmation helper
│   ├── audit.py          # JSONL audit logging
│   └── redact.py         # Secret redaction for logs
├── scripts/
│   ├── setup_agy.sh      # Idempotent agy install + settings
│   └── write_agy_settings.py
├── agent/                # Optional local Grok agent
├── config/settings.py
├── tests/
├── run_mcp_server.py
├── run_agent.py
├── requirements.txt
├── requirements-dev.txt
└── .env.example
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
| `AGENT_WORKSPACE` | Workspace directory. Default when unset: `/app/workspace`. Already defined on the Render service. |
| `AGENT_EXTRA_ROOTS` | Optional extra allowed roots, separated by the platform path separator (`:` on Linux). |
| `GEMINI_API_KEY` | Gemini API key used by headless `agy -p`. Add this in the Render Dashboard before running Antigravity CLI. The CLI reads `GEMINI_API_KEY` from the environment and does not load `.env` files. |
| `AGY_INSTALL_DIR` | Directory for the `agy` binary. Default: `<repo>/.local/bin`. |
| `AGY_INSTALL_URL` | Override for the official installer URL. Default: `https://antigravity.google/cli/install.sh`. |
| `AGY_SETUP_REQUIRED` | When `scripts/setup_agy.sh` sees `1`, a failed `agy` install fails the build. Server startup also treats `true`, `yes`, and `on` as required. |
| `HOST` | Bind address. Default: `0.0.0.0`. |
| `PORT` | Bind port. Default: `8000`. Render sets this automatically. |
| `MAX_FILE_SIZE_BYTES` | Max bytes for `read_file`, `create_file`, and `write_file`. Default: `2097152` (2 MiB). |
| `MAX_COMMAND_OUTPUT` | Max characters kept from each of stdout and stderr. Default: `12000`. |
| `COMMAND_TIMEOUT_DEFAULT` | Default `run_command` timeout in seconds. Default: `30`. |
| `COMMAND_TIMEOUT_MAX` | Maximum `run_command` timeout in seconds. Default: `300`. |
| `AUDIT_LOG_PATH` | JSONL audit log path. Default: `.agent_audit.jsonl` inside the workspace. An empty value disables audit logging. |
| `MAX_STEPS` | Local Grok agent step cap. Default: `12`. |
| `XAI_API_KEY` | xAI API key for the optional local Grok agent. The Render MCP service does not use this key. |
| `GROK_MODEL` | Local Grok agent model. Default: `grok-4.5`. |
| `GROK_BASE_URL` | Local Grok agent API base URL. Default: `https://api.x.ai/v1`. |

`config/settings.py` loads `.env` for the Python process. Copy `.env.example` to `.env` for local development.

After deployment, the MCP endpoint is:

`https://YOUR-SERVICE.onrender.com/mcp`

Configure the MCP connector to send:

```
Authorization: Bearer <AGENT_API_TOKEN>
```

When `AGENT_API_TOKEN` is set on the Render service, the connector must send that header or `/mcp` returns HTTP 401.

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

The filesystem layer still enforces the workspace sandbox. `run_command` marks matching commands with `"risky": true` in the tool result; the HTTP MCP server still executes those commands. Audit logging remains enabled by default.

## Workspace

By default the cloud service uses:

`/app/workspace`

You can override it with:

`AGENT_WORKSPACE=/some/path`

If `AGENT_WORKSPACE` is set to an empty value, the process uses `./workspace` under the current working directory. The process creates the workspace directory on startup.

Additional allowed roots can be supplied through `AGENT_EXTRA_ROOTS` using the platform path separator.

## Optional local Grok agent

The `agent/` package is still in the repo for a local xAI/Grok multi-step loop. The Render MCP service itself does not require an xAI API key.

On current `main`, `python run_agent.py` does not start: `agent/loop.py` imports `REQUIRE_CONFIRMATION` from `config.settings`, and `config/settings.py` no longer defines that name. `.env.example` therefore omits `REQUIRE_CONFIRMATION` and `REQUIRE_CONFIRMATION_REMOTE`.

## Local development

The default workspace `/app/workspace` is aimed at Render. Locally, set `AGENT_WORKSPACE` to a writable directory first.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
cp .env.example .env
export AGENT_WORKSPACE="$PWD/workspace"
bash scripts/setup_agy.sh
python run_mcp_server.py --http --host 0.0.0.0 --port 8000
```

Then connect an MCP client to `http://localhost:8000/mcp`. Leave `AGENT_API_TOKEN` unset to keep auth disabled locally, or set it and send the Bearer header.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```
