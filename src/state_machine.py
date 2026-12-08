from enum import Enum


class RentalStatus(str, Enum):
    PENDING_PAYMENT = "PendingPayment"
    RESERVED = "Reserved"
    ACTIVE = "Active"
    RETURNED = "Returned"
    OVERDUE = "Overdue"
    CANCELLED = "Cancelled"


TRANSITIONS: dict[tuple[RentalStatus, str], RentalStatus | None] = {
    (RentalStatus.PENDING_PAYMENT, "confirmPayment"): RentalStatus.RESERVED,
    (RentalStatus.PENDING_PAYMENT, "paymentTimeout"): RentalStatus.CANCELLED,
    (RentalStatus.PENDING_PAYMENT, "cancelByCustomer"): RentalStatus.CANCELLED,
    (RentalStatus.RESERVED, "confirmPayment"): None,  # F1: idempotent duplicate webhook
    (RentalStatus.RESERVED, "cancelByCustomer"): RentalStatus.CANCELLED,
    (RentalStatus.RESERVED, "issueGear"): RentalStatus.ACTIVE,
    (RentalStatus.ACTIVE, "dueDatePassed"): RentalStatus.OVERDUE,
    (RentalStatus.ACTIVE, "returnGear"): RentalStatus.RETURNED,
    (RentalStatus.OVERDUE, "returnGear"): RentalStatus.RETURNED,
}


def apply_transition(current: RentalStatus, event: str) -> RentalStatus:
    """Resolve state transition in one place according to the Lab 3 state-event table."""
    if (current, event) not in TRANSITIONS:
        raise ValueError(f"Transition '{event}' is not allowed from state '{current.value}'")
    next_state = TRANSITIONS[(current, event)]
    return current if next_state is None else next_state