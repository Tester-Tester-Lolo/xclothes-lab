"""Version 3: a refactor that forgot to commit one file."""
from stock_rules import LOW_STOCK  # stock_rules.py was never added to git


def to_item(row):
    pid, name, price_egp, stock = row
    item = {"id": pid, "name": name, "price_egp": price_egp, "stock": stock}
    if stock < LOW_STOCK:
        item["badge"] = f"Only {stock} left"
    return item
