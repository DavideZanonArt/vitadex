# Storage

VitaDex uses Markdown as its local storage format.

## Contract

- Memory files are the main human-owned surface for decisions, preferences, classified notes, and durable context.
- Operational records are stored as Markdown files under `VITADEX_RECORDS_DIR`.
- Every operational record has readable frontmatter and a fenced JSON payload for reliable round trips.
- Public examples must stay synthetic.
- Private runtime files must stay out of Git.

## Local Layout

```text
~/.vitadex/
  memory/
    MAINMEMORY.md
    PREFERENCES.md
    DECISIONS.md
    TASK_PATTERNS.md
  records/
    tasks/
      task_abc123.md
    approvals/
      appr_abc123.md
    followups/
      fu_abc123.md
    logs/
      log_abc123.md
    MANIFEST.md
    index.json
  events/
    2026-07.jsonl
  config/
    local.yaml
  schemas/
    record.schema.json
  exports/
  workspace/
    panels/
  logs/
```

## Rebuild

Memory record files can be rebuilt from the memory Markdown files:

```bash
vitadex records rebuild-memory
```

This command clears the generated memory record files and repopulates them from local Markdown. It does not publish, sync, or copy personal data into the repository.

## Validation and Indexes

```bash
vitadex records validate
vitadex records manifest
vitadex doctor
```

`records validate` checks the Markdown record structure. `records manifest` writes
derived `MANIFEST.md` and `index.json` files from the record files. `doctor`
checks the local runtime for invalid records and legacy DB configuration.

## Service File Roles

- `.md` files remain the human-readable source of truth.
- `.json` files are generated indexes or snapshots.
- `.jsonl` files are append-only event journals for audit/run history.
- `.yaml`/`.toml` files are small local configuration surfaces.
- `.schema.json` files document and validate record payload contracts.
- `.csv`, `.tsv`, `.ics`, and `.json` under `exports/` are interoperability outputs.

## Boundary

There is no required server or binary state file. The runtime is a structured Markdown directory.

The record files are still machine-managed. Users can inspect and diff them, but automated workflows should update them through VitaDex commands so status transitions remain consistent.

See `docs/record-format.md` for the exact file format.
