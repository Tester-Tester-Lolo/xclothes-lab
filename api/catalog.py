"""Version 2: Nour's feature. Show a badge when stock is low."""
LOW_STOCK = 5


def to_item(row):
    pid, name, price_egp, stock = row
    item = {"id": pid, "name": name, "price_egp": price_egp, "stock": stock}
    if stock < LOW_STOCK:
        item["badge"] = f"Only {stock} left"
    return item
