from __future__ import annotations

# ruff: noqa: B008
import re
import secrets
from collections.abc import AsyncIterator, Generator
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response, StreamingResponse

from myhacks.core.config import Settings, get_settings
from myhacks.core.records import MarkdownRecordStore, connect, init_records
from myhacks.web.knowledge import KnowledgeIndex, KnowledgeScope, KnowledgeSource
from myhacks.web.read_model import EntityKind, PrivateOpsReadModel
from myhacks.web.stream import stream_dashboard

SESSION_COOKIE_NAME = "myhacks_session"
ACCESS_TOKEN_QUERY_PARAM = "access_token"
WORKSPACE_APP_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


def create_web_app(
    *,
    root: Path | None = None,
    state_root: Path | None = None,
    records_dir: Path | None = None,
    access_token: str | None = None,
) -> FastAPI:
    settings = _resolve_settings(root=root, state_root=state_root, records_dir=records_dir)
    session_token = access_token or secrets.token_urlsafe(32)
    app = FastAPI(
        title="MyHacks Dashboard API",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
    )
    app.state.access_token = session_token

    def get_conn() -> Generator[MarkdownRecordStore, None, None]:
        conn = connect(settings.records_dir, events_dir=settings.events_dir)
        init_records(conn)
        try:
            yield conn
        finally:
            conn.close()

    def get_read_model(conn: MarkdownRecordStore = Depends(get_conn)) -> PrivateOpsReadModel:
        return PrivateOpsReadModel(
            conn,
            settings.state_root,
            settings.records_dir,
            memory_dir=settings.memory_dir,
            workspace_dir=settings.workspace_dir,
            events_dir=settings.events_dir,
            config_dir=settings.config_dir,
            schemas_dir=settings.schemas_dir,
            exports_dir=settings.exports_dir,
        )

    def get_knowledge_index() -> KnowledgeIndex:
        return KnowledgeIndex(
            public_root=settings.root,
            state_root=settings.state_root,
            memory_root=settings.memory_dir,
            workspace_root=settings.workspace_dir,
        )

    def require_web_access(request: Request) -> None:
        if _is_authorized(request, session_token):
            return
        raise HTTPException(status_code=401, detail="Access token required")

    @app.get("/api/dashboard/snapshot", dependencies=[Depends(require_web_access)])
    def dashboard_snapshot(read_model: PrivateOpsReadModel = Depends(get_read_model)) -> dict[str, object]:
        return read_model.dashboard_snapshot()

    @app.get("/api/operations", dependencies=[Depends(require_web_access)])
    def operations(
        kind: EntityKind | None = Query(default=None),
        status: str | None = Query(default=None),
        search: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=200),
        read_model: PrivateOpsReadModel = Depends(get_read_model),
    ) -> dict[str, object]:
        items = read_model.operations(kind=kind, status=status, search=search, limit=limit)
        return {"items": items, "count": len(items)}

    @app.get("/api/knowledge/snapshot", dependencies=[Depends(require_web_access)])
    def knowledge_snapshot(knowledge_index: KnowledgeIndex = Depends(get_knowledge_index)) -> dict[str, object]:
        return knowledge_index.snapshot()

    @app.get("/api/knowledge/items", dependencies=[Depends(require_web_access)])
    def knowledge_items(
        scope: KnowledgeScope | None = Query(default=None),
        source: KnowledgeSource | None = Query(default=None),
        search: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=200),
        knowledge_index: KnowledgeIndex = Depends(get_knowledge_index),
    ) -> dict[str, object]:
        items = knowledge_index.items(scope=scope, source=source, search=search, limit=limit)
        return {"items": items, "count": len(items)}

    @app.get("/api/knowledge/content", dependencies=[Depends(require_web_access)])
    def knowledge_content(
        item_id: str = Query(...),
        knowledge_index: KnowledgeIndex = Depends(get_knowledge_index),
    ) -> dict[str, object]:
        try:
            return knowledge_index.content(item_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Malformed knowledge item identifier") from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Knowledge item not found") from exc

    @app.get("/api/stream", dependencies=[Depends(require_web_access)])
    async def stream(once: bool = Query(default=False)) -> StreamingResponse:
        async def event_stream() -> AsyncIterator[str]:
            conn = connect(settings.records_dir, events_dir=settings.events_dir)
            init_records(conn)
            try:
                read_model = PrivateOpsReadModel(
                    conn,
                    settings.state_root,
                    settings.records_dir,
                    memory_dir=settings.memory_dir,
                    workspace_dir=settings.workspace_dir,
                    events_dir=settings.events_dir,
                    config_dir=settings.config_dir,
                    schemas_dir=settings.schemas_dir,
                    exports_dir=settings.exports_dir,
                )
                async for chunk in stream_dashboard(read_model, once=once):
                    yield chunk
            finally:
                conn.close()

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    @app.get("/api/entities/{kind}/{entity_id}", dependencies=[Depends(require_web_access)])
    def entity(
        kind: EntityKind,
        entity_id: str,
        read_model: PrivateOpsReadModel = Depends(get_read_model),
    ) -> dict[str, object]:
        try:
            return read_model.entity(kind, entity_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=f"Entity not found: {kind}/{entity_id}") from exc

    @app.get("/api/health", dependencies=[Depends(require_web_access)])
    def health(read_model: PrivateOpsReadModel = Depends(get_read_model)) -> JSONResponse:
        return JSONResponse(
            {
                "ok": True,
                "mode": "read_only",
                "signature": read_model.snapshot_signature(),
            }
        )

    @app.get("/api/runtime", dependencies=[Depends(require_web_access)])
    def runtime(read_model: PrivateOpsReadModel = Depends(get_read_model)) -> dict[str, object]:
        return read_model.runtime_architecture()

    @app.get("/api/workspace/apps", dependencies=[Depends(require_web_access)])
    def workspace_apps() -> dict[str, object]:
        items = _workspace_apps(settings.workspace_dir)
        return {"items": items, "count": len(items)}

    @app.get("/workspace-apps/{app_id}/{full_path:path}", dependencies=[Depends(require_web_access)], include_in_schema=False)
    def workspace_app_asset(app_id: str, full_path: str = "index.html") -> FileResponse:
        root = _workspace_app_root(settings.workspace_dir, app_id)
        relative_path = full_path or "index.html"
        candidate = (root / relative_path).resolve()
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail="Workspace app asset not found") from exc
        if not candidate.exists() or not candidate.is_file():
            raise HTTPException(status_code=404, detail="Workspace app asset not found")
        return FileResponse(candidate)

    @app.get("/workspace-apps/{app_id}", dependencies=[Depends(require_web_access)], include_in_schema=False)
    def workspace_app_index(app_id: str) -> RedirectResponse:
        _workspace_app_root(settings.workspace_dir, app_id)
        return RedirectResponse(url=f"/workspace-apps/{app_id}/", status_code=307)

    frontend_dist = settings.root / "dashboard-web" / "dist"
    if frontend_dist.exists():
        @app.get("/", include_in_schema=False)
        def web_root(request: Request) -> Response:
            bootstrap = _bootstrap_session(request, session_token)
            if bootstrap:
                return bootstrap
            if not _is_authorized(request, session_token):
                raise HTTPException(status_code=401, detail="Access token required")
            return FileResponse(frontend_dist / "index.html")

        @app.get("/{full_path:path}", include_in_schema=False)
        def web_assets(full_path: str, request: Request) -> Response:
            bootstrap = _bootstrap_session(request, session_token)
            if bootstrap:
                return bootstrap
            if not _is_authorized(request, session_token):
                raise HTTPException(status_code=401, detail="Access token required")
            candidate = frontend_dist / full_path
            if full_path and candidate.exists() and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(frontend_dist / "index.html")

    return app


def _workspace_apps(workspace_dir: Path) -> list[dict[str, object]]:
    if not workspace_dir.exists():
        return []
    apps: list[dict[str, object]] = []
    for candidate in sorted(workspace_dir.iterdir(), key=lambda path: path.name):
        if not candidate.is_dir() or not WORKSPACE_APP_ID_PATTERN.fullmatch(candidate.name):
            continue
        index_path = candidate / "index.html"
        if not index_path.exists() or not index_path.is_file():
            continue
        title = _html_title(index_path) or candidate.name.replace("-", " ").replace("_", " ").title()
        relative_path = candidate.resolve().relative_to(workspace_dir.resolve()).as_posix()
        apps.append(
            {
                "id": candidate.name,
                "title": title,
                "path": f"{relative_path}/index.html",
                "url": f"/workspace-apps/{candidate.name}/",
                "updatedAt": datetime_from_path(index_path),
                "scope": "personal",
                "source": "workspace",
                "kind": "app",
            }
        )
    return apps


def _workspace_app_root(workspace_dir: Path, app_id: str) -> Path:
    if not WORKSPACE_APP_ID_PATTERN.fullmatch(app_id):
        raise HTTPException(status_code=404, detail="Workspace app not found")
    root = (workspace_dir / app_id).resolve()
    try:
        root.relative_to(workspace_dir.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Workspace app not found") from exc
    if not root.exists() or not root.is_dir() or not (root / "index.html").is_file():
        raise HTTPException(status_code=404, detail="Workspace app not found")
    return root


def _html_title(path: Path) -> str:
    content = path.read_text(encoding="utf-8", errors="ignore")
    match = re.search(r"<title[^>]*>(.*?)</title>", content, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return ""
    return " ".join(match.group(1).split())[:120]


def datetime_from_path(path: Path) -> str:
    from datetime import UTC, datetime

    return datetime.fromtimestamp(path.stat().st_mtime, tz=UTC).isoformat()


def _resolve_settings(*, root: Path | None, state_root: Path | None, records_dir: Path | None) -> Settings:
    settings = get_settings(root)
    effective_state_root = state_root.resolve() if state_root is not None else settings.state_root
    data_dir = effective_state_root / settings.data_dir.name
    logs_dir = effective_state_root / settings.logs_dir.name
    memory_dir = effective_state_root / settings.memory_dir.name
    workspace_dir = effective_state_root / settings.workspace_dir.name
    events_dir = effective_state_root / settings.events_dir.name
    config_dir = effective_state_root / settings.config_dir.name
    schemas_dir = effective_state_root / settings.schemas_dir.name
    exports_dir = effective_state_root / settings.exports_dir.name
    effective_records_dir = (effective_state_root / settings.records_dir.name) if records_dir is None else records_dir.resolve()
    if records_dir is None:
        return Settings(
            root=settings.root,
            state_root=effective_state_root,
            data_dir=data_dir,
            logs_dir=logs_dir,
            memory_dir=memory_dir,
            workspace_dir=workspace_dir,
            records_dir=effective_records_dir,
            events_dir=events_dir,
            config_dir=config_dir,
            schemas_dir=schemas_dir,
            exports_dir=exports_dir,
            safe_mode=settings.safe_mode,
            language=settings.language,
            allowed_root=settings.allowed_root,
        )
    return Settings(
        root=settings.root,
        state_root=effective_state_root,
        data_dir=data_dir,
        logs_dir=logs_dir,
        memory_dir=memory_dir,
        workspace_dir=workspace_dir,
        records_dir=effective_records_dir,
        events_dir=events_dir,
        config_dir=config_dir,
        schemas_dir=schemas_dir,
        exports_dir=exports_dir,
        safe_mode=settings.safe_mode,
        language=settings.language,
        allowed_root=settings.allowed_root,
    )


def _is_authorized(request: Request, access_token: str) -> bool:
    bearer = request.headers.get("Authorization", "")
    if bearer.startswith("Bearer "):
        provided = bearer.removeprefix("Bearer ").strip()
        if secrets.compare_digest(provided, access_token):
            return True
    cookie_value = request.cookies.get(SESSION_COOKIE_NAME, "")
    if cookie_value and secrets.compare_digest(cookie_value, access_token):
        return True
    return False


def _bootstrap_session(request: Request, access_token: str) -> RedirectResponse | None:
    provided = request.query_params.get(ACCESS_TOKEN_QUERY_PARAM)
    if not provided or not secrets.compare_digest(provided, access_token):
        return None
    response = RedirectResponse(url=request.url.path or "/", status_code=307)
    response.set_cookie(
        SESSION_COOKIE_NAME,
        access_token,
        httponly=True,
        samesite="strict",
        secure=False,
        path="/",
        max_age=8 * 60 * 60,
    )
    return response
