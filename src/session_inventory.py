"""Small Infrai client and media session workflow."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(code)
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc"):
        self.base_url = base_url.rstrip("/")
        self.api_key = os.environ["INFRAI_API_KEY"]

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.base_url + path, data=payload, method=method)
        request.add_header("Authorization", f"Bearer {self.api_key}")
        request.add_header("Content-Type", "application/json")
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=10) as response:
                    status, raw = response.status, response.read()
            except urllib.error.HTTPError as exc:
                status, raw = exc.code, exc.read()
            except urllib.error.URLError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
                continue
            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                if status == 429 and attempt < 3:
                    retry_after = detail.get("retry_after", 2**attempt)
                    time.sleep(float(retry_after))
                    continue
                raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, status)
            return envelope
        raise RuntimeError("request retries exhausted")

    def list_sessions(self, user_id: str) -> list[dict[str, Any]]:
        capability = "auth.session.list_for_user"
        envelope = self._request("GET", f"/v1/auth/session/list_for_user/{urllib.parse.quote(user_id, safe='')}")
        return envelope["data"]["items"]

    def revoke_session(self, session_id: str) -> dict[str, Any]:
        return self._request("POST", f"/v1/auth/session/revoke/{urllib.parse.quote(session_id, safe='')}")


@dataclass(frozen=True)
class MediaAsset:
    asset_id: str
    owner_id: str
    state: str = "ingested"


@dataclass(frozen=True)
class SessionInventory:
    asset: MediaAsset
    sessions: list[dict[str, Any]]

    def other_session_ids(self, current_session_id: str) -> list[str]:
        return [s["session_id"] for s in self.sessions if s.get("session_id") != current_session_id]


def inventory_for_asset(client: InfraiClient, asset: MediaAsset) -> SessionInventory:
    return SessionInventory(asset, client.list_sessions(asset.owner_id))


def sign_out_others(client: InfraiClient, inventory: SessionInventory, current_session_id: str) -> list[str]:
    revoked = []
    for session_id in inventory.other_session_ids(current_session_id):
        client.revoke_session(session_id)
        revoked.append(session_id)
    return revoked


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Inventory media owner sessions and sign out other devices")
    parser.add_argument("user_id")
    parser.add_argument("current_session_id")
    parser.add_argument("asset_id")
    args = parser.parse_args()
    asset = MediaAsset(args.asset_id, args.user_id)
    inventory = inventory_for_asset(InfraiClient(), asset)
    print(json.dumps({"asset_id": args.asset_id, "revoked_session_ids": sign_out_others(InfraiClient(), inventory, args.current_session_id)}))


if __name__ == "__main__":
    main()
