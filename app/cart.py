# корзина заказа
from dataclasses import dataclass
from decimal import Decimal


@dataclass
class CartLine:
    product_variant_id: int
    product_name: str
    manufacturer: str
    variant_name: str
    unit_price: Decimal
    quantity: int
    stock: int

    @property
    def line_total(self):
        return self.unit_price * self.quantity


class Cart:
    def __init__(self):
        self.lines = []

    def is_empty(self):
        return not self.lines

    def find_line(self, product_variant_id):
        for line in self.lines:
            if line.product_variant_id == product_variant_id:
                return line
        return None

    def get_quantity(self, product_variant_id):
        line = self.find_line(product_variant_id)
        if line is None:
            return 0
        return line.quantity

    def add_line(self, new_line):
        # одно исполнение в заказе только одной строкой
        existing_line = self.find_line(new_line.product_variant_id)
        if existing_line is None:
            self.lines.append(new_line)
            return
        existing_line.quantity += new_line.quantity
        existing_line.stock = new_line.stock

    def set_quantity(self, product_variant_id, quantity):
        line = self.find_line(product_variant_id)
        if line is not None:
            line.quantity = quantity

    def remove_line(self, product_variant_id):
        self.lines = [
            line
            for line in self.lines
            if line.product_variant_id != product_variant_id
        ]

    def clear(self):
        self.lines = []

    def get_total(self):
        return sum((line.line_total for line in self.lines), Decimal("0"))
