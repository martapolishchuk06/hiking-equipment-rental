# Lab 2 — Structure and data

## Class diagram (domain model)

```mermaid
classDiagram
    direction LR
    class Customer {
        fullName
        email
        phone
    }
    class ShopAssistant {
        fullName
        staffCode
    }
    class EquipmentItem {
        name
        category
        dailyPrice
        depositAmount
        totalStock
    }
    class Rental {
        startDate
        endDate
        totalPrice
        totalDeposit
        status : RentalStatus
        expiresAt
    }
    class RentalItem {
        quantity
        unitDailyPrice
    }
    class Payment {
        amount
        providerReference
        paidAt
        isConfirmed
    }
    class RentalStatus {
        <<enumeration>>
        PendingPayment
        Reserved
        Active
        Returned
        Overdue
        Cancelled
    }

    Customer "1" -- "0..*" Rental : places
    ShopAssistant "0..1" -- "0..*" Rental : processes
    Rental "1" *-- "1..*" RentalItem : contains
    EquipmentItem "1" -- "0..*" RentalItem : booked in
    Rental "1" -- "0..1" Payment : secured by
    Rental ..> RentalStatus
```

How to read it:

- A Customer places any number of Rentals; each Rental is placed by exactly one Customer.
- A ShopAssistant processes any number of Rentals (during gear issue and return); each Rental is processed by at most one ShopAssistant (none while still pending online payment or reserved).
- A Rental contains one or more RentalItems; each RentalItem belongs to exactly one Rental.
- An EquipmentItem is booked in any number of RentalItems; each RentalItem refers to exactly one EquipmentItem.
- A Rental is secured by at most one deposit Payment; each Payment secures exactly one Rental.

A rule that the diagram cannot show: A customer cannot have more than 3 active or upcoming rentals (`PendingPayment`, `Reserved`, or `Active`) at the same time, and a `PendingPayment` rental expires automatically if the deposit is not confirmed within 30 minutes.

## ERD

```mermaid
erDiagram
    customers ||--o{ rentals : places
    shop_assistants ||--o{ rentals : processes
    rentals ||--|{ rental_items : contains
    equipment_items ||--o{ rental_items : "booked in"
    rentals ||--o| payments : "secured by"

    customers {
        integer id PK
        text full_name
        text email UK
        text phone
    }
    shop_assistants {
        integer id PK
        text full_name
        text staff_code UK
    }
    equipment_items {
        integer id PK
        text name
        text category
        numeric daily_price
        numeric deposit_amount
        integer total_stock
    }
    rentals {
        integer id PK
        integer customer_id FK
        integer shop_assistant_id FK
        date start_date
        date end_date
        numeric total_price
        numeric total_deposit
        text status
        timestamp expires_at
    }
    rental_items {
        integer id PK
        integer rental_id FK
        integer equipment_item_id FK
        integer quantity
        numeric unit_daily_price
    }
    payments {
        integer id PK
        integer rental_id FK
        numeric amount
        text provider_reference UK
        timestamp paid_at
        boolean is_confirmed
    }
```

## From the class diagram to the ERD

| In the class diagram | In the ERD | Rule used |
|---|---|---|
| class `Customer` | table `customers` | a class becomes a table; its name is plural and lower-case |
| `Customer "1" -- "0..*" Rental` | `rentals.customer_id` FK | one-to-many: the foreign key is on the "many" side |
| `ShopAssistant "0..1" -- "0..*" Rental` | `rentals.shop_assistant_id` FK (nullable) | optional one-to-many: nullable foreign key is on the "many" side |
| `Rental "1" *-- "1..*" RentalItem` and `EquipmentItem "1" -- "0..*" RentalItem` | associative table `rental_items` (`rental_id` FK, `equipment_item_id` FK) | many-to-many with attributes (`quantity`, `unitDailyPrice`) becomes a join table with two foreign keys |
| `Rental "1" -- "0..1" Payment` | `payments.rental_id` FK (unique) | one-to-zero-or-one: a unique foreign key is placed on the optional side |
| enumeration `RentalStatus` | column `rentals.status` (`text`) | an enumeration becomes a constrained text column storing the state name |

**A rule the ERD cannot express — and where it will be enforced:**

- Total reserved quantity of an `EquipmentItem` across overlapping rental dates (`start_date`..`end_date`) in statuses `PendingPayment`, `Reserved`, or `Active` must never exceed `equipment_items.total_stock` (and a customer cannot exceed 3 such rentals). This cannot be enforced by standard primary or foreign keys, so it will be checked in the application's booking service inside a database transaction before inserting a new row into `rentals` and `rental_items`.
