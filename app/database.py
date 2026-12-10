# бд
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
    description: str = ""


ROLE_ADMIN_ID = 1
ROLE_MANAGER_ID = 2
ROLE_CLIENT_ID = 3


@dataclass
class User:
    user_id: int
    last_name: str
    first_name: str
    patronymic: str
    login: str
    role_id: int
    role_name: str

    @property
    def full_name(self):
        parts = (self.last_name, self.first_name, self.patronymic)
        return " ".join(part for part in parts if part)

    @property
    def is_admin(self):
        return self.role_id == ROLE_ADMIN_ID

    @property
    def can_manage_orders(self):
        return self.role_id in (ROLE_ADMIN_ID, ROLE_MANAGER_ID)


@dataclass
class ProductVariant:
    product_variant_id: int
    variant_name: str
    stock_quantity: int


@dataclass
class OrderRow:
    order_id: int
    order_date: str
    client_name: str
    total: float


@dataclass
class OrderItemRow:
    order_item_id: int
    product_variant_id: int
    product_name: str
    manufacturer: str
    variant_name: str
    quantity: int
    unit_price: float


class OrderError(Exception):
    """заказ нельзя оформить из за остатков"""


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
       ) AS was_ordered_last_month,
       COALESCE(p.description, '') AS description
FROM products p
JOIN subcategories s ON s.subcategory_id = p.subcategory_id
JOIN categories c ON c.category_id = s.category_id
JOIN manufacturers m ON m.manufacturer_id = p.manufacturer_id
LEFT JOIN product_variants pv ON pv.product_id = p.product_id
GROUP BY p.product_id
ORDER BY p.product_id
"""

USER_QUERY = """
SELECT u.user_id,
       u.last_name,
       u.first_name,
       COALESCE(u.patronymic, ''),
       u.login,
       u.role_id,
       r.role_name
FROM users u
JOIN roles r ON r.role_id = u.role_id
WHERE u.login = ? COLLATE NOCASE
"""

VARIANTS_QUERY = """
SELECT pv.product_variant_id,
       v.variant_name,
       pv.stock_quantity
FROM product_variants pv
JOIN variants v ON v.variant_id = pv.variant_id
WHERE pv.product_id = ?
ORDER BY pv.product_variant_id
"""


ORDERS_QUERY = """
SELECT o.order_id,
       o.order_date,
       u.last_name,
       u.first_name,
       COALESCE(u.patronymic, ''),
       ROUND(COALESCE(SUM(oi.quantity * oi.unit_price), 0), 2)
FROM orders o
JOIN users u ON u.user_id = o.client_id
LEFT JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY o.order_id
ORDER BY o.order_date DESC, o.order_id DESC
"""

ORDER_ITEMS_QUERY = """
SELECT oi.order_item_id,
       oi.product_variant_id,
       p.product_name,
       m.manufacturer_name,
       v.variant_name,
       oi.quantity,
       oi.unit_price
FROM order_items oi
JOIN product_variants pv
     ON pv.product_variant_id = oi.product_variant_id
JOIN products p ON p.product_id = pv.product_id
JOIN manufacturers m ON m.manufacturer_id = p.manufacturer_id
JOIN variants v ON v.variant_id = pv.variant_id
WHERE oi.order_id = ?
ORDER BY oi.order_item_id
"""

CLIENTS_QUERY = """
SELECT u.user_id,
       u.last_name,
       u.first_name,
       COALESCE(u.patronymic, ''),
       u.login,
       u.role_id,
       r.role_name
FROM users u
JOIN roles r ON r.role_id = u.role_id
WHERE u.role_id = ?
ORDER BY u.last_name, u.first_name
"""


def ensure_database():
    # создает файл бд из скрипта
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
            description=row[10],
        )
        for row in rows
    ]


def find_user_by_login(login):
    # возвращение ноне если юзера нету в бд
    ensure_database()
    connection = open_connection()
    try:
        row = connection.execute(USER_QUERY, (login,)).fetchone()
    finally:
        connection.close()
    if row is None:
        return None
    return User(*row)


def load_categories():
    ensure_database()
    connection = open_connection()
    try:
        rows = connection.execute(
            "SELECT category_name FROM categories ORDER BY category_name"
        ).fetchall()
    finally:
        connection.close()
    return [row[0] for row in rows]


def load_variants(product_id):
    # остатки товара после заказа
    ensure_database()
    connection = open_connection()
    try:
        rows = connection.execute(VARIANTS_QUERY, (product_id,)).fetchall()
    finally:
        connection.close()
    return [ProductVariant(*row) for row in rows]


def _describe_variant(connection, product_variant_id):
    row = connection.execute(
        """
        SELECT p.product_name, v.variant_name, pv.stock_quantity
        FROM product_variants pv
        JOIN products p ON p.product_id = pv.product_id
        JOIN variants v ON v.variant_id = pv.variant_id
        WHERE pv.product_variant_id = ?
        """,
        (product_variant_id,),
    ).fetchone()
    return row


def create_order(client_id, order_date, lines):
    # сохраняет заказ и списывает остатки
    if not lines:
        raise OrderError("Заказ пуст. Добавьте хотя бы одну позицию.")
    ensure_database()
    connection = open_connection()
    try:
        # при любой ошибке внутри with все изменения откатываются
        with connection:
            cursor = connection.execute(
                "INSERT INTO orders (order_date, client_id) VALUES (?, ?)",
                (order_date.isoformat(), client_id),
            )
            order_id = cursor.lastrowid
            for variant_id, quantity, unit_price in lines:
                _write_order_line(
                    connection, order_id, variant_id, quantity, unit_price
                )
    finally:
        connection.close()
    return order_id


def _write_order_line(connection, order_id, variant_id, quantity, unit_price):
    # условие stock >= quantity защищает остаток от ухода в минус
    updated = connection.execute(
        """
        UPDATE product_variants
        SET stock_quantity = stock_quantity - ?
        WHERE product_variant_id = ? AND stock_quantity >= ?
        """,
        (quantity, variant_id, quantity),
    )
    if updated.rowcount == 0:
        name, variant_name, available = _describe_variant(
            connection, variant_id
        )
        raise OrderError(
            f"Недостаточно товара «{name}» ({variant_name}): "
            f"сейчас в наличии {available} шт., а в заказе {quantity} шт. "
            "Уменьшите количество или удалите позицию из заказа."
        )
    connection.execute(
        """
        INSERT INTO order_items
            (order_id, product_variant_id, quantity, unit_price)
        VALUES (?, ?, ?, ?)
        """,
        (order_id, variant_id, quantity, unit_price),
    )


def load_clients():
    # оформление закзов клиентов
    ensure_database()
    connection = open_connection()
    try:
        rows = connection.execute(
            CLIENTS_QUERY, (ROLE_CLIENT_ID,)
        ).fetchall()
    finally:
        connection.close()
    return [User(*row) for row in rows]


def load_orders():
    ensure_database()
    connection = open_connection()
    try:
        rows = connection.execute(ORDERS_QUERY).fetchall()
    finally:
        connection.close()
    orders = []
    for row in rows:
        client_name = " ".join(part for part in row[2:5] if part)
        orders.append(OrderRow(row[0], row[1], client_name, row[5]))
    return orders


def load_order_items(order_id):
    ensure_database()
    connection = open_connection()
    try:
        rows = connection.execute(ORDER_ITEMS_QUERY, (order_id,)).fetchall()
    finally:
        connection.close()
    return [OrderItemRow(*row) for row in rows]


def update_order_date(order_id, new_date):
    ensure_database()
    connection = open_connection()
    try:
        with connection:
            updated = connection.execute(
                "UPDATE orders SET order_date = ? WHERE order_id = ?",
                (new_date.isoformat(), order_id),
            )
            if updated.rowcount == 0:
                raise OrderError("Заказ не найден. Возможно, он уже удалён.")
    finally:
        connection.close()


def delete_order_item(order_item_id):
    # удаляет позицию заказа и возврат колличества на склад
    ensure_database()
    connection = open_connection()
    try:
        with connection:
            row = connection.execute(
                """
                SELECT product_variant_id, quantity
                FROM order_items
                WHERE order_item_id = ?
                """,
                (order_item_id,),
            ).fetchone()
            if row is None:
                raise OrderError("Позиция не найдена. Возможно, она уже удалена.")
            _return_to_stock(connection, row[0], row[1])
            connection.execute(
                "DELETE FROM order_items WHERE order_item_id = ?",
                (order_item_id,),
            )
    finally:
        connection.close()


def delete_order(order_id):
    """удаляет заказ целиком и возвращает все позиции на склад"""
    ensure_database()
    connection = open_connection()
    try:
        with connection:
            rows = connection.execute(
                """
                SELECT product_variant_id, quantity
                FROM order_items
                WHERE order_id = ?
                """,
                (order_id,),
            ).fetchall()
            for variant_id, quantity in rows:
                _return_to_stock(connection, variant_id, quantity)
            connection.execute(
                "DELETE FROM order_items WHERE order_id = ?", (order_id,)
            )
            deleted = connection.execute(
                "DELETE FROM orders WHERE order_id = ?", (order_id,)
            )
            if deleted.rowcount == 0:
                raise OrderError("Заказ не найден. Возможно, он уже удалён.")
    finally:
        connection.close()


def _return_to_stock(connection, product_variant_id, quantity):
    connection.execute(
        """
        UPDATE product_variants
        SET stock_quantity = stock_quantity + ?
        WHERE product_variant_id = ?
        """,
        (quantity, product_variant_id),
    )
