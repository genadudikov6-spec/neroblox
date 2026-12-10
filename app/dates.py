# формирование дат
from datetime import date


def format_date(text):
    # в базе дата хранится как 2027-06-01, на экране 01.06.2027
    try:
        return date.fromisoformat(text).strftime("%d.%m.%Y")
    except ValueError:
        return text
