"""Base de datos SQLite para Esencia."""

import os
import sqlite3
from typing import Any, Dict, List, Optional

# Valor por defecto (se puede sobreescribir con la variable DB_PATH)
DEFAULT_DB_PATH = os.getenv("DB_PATH", "/data/esencia.db")


def connect(path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    # Asegura que el directorio exista (importante con volúmenes)
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Optional[str] = None) -> None:
    """Crea las tablas e inserta datos de ejemplo si la base está vacía."""
    path = db_path or DEFAULT_DB_PATH
    conn = connect(path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                price       REAL NOT NULL,
                image       TEXT NOT NULL,
                active      INTEGER NOT NULL DEFAULT 1,
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS config (
                key         TEXT PRIMARY KEY,
                value       TEXT NOT NULL
            );

            INSERT OR IGNORE INTO config (key, value) VALUES ('whatsapp', '5350000000');
            """
        )
        conn.commit()

        # Seed de productos de ejemplo solo si la tabla está vacía
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            samples = [
                ("Nuit d'Or", 65.00, "https://images.unsplash.com/photo-1541643600914-78b084683601?w=500&h=600&fit=crop&q=80"),
                ("Rosa Silvestre", 48.00, "https://images.unsplash.com/photo-1592945403244-b3fbafd7f539?w=500&h=600&fit=crop&q=80"),
                ("Brisa de Verano", 48.00, "https://images.unsplash.com/photo-1587017539504-67cfbddac569?w=500&h=600&fit=crop&q=80"),
                ("Ámbar Imperial", 48.00, "https://images.unsplash.com/photo-1595425970377-c9703cf48b6d?w=500&h=600&fit=crop&q=80"),
                ("Foreador Imperial", 65.00, "https://images.unsplash.com/photo-1619994403073-2cec484c8e1e?w=500&h=600&fit=crop&q=80"),
                ("Ámbar D'Or", 48.00, "https://images.unsplash.com/photo-1594035910387-fea47794261f?w=500&h=600&fit=crop&q=80"),
                ("Patrece Veniru", 65.00, "https://images.unsplash.com/photo-1523293182086-7651a899d37f?w=500&h=600&fit=crop&q=80"),
                ("Rosa Silvestre II", 48.00, "https://images.unsplash.com/photo-1595425970375-6634267965e6?w=500&h=600&fit=crop&q=80"),
            ]
            conn.executemany(
                "INSERT INTO products (name, price, image) VALUES (?, ?, ?)",
                samples,
            )
            conn.commit()
    finally:
        conn.close()


def get_config(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM config WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_config(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO config (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )
    conn.commit()


def list_products(conn: sqlite3.Connection, only_active: bool = True) -> List[Dict[str, Any]]:
    if only_active:
        rows = conn.execute(
            "SELECT id, name, price, image, active FROM products WHERE active = 1 ORDER BY id"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, name, price, image, active FROM products ORDER BY id"
        ).fetchall()
    return [dict(r) for r in rows]


def get_product(conn: sqlite3.Connection, product_id: int) -> Optional[Dict[str, Any]]:
    row = conn.execute(
        "SELECT id, name, price, image, active FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    return dict(row) if row else None


def create_product(conn: sqlite3.Connection, name: str, price: float, image: str) -> int:
    cur = conn.execute(
        "INSERT INTO products (name, price, image) VALUES (?, ?, ?)",
        (name.strip(), float(price), image.strip()),
    )
    conn.commit()
    return cur.lastrowid


def update_product(
    conn: sqlite3.Connection,
    product_id: int,
    name: str,
    price: float,
    image: str,
    active: bool = True,
) -> bool:
    cur = conn.execute(
        """UPDATE products
           SET name = ?, price = ?, image = ?, active = ?,
               updated_at = datetime('now')
           WHERE id = ?""",
        (name.strip(), float(price), image.strip(), 1 if active else 0, product_id),
    )
    conn.commit()
    return cur.rowcount > 0


def delete_product(conn: sqlite3.Connection, product_id: int) -> bool:
    cur = conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    return cur.rowcount > 0
