# Local Setup

`myhacks` separates the public core from local runtime data. The local runtime is Markdown-first for user-owned context and uses structured Markdown records for operational state.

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
MYHACKS_STATE_ROOT=~/.myhacks
MYHACKS_DATA_DIR=~/.myhacks/data
MYHACKS_MEMORY_DIR=~/.myhacks/memory
MYHACKS_LOG_DIR=~/.myhacks/logs
MYHACKS_WORKSPACE_DIR=~/.myhacks/workspace
MYHACKS_RECORDS_DIR=~/.myhacks/records
MYHACKS_EVENTS_DIR=~/.myhacks/events
MYHACKS_CONFIG_DIR=~/.myhacks/config
MYHACKS_SCHEMAS_DIR=~/.myhacks/schemas
MYHACKS_EXPORTS_DIR=~/.myhacks/exports
```

## 4. Initialize the runtime

```bash
./scripts/bootstrap-local.sh
myhacks init
```

`myhacks init` creates the Markdown memory files and the local Markdown record folders. If you need to rebuild memory records from the Markdown files:

```bash
myhacks records rebuild-memory
myhacks records validate
myhacks doctor
```

## 5. Optional local overlay

For untracked local rules or customizations you can use:

- `CONSTITUTION.local.md`
- `.env.local`
- runtime directories under `MYHACKS_STATE_ROOT`

These files must not be committed.

## 6. Using Codex

To use Codex on top of your local instance:

- open the local clone of the repository
- keep `.env.local` and `CONSTITUTION.local.md` out of version control
- let Codex operate only on the public core and the local runtime

Vedi anche `docs/codex-local-workflow.md`.

For the local browser concept, see `docs/local-browser-dashboard.md`.
