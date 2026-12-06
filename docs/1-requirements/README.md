# Lab 1 — Requirements

## Use case diagram

![Use case diagram](use-case-diagram.svg)

Source: [use-case-diagram.puml](use-case-diagram.puml)

| Actor | Kind | What they want from the system |
|---|---|---|
| **Customer** | primary, a person | check available hiking gear and reserve equipment for specific dates |
| **Shop Assistant** | primary, a person | manage equipment inventory, issue reserved gear, and accept returns |
| **Payment Provider** | supporting, an external system | the system uses it to process online deposit payments and refunds |

## Use case specification: UC2 Reserve Equipment

| Field | Content |
|---|---|
| **Primary actor** | Customer |
| **Level** | user goal |
| **Precondition** | The customer is signed in. |
| **Success guarantee** | A rental with the status `Reserved` is stored for this customer and the selected equipment items, the deposit payment is confirmed, and the reserved units are blocked for the chosen rental dates. |

**Main success scenario**

1. Customer selects desired equipment items and specifies the rental start and end dates.
2. System checks availability for the chosen dates and calculates the total rental price and required deposit.
3. Customer confirms the reservation details and submits the booking request.
4. System checks that the customer has fewer than 3 active or upcoming rentals (`PendingPayment`, `Reserved`, or `Active`) and that all selected items have free units for the requested dates.
5. System stores the rental with the status `PendingPayment` and holds the items for 30 minutes.
6. System requests deposit payment processing from the Payment Provider.
7. Payment Provider confirms that the deposit payment succeeded.
8. System updates the rental status to `Reserved` and shows the confirmed reservation details to the customer.

**Extensions**

- **4a.** The customer already has 3 active or upcoming rentals (`PendingPayment`, `Reserved`, or `Active`):
  System refuses the reservation and informs the customer about the active rental limit. The use case ends.
- **4b.** One or more selected items are no longer available for the requested dates:
  System informs the customer which items are out of stock. The use case continues at step 1.
- **6a.** The Payment Provider declines the payment or does not respond within 30 minutes:
  System cancels the reservation (`Cancelled`) and releases the held equipment units. The use case ends.

**Words used above.** *Active or upcoming rental* — a rental in status `PendingPayment`, `Reserved`, or `Active`. *Free unit* — an equipment unit in stock that is not assigned to any active or upcoming rental overlapping with the requested dates.
