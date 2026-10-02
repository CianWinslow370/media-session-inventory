from session_inventory import InfraiClient, MediaAsset, SessionInventory, inventory_for_asset


def test_other_session_selection_keeps_active_device():
    inventory = SessionInventory(MediaAsset("asset-7", "user-3"), [
        {"session_id": "current"}, {"session_id": "tablet"}, {"session_id": "laptop"},
    ])
    assert inventory.other_session_ids("current") == ["tablet", "laptop"]


def test_inventory_decodes_list_for_user_envelope(monkeypatch):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    client = InfraiClient()
    monkeypatch.setattr(client, "_request", lambda method, path: {
        "ok": True,
        "data": {"items": [{"session_id": "current"}, {"session_id": "tablet"}]},
    })
    inventory = inventory_for_asset(client, MediaAsset("asset-7", "user-3"))
    assert inventory.other_session_ids("current") == ["tablet"]
