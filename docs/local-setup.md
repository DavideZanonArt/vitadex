# Local Setup

`vitadex` separates the public core from local runtime data. The local runtime is Markdown-first for user-owned context and uses structured Markdown records for operational state.

## 1. Create the environment

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## 2. Copy the local configuration

```bash
cp .env.example .env.local
```

## 3. Set the local paths

Use a directory outside the repository, for example:

```env
VITADEX_STATE_ROOT=~/.vitadex
VITADEX_DATA_DIR=~/.vitadex/data
VITADEX_MEMORY_DIR=~/.vitadex/memory
VITADEX_LOG_DIR=~/.vitadex/logs
VITADEX_WORKSPACE_DIR=~/.vitadex/workspace
VITADEX_RECORDS_DIR=~/.vitadex/records
VITADEX_EVENTS_DIR=~/.vitadex/events
VITADEX_CONFIG_DIR=~/.vitadex/config
VITADEX_SCHEMAS_DIR=~/.vitadex/schemas
VITADEX_EXPORTS_DIR=~/.vitadex/exports
```

## 4. Initialize the runtime

```bash
./scripts/bootstrap-local.sh
vitadex init
```

`vitadex init` creates the Markdown memory files and the local Markdown record folders. If you need to rebuild memory records from the Markdown files:

```bash
vitadex records rebuild-memory
vitadex records validate
vitadex doctor
```

## 5. Optional local overlay

For untracked local rules or customizations you can use:

- `CONSTITUTION.local.md`
- `.env.local`
- runtime directories under `VITADEX_STATE_ROOT`

These files must not be committed.

## 6. Using Codex

To use Codex on top of your local instance:

- open the local clone of the repository
- keep `.env.local` and `CONSTITUTION.local.md` out of version control
- let Codex operate only on the public core and the local runtime

Vedi anche `docs/codex-local-workflow.md`.

For the local browser concept, see `docs/local-browser-dashboard.md`.
