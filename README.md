# ShellSage

ShellSage is a sandboxed file and shell agent exposed as a Streamable HTTP MCP server. Clients such as Grok call the MCP tools to list, read, and change files inside a workspace and to run shell commands there.

The MCP protocol server name is `Agent`. That name is set in `mcp_local/server.py` and is what MCP clients see during initialize.

```
MCP client → HTTP /mcp → ShellSage tools → workspace files / shell
```

## MCP tools

The server registers these 10 tools:

| Tool | Description |
|---|---|
| `list_files` | List files and folders in the agent workspace. |
| `create_folder` | Create a folder in the agent workspace. |
| `create_file` | Create or replace a text file in the agent workspace. |
| `read_file` | Read a text file from the agent workspace. |
| `write_file` | Overwrite an existing text file in the agent workspace. |
| `copy_file` | Copy a file inside the agent workspace. |
| `move_file` | Move or rename a file or folder inside the agent workspace. |
| `delete_path` | Delete a file or folder recursively inside the agent workspace. |
| `run_command` | Run a shell command in the agent workspace. Timeout defaults to 30s and may be up to 300s. |
| `agent_status` | Return basic agent status and workspace information. |

`agent_status` returns whether the process is online, the workspace path, `Auth: ENABLED` or `Auth: DISABLED`, and the registered tool names. It never includes the API token.

File tools resolve paths through the workspace sandbox. Relative paths are resolved against `AGENT_WORKSPACE`. Absolute paths are accepted only when they stay inside the workspace or an extra root from `AGENT_EXTRA_ROOTS`. `read_file`, `create_file`, and `write_file` enforce `MAX_FILE_SIZE_BYTES`. `run_command` runs in the workspace directory, clamps timeout to `COMMAND_TIMEOUT_MAX`, and truncates stdout and stderr to `MAX_COMMAND_OUTPUT` characters. Commands that match the project's risky-command patterns are returned with `"risky": true` and still execute.

## Project structure

```
ShellSage/
├── agent/                      Optional local Grok loop
│   ├── loop.py
│   └── providers/grok.py
├── config/settings.py          Environment-driven settings
├── core/
│   ├── agy_setup.py            Antigravity CLI runtime setup
│   ├── safety.py               Risky command detection
│   ├── workspace.py            Path sandbox
│   └── tools/
│       ├── filesystem.py
│       ├── shell.py
│       └── __init__.py         Tool registry used by the local agent
├── mcp_local/
│   ├── auth.py                 Bearer token middleware
│   └── server.py               Streamable HTTP MCP server
├── scripts/
│   ├── setup_agy.sh            Install agy and write CLI settings
│   └── write_agy_settings.py
├── security/
│   ├── audit.py                JSONL audit log
│   ├── confirmation.py         Interactive confirmation helper
│   └── redact.py               Secret redaction for audit logs
├── tests/
├── run_mcp_server.py           Starts mcp_local/server.py
├── run_agent.py                Starts the local Grok loop
├── requirements.txt
├── requirements-dev.txt
└── .env.example
```

## Environment variables

`config/settings.py` loads `.env` through python-dotenv. Copy `.env.example` to `.env` for local use.

| Variable | Default | Purpose |
|---|---|---|
| `AGENT_WORKSPACE` | `/app/workspace` | Primary workspace directory. Created on startup. An empty value uses `./workspace` under the current working directory. |
| `AGENT_EXTRA_ROOTS` | unset | Extra allowed roots, separated by the platform path separator (`:` on Linux). |
| `AGENT_API_TOKEN` | unset | When set and non-empty, HTTP requests must send `Authorization: Bearer <token>`. Unset or empty disables auth. |
| `HOST` | `0.0.0.0` | HTTP bind address. |
| `PORT` | `8000` | HTTP bind port. Render sets `PORT` automatically. |
| `GEMINI_API_KEY` | unset | Read by headless `agy -p` from the process environment. The CLI does not load `.env` itself. |
| `AGY_INSTALL_DIR` | `<repo>/.local/bin` | Directory for the `agy` binary. |
| `AGY_INSTALL_URL` | `https://antigravity.google/cli/install.sh` | Installer URL used when `agy` is missing. |
| `AGY_SETUP_REQUIRED` | unset | `scripts/setup_agy.sh` fails a missing install only when this is `1`. Server startup also treats `true`, `yes`, and `on` as required. |
| `MAX_FILE_SIZE_BYTES` | `2097152` | Maximum file size for read/create/write tools. |
| `MAX_COMMAND_OUTPUT` | `12000` | Maximum characters kept from each of stdout and stderr. |
| `COMMAND_TIMEOUT_DEFAULT` | `30` | Used by `core.tools.shell.run_command` when the caller omits `timeout`. The HTTP MCP tool always passes a timeout and defaults that argument to `30`. |
| `COMMAND_TIMEOUT_MAX` | `300` | Maximum `run_command` timeout in seconds. |
| `AUDIT_LOG_PATH` | `.agent_audit.jsonl` | Audit log path. Relative paths are written inside the workspace. An empty value disables audit logging. |
| `MAX_STEPS` | `12` | Step cap for the local Grok loop. |
| `XAI_API_KEY` | unset | API key for the local Grok loop. The MCP server does not use it. |
| `GROK_MODEL` | `grok-4.5` | Model name for the local Grok loop. |
| `GROK_BASE_URL` | `https://api.x.ai/v1` | API base URL for the local Grok loop. |

When `AGENT_API_TOKEN` is set, missing or invalid Bearer tokens receive HTTP 401. Token comparison is constant-time. `AGENT_API_TOKEN` and `GEMINI_API_KEY` values are redacted from the audit log. HTTP access logs are disabled.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
cp .env.example .env
```

Set `AGENT_WORKSPACE` to a writable directory before starting the server locally. The default `/app/workspace` is the cloud default and may not be writable on a development machine.

`scripts/setup_agy.sh` installs Google Antigravity CLI (`agy`) into `AGY_INSTALL_DIR` when the binary is missing, then writes `"modelProvider": "gemini"` to `~/.gemini/antigravity-cli/settings.json`. The official installer is:

```bash
curl -fsSL https://antigravity.google/cli/install.sh | bash
```

The setup script passes `--dir` so the binary can live inside the project. A failed install is non-fatal unless `AGY_SETUP_REQUIRED=1`. Use `bash scripts/setup_agy.sh --runtime-only` to refresh `PATH` and settings without downloading. `bash scripts/setup_agy.sh --help` prints the script usage.

Headless Antigravity runs use:

```bash
agy -p "your prompt"
```

That requires `modelProvider` in the settings file and `GEMINI_API_KEY` in the environment. Setup never writes `GEMINI_API_KEY` to disk.

## Run locally

```bash
export AGENT_WORKSPACE="$PWD/workspace"
bash scripts/setup_agy.sh
python run_mcp_server.py --http --host 0.0.0.0 --port 8000
```

The MCP endpoint is `http://localhost:8000/mcp`. Leave `AGENT_API_TOKEN` unset to keep auth disabled, or set it and send the Bearer header.

Without `--http`, `mcp_local/server.py` starts a stdio MCP transport.

On HTTP startup the server prepends the `agy` install directory to `PATH`, writes Antigravity settings, and installs `agy` if the binary is missing.

## Deploy

The current Render service for this project uses:

- **Runtime:** Python
- **Build command:** `pip install -r requirements.txt && bash scripts/setup_agy.sh`
- **Start command:** `python run_mcp_server.py --http --host 0.0.0.0 --port $PORT`
- **Region:** Singapore
- **Plan:** Free

Set `AGENT_API_TOKEN`, `AGENT_WORKSPACE`, and `GEMINI_API_KEY` on the service. After deploy, the MCP endpoint is `https://YOUR-SERVICE.onrender.com/mcp`. When `AGENT_API_TOKEN` is set, the connector must send:

```
Authorization: Bearer <AGENT_API_TOKEN>
```

An optional start command that refreshes Antigravity runtime state first is:

```bash
bash scripts/setup_agy.sh --runtime-only && python run_mcp_server.py --http --host 0.0.0.0 --port $PORT
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Known issues

`python run_agent.py` does not start. `agent/loop.py` imports `REQUIRE_CONFIRMATION` from `config.settings`, and `config/settings.py` does not define that name.
