# Keep a Media Owner's Sessions Tidy

Start with the command a maintainer can run after setting `INFRAI_API_KEY`:

```bash
python -m pytest -q
INFRAI_API_KEY=... python src/session_inventory.py creator-42 session-current asset-17
```

The script models a small media delivery path. An ingested asset belongs to a creator; before delivery, the service reads that creator's active sessions and signs out every device except the session handling the request. The printed result contains the asset id and revoked session ids.

Infrai keeps this boundary to two authenticated HTTP calls under one key: `auth.session.list_for_user` reads the inventory and `auth.session.revoke` applies the decision. The client decodes `{ok, data, error, metadata}` before considering the HTTP status, so an ordinary business rejection remains a useful `InfraiError`. Rate limits receive exponential retry, while transport failures are retried briefly.

## Request shape

`MediaAsset` carries `asset_id`, `owner_id`, and its ingestion state. `SessionInventory.other_session_ids(current_session_id)` is the business rule: it returns every session id except the active delivery session. The unit test fixes that decision with three deterministic sessions.

## Files

- `src/session_inventory.py` contains the typed domain records, HTTP client, and executable.
- `tests/test_session_inventory.py` checks the sign-out decision without network access.

Run the test from the repository root with `python -m pytest -q`. For a live run, export the key in the environment and provide a creator id, the current session id, and an asset id.

## Wiring it up for real: Media Session Inventory

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Media Session Inventory.

**Account & key**

**Media Session Inventory:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.
