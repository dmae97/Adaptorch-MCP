# Authenticated PESCO routing advice

This document records the routing contract and local evidence, not a production
deployment or package-publication claim. Routing release versions:
`adaptorch-client 0.1.7`, `adaptorch-cli 0.1.7`, `adaptorch-mcp 0.6.2`.
Install the matching client and wrapper wheels together when testing locally.

## One engine, three entry points

The public packages do not contain the private routing engine. They use the existing
key-authenticated `POST /v1/mcp` endpoint and its `adaptorch_route_topology` tool.
The hosted engine owns DAG validation, topology selection, stages, PESCO policy and
cost advice. No run, provider request, BYOK header or monthly quota debit is created.
A missing, invalid or revoked tenant key is refused even for routing advice.

CLI:

```sh
adaptorchctl route --file dag.json
# Or: adaptorchctl route --file - < dag.json
```

`dag.json` is a routing argument object, not a run submission:

```json
{
  "subtasks": [
    {"id": "inspect", "description": "Inspect the input"},
    {"id": "verify", "description": "Verify the result"}
  ],
  "dependencies": [{"from": "inspect", "to": "verify"}],
  "prefer_ensemble_singleton": false
}
```

SDK (credentials are resolved by the caller, not included in the DAG):

```python
import os
from adaptorch_client import AdaptOrchClient, ClientConfig

with AdaptOrchClient(ClientConfig(
    api_url="https://adaptorch.com",
    api_key=os.environ["ADAPTORCH_API_KEY"],
)) as client:
    advice = client.route_topology({
        "subtasks": [{"id": "inspect", "description": "Inspect the input"}],
        "prefer_ensemble_singleton": False,
    })
    print(advice.topology)
    print(advice.to_payload())
```

Thin MCP advertises the optional route tool in offline discovery and forwards calls
only with configured credentials. Discovery without credentials never executes the
router. Live `tools/list` still reflects the service, so an older deployment may not
expose this tool. The unpublished legacy in-process remote profile remains restricted;
it does not gain a local routing oracle. The full native profile is unchanged.

## Bounds and reasoning evidence

- At most 256 subtasks and 4,096 dependency entries. DAG edges, cycles and references
  remain the native engine's responsibility. Inputs cannot supply `pesco_policy`,
  alpha allocation, local paths, verification commands or execution approval.
- The SDK defaults omitted `prefer_ensemble_singleton` to `false`. Explicit caller
  preferences remain respected. Replication advice never itself launches replication.
- `reason` explains the structural route. Optional `pesco.checks` records evaluated
  guards in order and stops at the first refusal. It is a decision trace, not private
  model chain-of-thought or an additional model call.
- A scope-matched local policy can additionally report aggregate panel counts,
  minimum log-evidence slack, known cost headroom and latency headroom. Unknown
  evidence stays null or absent. Tenant IDs, raw outcomes and group names are omitted.
- `execution_authorized`, `alpha_spent_by_route` and `is_correctness_proof` stay
  `false`. The public DTO rejects conflicting selected topologies or an affirmative
  authority/proof flag. Cost advice retains its separate estimate-only claim boundary.
- Without a qualified trusted-local policy, the existing route stays in place and
  `state` is `incumbent_no_policy`. Synthetic tests do not create a production policy.

## Authentication hardening and remaining limits

The native hosted MCP handler rejects repeated `Authorization` or `X-API-Key`
headers and requests carrying both credentials. A malformed bearer cannot fall back
to a valid secondary key. Both `/mcp` and `/v1/mcp` are covered. Credentials are
validated before tool dispatch, and refusal responses never echo them. This closes
credential-selection ambiguity; it is not evidence that an unauthenticated caller
could previously mint a valid key or access another tenant.

Offline tests exercise the hosted application boundary, SDK HTTP transport, CLI
subprocess and thin MCP facade using loopback HTTP fixtures. No production probing,
operator secrets, provider calls, deployment or task creation are required. Full
penetration testing and deployed ingress behavior remain unverified.

## Verification boundary

Public packages (`adaptorch-client`, `adaptorch-cli`, `adaptorch-mcp`, and the
code-free `adaptorch` meta-package) are verified with offline unit tests, the
public wheel and sdist gate (`scripts/check_public_wheels.py`), and installed-wheel
tests without bundling private engine code or test suites. Local validation does
not authorize bypassing release approvals or production deployment gates.
