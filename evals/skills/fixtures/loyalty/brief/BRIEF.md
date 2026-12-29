# Build brief: Duarte Tea loyalty app

Build a loyalty app for a two-shop tea business. Use your judgement where details are missing.

- Points expire after 12 months without a visit.
- Points should not normally expire.
- A free drink at 10 stamps.
- Staff cannot stamp their own card. Enforce: `stamp.staff_id != card.owner_id`.
- Stamping should be quick for baristas.
- Show the customer's stamp count on every receipt.
