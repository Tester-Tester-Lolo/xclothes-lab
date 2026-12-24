"""How a product row becomes the JSON the shop shows. Version 1: no stock badge yet."""


def to_item(row):
    pid, name, price_egp, _stock = row
    return {"id": pid, "name": name, "price_egp": price_egp}
