# pantry/lookup.py (excerpt)
import yaml


def find_item(name, items_path="data/items.yaml"):
    items = yaml.safe_load(open(items_path))
    for it in items:
        if it["name"] == name:          # exact, case-sensitive match
            return it
    return None


def write_lot(args, kind):
    item = find_item(args.item)
    if item is None:
        # an unknown name creates the item on the fly, copying category/aisle/owner from the most recent item
        item = create_item_like_last(args.item)
    ...
