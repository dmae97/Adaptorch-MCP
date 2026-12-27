# AdaptOrch API ↔ Dashboard 연결 계약

## 1. 아키텍처 개요

```text
┌──────────────┐     MCP stdio/HTTP     ┌──────────────────┐
│  AI Agents   │ ◄────────────────────► │  adaptorch_mcp   │
│ (Claude etc) │     tools/resources    │  (public repo)   │
└──────┬───────┘                        └────────┬─────────┘
       │                                        │ delegates
       │  ADAPTORCH_CONTROL_PLANE_TOKEN          │
       ▼                                        ▼
┌──────────────────────────────────────────────────────────┐
│             adaptorch.com hosted control plane              │
│                                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │ Auth     │  │ Runs API │  │Dashboard │  │ Billing │ │
│  │ JWT+API  │  │ CRUD     │  │ KPI/Chart│  │ Hosted  │ │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬────┘ │
│       │             │             │             │       │
└───────┼─────────────┼─────────────┼─────────────┼───────┘
        │             │             │             │
        ▼             ▼             ▼             ▼
┌──────────────────────────────────────────────────────────┐
│                Managed Persistence & Cache               │
│     runs │ api keys (hashed) │ snapshots │ telemetry     │
└──────────────────────────────────────────────────────────┘
```

## 2. 핵심 흐름: Run 제출 → Dashboard 반영

### 흐름 1: POST /v1/runs (hosted backend contract)

```python
def submit_run(request: RunRequest, auth: AuthContext) -> RunResponse:
    # Phase 0: Validate input bounds
    if not request.subtasks or len(request.subtasks) == 0:
        raise APIError(400, "SUBTASKS_REQUIRED")
    if len(request.subtasks) > 50:
        raise APIError(400, "TOO_MANY_SUBTASKS")

    # Phase 1: Delegate topology selection to the hosted service
    topology = route_topology(request.subtasks, request.dependencies or [])

    # Phase 2: Resolve tenant server-side from verified credentials
    tenant_id = auth.tenant_id

    # Phase 3: Persist run record and queue execution
    run = insert_run_row({
        "run_id": generate_run_id(),
        "tenant_id": tenant_id,
        "status": "QUEUED",
        "topology": topology,
        "origin": resolve_origin(auth),  # api|mcp|ui|n8n
    })

    # Phase 4: Record aggregate telemetry and counters
    record_run_telemetry(run, request.model, auth.origin)

    # Phase 5: Dispatch to control plane when configured
    if ADAPTORCH_CONTROL_PLANE_BASE_URL:
        cp_result = dispatch_to_control_plane(run, request, timeout=5.0)
        if cp_result.is_error:
            raise APIError(502, "CONTROL_PLANE_DISPATCH_FAILED")

    return RunResponse(run_id=run.run_id, status="QUEUED", topology=topology)
```

### 흐름 2: Dashboard KPI 집계 (GET /v1/dashboard/kpi)

```python
def get_dashboard_kpi(tenant_id: str, window: str = "7d") -> KPIResponse:
    since = now() - parse_window(window)
    counts = aggregate_runs_by_status(tenant_id=tenant_id, since=since)
    model_usage = load_model_usage_counters(tenant_id=tenant_id)

    return KPIResponse(
        total_runs=counts["TOTAL"],
        completed=counts["COMPLETED"],
        failed=counts["FAILED"],
        queued=counts["QUEUED"],
        model_distribution=normalize_model_usage(model_usage),
        window=window,
    )
```

### 흐름 3: API Key 발급 → 인증 흐름

```python
def issue_api_key(user_id: str, tenant_id: str) -> APIKeyResponse:
    raw_key = f"ado_{secrets.token_urlsafe(32)}"
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()

    store_api_key_hash({
        "key_hash": key_hash,
        "tenant_id": tenant_id,
        "owner_user_id": user_id,
        "key_hint": f"ado_...{raw_key[-4:]}",
        "revoked": False,
    })

    # Return raw key once only; never store or log plaintext keys.
    return APIKeyResponse(api_key=raw_key, key_hint=f"ado_...{raw_key[-4:]}")
```

### 흐름 4: MCP Tool → API Gateway

```python
def mcp_tool_adaptorch_run(payload: dict) -> dict:
    # Read token from environment only, never from MCP tool arguments.
    token = os.environ["ADAPTORCH_CONTROL_PLANE_TOKEN"]
    base_url = os.environ.get(
        "ADAPTORCH_CONTROL_PLANE_BASE_URL",
        "https://adaptorch.com",
    )

    response = httpx.post(
        f"{base_url}/v1/runs",
        json=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        timeout=30.0,
    )

    if response.status_code == 401:
        raise MCPToolError("INVALID_TOKEN — regenerate at adaptorch.com/app/signup")

    return response.json()
```

## 3. Dashboard 연결 파이프라인

```text
User Action              Frontend                    Backend                   Storage
──────────────────────────────────────────────────────────────────────────────────────
Sign Up          →  /app/signup (React)    →  Auth Provider          →  user store
Create API Key   →  Dashboard > Settings   →  POST /v1/settings      →  hashed key store
                                                        │
                                              sha256(key) only, raw key shown once
                                                        │
Submit Run       →  (AI Agent via MCP)      →  POST /v1/runs          →  run store
                                │                           │              │
                    ADAPTORCH_CONTROL       verify token       telemetry & snapshots
                    _PLANE_TOKEN            route topology
                                │                           │              │
Dashboard View   →  React KPI cards         →  GET /v1/dashboard/kpi  →  run aggregates
                   React charts             →  GET /v1/dashboard/run-series
                   React model-usage        →  GET /v1/dashboard/model-usage
                                                                      →  usage counters
```

## 4. 품질 게이트

```bash
uv run ruff check packages/adaptorch-mcp packages/adaptorch-client packages/adaptorch-cli
uv run mypy
uv run make test
uv run python scripts/check_public_wheels.py --package adaptorch adaptorch-client adaptorch-cli adaptorch-mcp
```

## 5. 보안 경계

| 경계 | 규칙 |
|------|------|
| API Key raw 값 | 발급 시 1회만 노출, sha256 해시만 저장 |
| JWT secret | 서버 환경 변수로만 주입, 코드 저장 금지 |
| 로그 | 키 원문/해시/토큰 미로깅 |
| MCP args | 토큰은 env에서만 주입, CLI args 금지 |
| HTTP auth | `hmac.compare_digest()` 상수시간 비교 |
| Control plane | 5s timeout + abort, 실패 시 502 반환 |
