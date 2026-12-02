"""
Esencia - Tienda online de perfumes
Backend FastAPI + SQLite
"""

from __future__ import annotations

import os
from typing import List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db as _db

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADMIN_KEY = os.getenv("ADMIN_KEY", "esencia2026")

# Por defecto usa /data (carpeta del volumen en Railway).
# Si no existe el volumen, cae a la carpeta del proyecto.
DB_PATH = os.getenv("DB_PATH", "/data/esencia.db")

app = FastAPI(title="Esencia API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Modelos Pydantic
# ---------------------------------------------------------------------------

class ProductIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    price: float = Field(..., gt=0)
    image: str = Field(..., min_length=5)
    active: bool = True


class ProductOut(BaseModel):
    id: int
    name: str
    price: float
    image: str
    active: bool


class ConfigUpdate(BaseModel):
    whatsapp: str = Field(..., min_length=8, max_length=20)


class ConfigOut(BaseModel):
    whatsapp: str


# ---------------------------------------------------------------------------
# Helpers de autenticación admin
# ---------------------------------------------------------------------------

def require_admin(x_admin_key: Optional[str] = Header(None, alias="X-Admin-Key")):
    if not x_admin_key or x_admin_key != ADMIN_KEY:
        raise HTTPException(status_code=401, detail="Clave de administrador inválida")
    return True


def get_db():
    conn = _db.connect(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Eventos de arranque
# ---------------------------------------------------------------------------

@app.on_event("startup")
def on_startup():
    # Asegura que exista el directorio del volumen
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    _db.init_db(DB_PATH)


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "esencia"}


@app.get("/api/products", response_model=List[ProductOut])
def api_list_products(conn=Depends(get_db)):
    """Lista de productos activos (público)."""
    rows = _db.list_products(conn, only_active=True)
    return [
        ProductOut(
            id=r["id"],
            name=r["name"],
            price=r["price"],
            image=r["image"],
            active=bool(r["active"]),
        )
        for r in rows
    ]


@app.get("/api/config", response_model=ConfigOut)
def api_get_config(conn=Depends(get_db)):
    """Configuración pública (solo el número de WhatsApp)."""
    whatsapp = _db.get_config(conn, "whatsapp", "5350000000")
    return ConfigOut(whatsapp=whatsapp)


# ---------------------------------------------------------------------------
# API de administración (protegida)
# ---------------------------------------------------------------------------

@app.get("/api/admin/products", response_model=List[ProductOut])
def admin_list_products(_: bool = Depends(require_admin), conn=Depends(get_db)):
    rows = _db.list_products(conn, only_active=False)
    return [
        ProductOut(
            id=r["id"],
            name=r["name"],
            price=r["price"],
            image=r["image"],
            active=bool(r["active"]),
        )
        for r in rows
    ]


@app.post("/api/admin/products", response_model=ProductOut, status_code=201)
def admin_create_product(
    body: ProductIn,
    _: bool = Depends(require_admin),
    conn=Depends(get_db),
):
    pid = _db.create_product(conn, body.name, body.price, body.image)
    product = _db.get_product(conn, pid)
    return ProductOut(
        id=product["id"],
        name=product["name"],
        price=product["price"],
        image=product["image"],
        active=bool(product["active"]),
    )


@app.put("/api/admin/products/{product_id}", response_model=ProductOut)
def admin_update_product(
    product_id: int,
    body: ProductIn,
    _: bool = Depends(require_admin),
    conn=Depends(get_db),
):
    ok = _db.update_product(conn, product_id, body.name, body.price, body.image, body.active)
    if not ok:
        raise HTTPException(404, "Producto no encontrado")
    product = _db.get_product(conn, product_id)
    return ProductOut(
        id=product["id"],
        name=product["name"],
        price=product["price"],
        image=product["image"],
        active=bool(product["active"]),
    )


@app.delete("/api/admin/products/{product_id}")
def admin_delete_product(
    product_id: int,
    _: bool = Depends(require_admin),
    conn=Depends(get_db),
):
    ok = _db.delete_product(conn, product_id)
    if not ok:
        raise HTTPException(404, "Producto no encontrado")
    return {"ok": True}


@app.get("/api/admin/config", response_model=ConfigOut)
def admin_get_config(_: bool = Depends(require_admin), conn=Depends(get_db)):
    whatsapp = _db.get_config(conn, "whatsapp", "5350000000")
    return ConfigOut(whatsapp=whatsapp)


@app.put("/api/admin/config", response_model=ConfigOut)
def admin_update_config(
    body: ConfigUpdate,
    _: bool = Depends(require_admin),
    conn=Depends(get_db),
):
    clean = "".join(c for c in body.whatsapp if c.isdigit())
    if len(clean) < 8:
        raise HTTPException(400, "Número de WhatsApp inválido")
    _db.set_config(conn, "whatsapp", clean)
    return ConfigOut(whatsapp=clean)


# ---------------------------------------------------------------------------
# Servir el frontend
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
def serve_index():
    path = os.path.join(ROOT, "index.html")
    if not os.path.exists(path):
        raise HTTPException(404, "index.html no encontrado")
    return FileResponse(path, media_type="text/html")


@app.get("/admin", response_class=HTMLResponse)
@app.get("/admin.html", response_class=HTMLResponse)
def serve_admin():
    path = os.path.join(ROOT, "admin.html")
    if not os.path.exists(path):
        raise HTTPException(404, "admin.html no encontrado")
    return FileResponse(path, media_type="text/html")


if os.path.isdir(os.path.join(ROOT, "static")):
    app.mount("/static", StaticFiles(directory=os.path.join(ROOT, "static")), name="static")
