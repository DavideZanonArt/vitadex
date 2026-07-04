# Record Format

VitaDex operational state is stored as one Markdown file per record under
`VITADEX_RECORDS_DIR`.

## Layout

```text
records/
  memory/
  tasks/
  plans/
  approvals/
  followups/
  logs/
  usage_logs/
  panels/
  MANIFEST.md
  index.json
events/
  2026-07.jsonl
schemas/
  record.schema.json
exports/
```

`MANIFEST.md` and `index.json` are generated indexes. They are useful for
inspection and tooling, but the source of truth is always the individual
Markdown record files.

## File Shape

````md
---
id: task_demo
type: tasks
created_at: 2026-01-01T00:00:00+00:00
updated_at: 2026-01-01T00:00:00+00:00
---

# Demo task

```json
{
  "id": "task_demo",
  "title": "Demo task",
  "area": "home",
  "goal": "Show the record format"
}
```
````

The frontmatter is the readable index. The fenced JSON payload is the reliable
round-trip representation used by VitaDex services.

## Validation

```bash
vitadex records validate
vitadex records manifest
vitadex doctor
```

Validation checks that record directories exist, frontmatter IDs match
filenames, frontmatter types match directories, and JSON payloads parse.
The public payload schema lives at `schemas/record.schema.json`.

`vitadex doctor` also reports legacy local configuration such as old DB path
environment variables or DB-like files in the local data directory.

## Legacy Migration

For old local runtimes only:

```bash
vitadex migrate sqlite-to-markdown --source ./legacy.sqlite --target ~/.vitadex/records
```

This command imports supported legacy tables into Markdown records and writes a
fresh manifest. It is a one-way local migration helper, not part of the normal
runtime path.
