# Local Browser Dashboard

`vitadex web` starts the local browser for an active VitaDex runtime.

The browser is not the source of truth, not a hosted product surface, and not a
database admin panel. It is a read-only read model over local files: it helps the
operator inspect what exists, what is stale, and where to continue working.

## Concept

VitaDex keeps the important layer human-readable:

- `.md` is the source of truth for memory and operational records.
- `.json` indexes are generated from Markdown for fast browser reads.
- `.jsonl` journals keep append-only events and run history.
- `.yaml` and `.toml` files hold small local declarations.
- `.schema.json` files describe validation contracts.
- `.csv`, `.ics`, and `.json` files are export or interoperability outputs.

The local browser sits above that structure:

```text
Markdown memory + Markdown records
        |
        v
generated manifest/index + JSONL events + local config
        |
        v
authenticated local API on 127.0.0.1
        |
        v
read-only browser dashboard
```

SQLite is not part of the live runtime. Legacy SQLite files can be migrated into
Markdown, then removed from the active state.

## Browser Contract

The dashboard must keep these guarantees:

- read-only: no record writes, external sends, bookings, uploads, payments, or sync
- local-only: intended for `127.0.0.1`, guarded by a generated access token
- path-safe: show relative roles such as `records/` and `events/`, not absolute private paths
- rebuildable: indexes and manifests can always be regenerated from Markdown
- source-clear: every visible section should make it obvious whether it comes from Markdown, a derived file, an event journal, config, schema, or export output

## API Surface

The browser reads through authenticated local API endpoints:

- `/api/dashboard/snapshot`
- `/api/runtime`
- `/api/operations`
- `/api/knowledge/snapshot`
- `/api/knowledge/items`
- `/api/knowledge/content`
- `/api/entities/{kind}/{entity_id}`
- `/api/stream`

API responses should expose compact read models and relative file roles. They
should not expose absolute user paths, secrets, private environment values, or
raw local filesystem inventories.

## Dashboard Sections

- operational summary: active tasks, approvals, follow-ups, decisions
- priority flow: most relevant records ordered by latest update
- event timeline: audit events from Markdown-backed logs and JSONL journals
- runtime architecture: Markdown source-of-truth plus service files
- browser contract: read-only, loopback, private path redaction, no live SQLite
- knowledge browser: public docs, private memory, and approved workspace outputs
- detail readers: compact entity payloads and clean Markdown reading mode

## File Roles

| Role | Format | Lifecycle | Browser use |
| --- | --- | --- | --- |
| Memory | Markdown | Human-edited | durable context and knowledge map |
| Records | Markdown | Service-written, human-readable | tasks, approvals, follow-ups, panels, logs |
| Manifest/index | Markdown/JSON | generated | fast navigation and validation summary |
| Events | JSONL | append-only | timeline and audit stream |
| Config | YAML/TOML | local declarations | local mode, policy, routing |
| Schemas | Schema JSON | versioned contracts | validation and diagnostics |
| Exports | CSV/TSV/ICS/JSON | generated | interoperability with external tools |

## Run

```bash
vitadex init
vitadex records validate
vitadex records manifest
vitadex web
```

If the runtime looks stale, regenerate derived files and run the local doctor:

```bash
vitadex records manifest
vitadex doctor
```
