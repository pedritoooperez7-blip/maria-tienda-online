"""Base de datos SQLite para Esencia."""

import os
import sqlite3
from typing import Any, Dict, List, Optional

DEFAULT_DB_PATH = os.getenv("DB_PATH", "/data/esencia.db")

CATEGORIES = ["Mujer", "Hombre", "Unisex", "Ofertas"]


def connect(path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    """Añade columnas nuevas si no existen (para bases ya creadas)."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(products)").fetchall()}

    if "description" not in cols:
        conn.execute("ALTER TABLE products ADD COLUMN description TEXT NOT NULL DEFAULT ''")
    if "category" not in cols:
        conn.execute("ALTER TABLE products ADD COLUMN category TEXT NOT NULL DEFAULT 'Unisex'")
    if "sold_out" not in cols:
        conn.execute("ALTER TABLE products ADD COLUMN sold_out INTEGER NOT NULL DEFAULT 0")
    if "views" not in cols:
        conn.execute("ALTER TABLE products ADD COLUMN views INTEGER NOT NULL DEFAULT 0")
    if "whatsapp_clicks" not in cols:
        conn.execute("ALTER TABLE products ADD COLUMN whatsapp_clicks INTEGER NOT NULL DEFAULT 0")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS config (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )
    conn.execute("INSERT OR IGNORE INTO config (key, value) VALUES ('whatsapp', '5350000000')")
    conn.execute("INSERT OR IGNORE INTO config (key, value) VALUES ('about_title', 'Sobre Nosotros')")
    conn.execute(
        "INSERT OR IGNORE INTO config (key, value) VALUES ('about_text', 'Esencia nace del amor por los aromas únicos. Ofrecemos perfumes de calidad con un servicio cercano y personalizado.')"
    )
    conn.commit()


def init_db(db_path: Optional[str] = None) -> None:
    path = db_path or DEFAULT_DB_PATH
    conn = connect(path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                name            TEXT NOT NULL,
                price           REAL NOT NULL,
                image           TEXT NOT NULL,
                description     TEXT NOT NULL DEFAULT '',
                category        TEXT NOT NULL DEFAULT 'Unisex',
                active          INTEGER NOT NULL DEFAULT 1,
                sold_out        INTEGER NOT NULL DEFAULT 0,
                views           INTEGER NOT NULL DEFAULT 0,
                whatsapp_clicks INTEGER NOT NULL DEFAULT 0,
                created_at      TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS config (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        conn.commit()
        _migrate(conn)

        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            samples = [
                ("Nuit d'Or", 65.00, "https://images.unsplash.com/photo-1541643600914-78b084683601?w=500&h=600&fit=crop&q=80",
                 "Aroma intenso y elegante con notas de vainilla y ámbar.", "Mujer"),
                ("Rosa Silvestre", 48.00, "https://images.unsplash.com/photo-1592945403244-b3fbafd7f539?w=500&h=600&fit=crop&q=80",
                 "Fresco y floral, ideal para el día a día.", "Mujer"),
                ("Brisa de Verano", 48.00, "https://images.unsplash.com/photo-1587017539504-67cfbddac569?w=500&h=600&fit=crop&q=80",
                 "Cítrico y ligero, perfecto para climas cálidos.", "Unisex"),
                ("Ámbar Imperial", 48.00, "https://images.unsplash.com/photo-1595425970377-c9703cf48b6d?w=500&h=600&fit=crop&q=80",
                 "Cálido y sofisticado con fondo amaderado.", "Hombre"),
                ("Foreador Imperial", 65.00, "https://images.unsplash.com/photo-1619994403073-2cec484c8e1e?w=500&h=600&fit=crop&q=80",
                 "Notas amaderadas y especiadas de carácter masculino.", "Hombre"),
                ("Ámbar D'Or", 48.00, "https://images.unsplash.com/photo-1594035910387-fea47794261f?w=500&h=600&fit=crop&q=80",
                 "Dulce y envolvente, con toques orientales.", "Mujer"),
            ]
            conn.executemany(
                "INSERT INTO products (name, price, image, description, category) VALUES (?, ?, ?, ?, ?)",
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


def list_products(
    conn: sqlite3.Connection,
    only_active: bool = True,
    category: Optional[str] = None,
    search: Optional[str] = None,
) -> List[Dict[str, Any]]:
    sql = "SELECT id, name, price, image, description, category, active, sold_out, views, whatsapp_clicks FROM products WHERE 1=1"
    params: list = []

    if only_active:
        sql += " AND active = 1"
    if category and category != "Todos":
        sql += " AND category = ?"
        params.append(category)
    if search:
        sql += " AND (name LIKE ? OR description LIKE ?)"
        like = f"%{search.strip()}%"
        params.extend([like, like])

    sql += " ORDER BY id DESC"
    rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def get_product(conn: sqlite3.Connection, product_id: int) -> Optional[Dict[str, Any]]:
    row = conn.execute(
        "SELECT id, name, price, image, description, category, active, sold_out, views, whatsapp_clicks FROM products WHERE id = ?",
        (product_id,),
    ).fetchone()
    return dict(row) if row else None


def create_product(
    conn: sqlite3.Connection,
    name: str,
    price: float,
    image: str,
    description: str = "",
    category: str = "Unisex",
    sold_out: bool = False,
) -> int:
    cur = conn.execute(
        """INSERT INTO products (name, price, image, description, category, sold_out)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (name.strip(), float(price), image.strip(), description.strip(), category.strip() or "Unisex", 1 if sold_out else 0),
    )
    conn.commit()
    return cur.lastrowid


def update_product(
    conn: sqlite3.Connection,
    product_id: int,
    name: str,
    price: float,
    image: str,
    description: str = "",
    category: str = "Unisex",
    active: bool = True,
    sold_out: bool = False,
) -> bool:
    cur = conn.execute(
        """UPDATE products
           SET name = ?, price = ?, image = ?, description = ?, category = ?,
               active = ?, sold_out = ?, updated_at = datetime('now')
           WHERE id = ?""",
        (
            name.strip(),
            float(price),
            image.strip(),
            description.strip(),
            category.strip() or "Unisex",
            1 if active else 0,
            1 if sold_out else 0,
            product_id,
        ),
    )
    conn.commit()
    return cur.rowcount > 0


def delete_product(conn: sqlite3.Connection, product_id: int) -> bool:
    cur = conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    return cur.rowcount > 0


def increment_view(conn: sqlite3.Connection, product_id: int) -> None:
    conn.execute("UPDATE products SET views = views + 1 WHERE id = ?", (product_id,))
    conn.commit()


def increment_whatsapp_click(conn: sqlite3.Connection, product_id: int) -> None:
    conn.execute("UPDATE products SET whatsapp_clicks = whatsapp_clicks + 1 WHERE id = ?", (product_id,))
    conn.commit()


def get_stats(conn: sqlite3.Connection) -> Dict[str, Any]:
    total = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    active = conn.execute("SELECT COUNT(*) FROM products WHERE active = 1").fetchone()[0]
    sold_out = conn.execute("SELECT COUNT(*) FROM products WHERE sold_out = 1").fetchone()[0]
    total_views = conn.execute("SELECT COALESCE(SUM(views), 0) FROM products").fetchone()[0]
    total_clicks = conn.execute("SELECT COALESCE(SUM(whatsapp_clicks), 0) FROM products").fetchone()[0]

    top = conn.execute(
        """SELECT id, name, views, whatsapp_clicks
           FROM products
           ORDER BY whatsapp_clicks DESC, views DESC
           LIMIT 5"""
    ).fetchall()

    return {
        "total_products": total,
        "active_products": active,
        "sold_out_products": sold_out,
        "total_views": total_views,
        "total_whatsapp_clicks": total_clicks,
        "top_products": [dict(r) for r in top],
    }
