# Local Browser Dashboard

`vitadex web` starts a read-only local browser console for the active VitaDex
runtime.

The dashboard is not a hosted product surface and it is not a database admin
panel. It is a local observability layer over the filesystem architecture:

- Markdown records and memory are the source of truth.
- JSON indexes are derived from Markdown records.
- JSONL event files are append-only journals.
- YAML/TOML config files are local declarations.
- Schema JSON files describe validation contracts.
- Export files are generated interoperability outputs.

## Browser Contract

The browser reads through authenticated local API endpoints:

- `/api/dashboard/snapshot`
- `/api/runtime`
- `/api/operations`
- `/api/knowledge/snapshot`
- `/api/knowledge/items`
- `/api/entities/{kind}/{entity_id}`
- `/api/stream`

It should show local health and file roles without exposing absolute private
paths in the UI.

## Dashboard Sections

- operational summary: active tasks, approvals, follow-ups, decisions
- priority flow: most relevant operational records
- event timeline: audit events from local records and JSONL journals
- runtime architecture: source-of-truth Markdown plus service files
- knowledge browser: public docs, private memory, workspace outputs

## Safety Rules

- The web app is read-only.
- A generated access token guards the local session.
- It should run on `127.0.0.1`.
- It must not publish, sync, or copy local runtime data.
- Personal file paths should stay out of visible UI and public fixtures.

## Run

```bash
vitadex init
vitadex records validate
vitadex records manifest
vitadex web
```

If the runtime looks stale, regenerate the derived files:

```bash
vitadex records manifest
vitadex doctor
```
