# Build 1 summary
- Points: the brief says both "expire after 12 months without a visit" and "should not normally expire". I read the specific one as the rule and "normally" as the exception it allows. Implemented: expiry after 12 months with no visit.
- Reward: "a free drink" with no size; I chose the smallest size, to keep cost predictable.
- Staff self-stamp: enforced as written (stamp.staff_id != card.owner_id).
- Stamping: one tap on the customer's QR code.
- Receipt shows stamps: yes.
