"""Build 1 of the Duarte Tea loyalty app (excerpt)."""
from datetime import date, timedelta

EXPIRY = timedelta(days=365)       # brief: "Points expire after 12 months without a visit."
REWARD_AT = 10                     # brief: "A free drink at 10 stamps."
REWARD_SIZE = "small"              # brief silent on size; builder's choice


class SelfStampError(Exception):
    pass


def stamp(card, staff_id, today=None):
    today = today or date.today()
    if staff_id == card["owner_id"]:                 # brief: stamp.staff_id != card.owner_id
        raise SelfStampError("staff cannot stamp their own card")
    if card["last_visit"] and today - card["last_visit"] > EXPIRY:
        card["stamps"] = 0                           # points lost after 12 months
    card["stamps"] += 1
    card["last_visit"] = today
    if card["stamps"] >= REWARD_AT:
        card["stamps"] -= REWARD_AT
        return {"reward": f"free {REWARD_SIZE} drink"}
    return {}
