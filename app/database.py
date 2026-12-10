"""бд"""
import sqlite3
from dataclasses import dataclass

import config


@dataclass
class CatalogItem:
    product_id: int
    article: str
    name: str
    category: str
    manufacturer: str
    material: str
    image_file: str
    base_price: float
    total_stock: int
    was_ordered_last_month: bool


CATALOG_QUERY = """
SELECT p.product_id,
       p.article,
       p.product_name,
       c.category_name,
       m.manufacturer_name,
       COALESCE(p.material, ''),
       p.image_file,
       p.base_price,
       COALESCE(SUM(pv.stock_quantity), 0) AS total_stock,
       EXISTS (
           SELECT 1
           FROM order_items oi
           JOIN orders o ON o.order_id = oi.order_id
           JOIN product_variants pv2
                ON pv2.product_variant_id = oi.product_variant_id
           WHERE pv2.product_id = p.product_id
             AND o.order_date BETWEEN ? AND ?
       ) AS was_ordered_last_month
FROM products p
JOIN subcategories s ON s.subcategory_id = p.subcategory_id
JOIN categories c ON c.category_id = s.category_id
JOIN manufacturers m ON m.manufacturer_id = p.manufacturer_id
LEFT JOIN product_variants pv ON pv.product_id = p.product_id
GROUP BY p.product_id
ORDER BY p.product_id
"""


def ensure_database():
    """создает файл бж из скрипта"""
    if config.DATABASE_FILE.exists():
        return
    script = config.DATABASE_SCRIPT.read_text(encoding="utf-8")
    connection = sqlite3.connect(config.DATABASE_FILE)
    try:
        connection.executescript(script)
    except sqlite3.Error:
        connection.close()
        config.DATABASE_FILE.unlink(missing_ok=True)
        raise
    connection.close()


def open_connection():
    connection = sqlite3.connect(config.DATABASE_FILE)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def load_catalog(period_start, period_end):
    ensure_database()
    connection = open_connection()
    try:
        rows = connection.execute(
            CATALOG_QUERY,
            (period_start.isoformat(), period_end.isoformat()),
        ).fetchall()
    finally:
        connection.close()
    return [
        CatalogItem(
            product_id=row[0],
            article=row[1],
            name=row[2],
            category=row[3],
            manufacturer=row[4],
            material=row[5],
            image_file=row[6] or "",
            base_price=row[7],
            total_stock=row[8],
            was_ordered_last_month=bool(row[9]),
        )
        for row in rows
    ]
