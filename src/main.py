from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.database import get_connection, init_db
from src.state_machine import RentalStatus, apply_transition


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="TrailGear Rental API", lifespan=lifespan)


class RentalItemIn(BaseModel):
    equipment_item_id: int
    quantity: int = Field(gt=0)


class CreateRentalRequest(BaseModel):
    customer_id: int
    start_date: str
    end_date: str
    items: list[RentalItemIn] = Field(min_length=1)


class PaymentWebhookRequest(BaseModel):
    rental_id: int
    status: str
    provider_reference: str


class TransitionRequest(BaseModel):
    event: str
    shop_assistant_id: int | None = None


@app.post("/rentals", status_code=201)
def create_rental(payload: CreateRentalRequest):
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="end_date cannot be earlier than start_date")

    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = ?", (payload.customer_id,)
        ).fetchone()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")

        active_count = conn.execute(
            """
            SELECT COUNT(*) FROM rentals
            WHERE customer_id = ?
              AND status IN ('PendingPayment', 'Reserved', 'Active')
            """,
            (payload.customer_id,),
        ).fetchone()[0]

        if active_count >= 3:
            raise HTTPException(
                status_code=409,
                detail="Customer already has 3 active or upcoming rentals",
            )

        validated_items = []
        total_deposit = 0.0
        for item in payload.items:
            gear = conn.execute(
                "SELECT * FROM equipment_items WHERE id = ?",
                (item.equipment_item_id,),
            ).fetchone()
            if not gear:
                raise HTTPException(
                    status_code=404,
                    detail=f"Equipment item {item.equipment_item_id} not found",
                )

            reserved_qty = conn.execute(
                """
                SELECT COALESCE(SUM(ri.quantity), 0)
                FROM rental_items ri
                JOIN rentals r ON r.id = ri.rental_id
                WHERE ri.equipment_item_id = ?
                  AND r.status IN ('PendingPayment', 'Reserved', 'Active')
                  AND NOT (r.end_date < ? OR r.start_date > ?)
                """,
                (item.equipment_item_id, payload.start_date, payload.end_date),
            ).fetchone()[0]

            available_stock = gear["total_stock"] - reserved_qty
            if item.quantity > available_stock:
                raise HTTPException(
                    status_code=409,
                    detail=f"Insufficient stock for '{gear['name']}': requested {item.quantity}, available {available_stock}",
                )

            validated_items.append((gear, item.quantity))
            total_deposit += gear["deposit_amount"] * item.quantity

        expires_at = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
        cur = conn.execute(
            """
            INSERT INTO rentals (customer_id, shop_assistant_id, start_date, end_date, status, expires_at)
            VALUES (?, NULL, ?, ?, ?, ?)
            """,
            (
                payload.customer_id,
                payload.start_date,
                payload.end_date,
                RentalStatus.PENDING_PAYMENT.value,
                expires_at,
            ),
        )
        rental_id = cur.lastrowid

        for gear, qty in validated_items:
            conn.execute(
                """
                INSERT INTO rental_items (rental_id, equipment_item_id, quantity, unit_daily_price, unit_deposit_amount)
                VALUES (?, ?, ?, ?, ?)
                """,
                (rental_id, gear["id"], qty, gear["daily_price"], gear["deposit_amount"]),
            )

    return {
        "rental_id": rental_id,
        "status": RentalStatus.PENDING_PAYMENT.value,
        "expires_at": expires_at,
        "deposit_amount": total_deposit,
        "payment_url": f"https://payments.example.test/checkout/{rental_id}",
    }


@app.post("/webhooks/payment")
def payment_webhook(payload: PaymentWebhookRequest):
    with get_connection() as conn:
        rental = conn.execute(
            "SELECT * FROM rentals WHERE id = ?", (payload.rental_id,)
        ).fetchone()
        if not rental:
            raise HTTPException(status_code=404, detail="Rental not found")

        current_status = RentalStatus(rental["status"])
        event = "confirmPayment" if payload.status == "succeeded" else "paymentTimeout"

        try:
            new_status = apply_transition(current_status, event)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        if current_status == RentalStatus.PENDING_PAYMENT and new_status == RentalStatus.RESERVED:
            deposit = conn.execute(
                """
                SELECT COALESCE(SUM(quantity * unit_deposit_amount), 0)
                FROM rental_items WHERE rental_id = ?
                """,
                (payload.rental_id,),
            ).fetchone()[0]

            conn.execute(
                """
                INSERT INTO payments (rental_id, amount, provider_reference, paid_at, is_confirmed)
                VALUES (?, ?, ?, ?, 1)
                """,
                (
                    payload.rental_id,
                    deposit,
                    payload.provider_reference,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

        conn.execute(
            "UPDATE rentals SET status = ? WHERE id = ?",
            (new_status.value, payload.rental_id),
        )

    return {"rental_id": payload.rental_id, "status": new_status.value}


@app.post("/rentals/{rental_id}/transition")
def transition_rental(rental_id: int, payload: TransitionRequest):
    with get_connection() as conn:
        rental = conn.execute(
            "SELECT * FROM rentals WHERE id = ?", (rental_id,)
        ).fetchone()
        if not rental:
            raise HTTPException(status_code=404, detail="Rental not found")

        current_status = RentalStatus(rental["status"])
        try:
            new_status = apply_transition(current_status, payload.event)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        if payload.event == "issueGear":
            conn.execute(
                "UPDATE rentals SET status = ?, shop_assistant_id = ? WHERE id = ?",
                (new_status.value, payload.shop_assistant_id or 1, rental_id),
            )
        else:
            conn.execute(
                "UPDATE rentals SET status = ? WHERE id = ?",
                (new_status.value, rental_id),
            )

    return {"rental_id": rental_id, "status": new_status.value}


@app.get("/rentals/{rental_id}")
def get_rental(rental_id: int):
    with get_connection() as conn:
        rental = conn.execute(
            "SELECT * FROM rentals WHERE id = ?", (rental_id,)
        ).fetchone()
        if not rental:
            raise HTTPException(status_code=404, detail="Rental not found")

        items = conn.execute(
            "SELECT * FROM rental_items WHERE rental_id = ?", (rental_id,)
        ).fetchall()
        payment = conn.execute(
            "SELECT * FROM payments WHERE rental_id = ?", (rental_id,)
        ).fetchone()

    return {
        "rental": dict(rental),
        "items": [dict(row) for row in items],
        "payment": dict(payment) if payment else None,
    }