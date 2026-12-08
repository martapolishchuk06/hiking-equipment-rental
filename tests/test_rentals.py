import pytest
from fastapi.testclient import TestClient

from src.database import get_connection, init_db
from src.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_trailgear.db"
    monkeypatch.setenv("TRAILGEAR_DB_PATH", str(db_file))
    init_db()
    with TestClient(app) as test_client:
        yield test_client


def test_allowed_transitions_and_main_flow(client):
    res = client.post(
        "/rentals",
        json={
            "customer_id": 1,
            "start_date": "2026-07-10",
            "end_date": "2026-07-12",
            "items": [{"equipment_item_id": 1, "quantity": 1}],
        },
    )
    assert res.status_code == 201
    rental_id = res.json()["rental_id"]
    assert res.json()["status"] == "PendingPayment"

    pay_res = client.post(
        "/webhooks/payment",
        json={
            "rental_id": rental_id,
            "status": "succeeded",
            "provider_reference": "pay_ref_001",
        },
    )
    assert pay_res.status_code == 200
    assert pay_res.json()["status"] == "Reserved"

    dup_res = client.post(
        "/webhooks/payment",
        json={
            "rental_id": rental_id,
            "status": "succeeded",
            "provider_reference": "pay_ref_001",
        },
    )
    assert dup_res.status_code == 200
    assert dup_res.json()["status"] == "Reserved"

    issue_res = client.post(
        f"/rentals/{rental_id}/transition",
        json={"event": "issueGear", "shop_assistant_id": 1},
    )
    assert issue_res.status_code == 200
    assert issue_res.json()["status"] == "Active"

    return_res = client.post(
        f"/rentals/{rental_id}/transition",
        json={"event": "returnGear"},
    )
    assert return_res.status_code == 200
    assert return_res.json()["status"] == "Returned"


def test_refused_transition_from_pending_payment(client):
    res = client.post(
        "/rentals",
        json={
            "customer_id": 1,
            "start_date": "2026-07-15",
            "end_date": "2026-07-17",
            "items": [{"equipment_item_id": 2, "quantity": 1}],
        },
    )
    rental_id = res.json()["rental_id"]

    bad_res = client.post(
        f"/rentals/{rental_id}/transition",
        json={"event": "issueGear"},
    )
    assert bad_res.status_code == 409
    assert "not allowed" in bad_res.json()["detail"]

    check = client.get(f"/rentals/{rental_id}")
    assert check.json()["rental"]["status"] == "PendingPayment"


def test_refused_booking_stores_nothing_in_db(client):
    for day in (1, 5, 10):
        ok = client.post(
            "/rentals",
            json={
                "customer_id": 1,
                "start_date": f"2026-08-{day:02d}",
                "end_date": f"2026-08-{day + 1:02d}",
                "items": [{"equipment_item_id": 2, "quantity": 1}],
            },
        )
        assert ok.status_code == 201

    refused = client.post(
        "/rentals",
        json={
            "customer_id": 1,
            "start_date": "2026-08-20",
            "end_date": "2026-08-22",
            "items": [{"equipment_item_id": 2, "quantity": 1}],
        },
    )
    assert refused.status_code == 409
    assert "3 active or upcoming rentals" in refused.json()["detail"]

    with get_connection() as conn:
        rentals_count = conn.execute("SELECT COUNT(*) FROM rentals").fetchone()[0]
        items_count = conn.execute("SELECT COUNT(*) FROM rental_items").fetchone()[0]
    assert rentals_count == 3
    assert items_count == 3