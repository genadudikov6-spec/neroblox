# расчет и подпись отстатка
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

import config


def get_previous_month_range(reference_date):
    # расчет первого и последнего дня
    first_day_of_current_month = reference_date.replace(day=1)
    last_day_of_previous_month = first_day_of_current_month - timedelta(days=1)
    first_day_of_previous_month = last_day_of_previous_month.replace(day=1)
    return first_day_of_previous_month, last_day_of_previous_month


def calculate_final_price(base_price, was_ordered_last_month):
    # цена товара в рублях
    price = Decimal(str(base_price))
    if was_ordered_last_month:
        return price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    discount_multiplier = Decimal(100 - config.DISCOUNT_PERCENT) / Decimal(100)
    discounted_price = price * discount_multiplier
    return discounted_price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def get_stock_label(total_stock):
    # много мала при меньше 5
    if total_stock > config.FEW_STOCK_LIMIT:
        return "много"
    return "мало"


def is_low_stock(total_stock):
    # подсвечивание карточки остатка
    return total_stock <= config.LOW_STOCK_HIGHLIGHT_LIMIT


def format_price(value):
    # формат цены
    text = f"{value:,.2f}"
    text = text.replace(",", "\u00a0").replace(".", ",")
    return f"{text}\u00a0руб."
