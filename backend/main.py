"""
Esencia - Tienda online de perfumes
Backend FastAPI + SQLite + subida de imágenes comprimidas
"""

from __future__ import annotations

import io
import os
import uuid
from typing import List, Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from PIL import Image
from pydantic import BaseModel, Field

from . import db as _db

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADMIN_KEY = os.getenv("ADMIN_KEY", "esencia2026")
DB_PATH = os.getenv("DB_PATH", "/data/esencia.db")

# Ruta secreta del panel admin (sin la barra inicial)
# Ejemplo: panel-esencia-privado
ADMIN_PATH = os.getenv("ADMIN_PATH", "panel-esencia-privado").strip("/")

# Carpeta donde se guardan las fotos
IMAGES_DIR = os.getenv("IMAGES_DIR", "/data/images")

TARGET_WIDTH = 500
TARGET_HEIGHT = 600
JPEG_QUALITY = 82
MAX_UPLOAD_BYTES = 12 * 1024 * 1024

app = FastAPI(title="Esencia API", version="1.3")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Modelos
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


class UploadResponse(BaseModel):
    path: str


# ---------------------------------------------------------------------------
# Helpers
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


def compress_image(file_bytes: bytes) -> bytes:
    try:
        img = Image.open(io.BytesIO(file_bytes))
    except Exception:
        raise HTTPException(400, "Archivo de imagen no válido")

    if img.mode in ("RGBA", "P", "LA"):
        background = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        background.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
        img = background
    elif img.mode != "RGB":
        img = img.convert("RGB")

    target_ratio = TARGET_WIDTH / TARGET_HEIGHT
    img_ratio = img.width / img.height

    if img_ratio > target_ratio:
        new_width = int(img.height * target_ratio)
        left = (img.width - new_width) // 2
        img = img.crop((left, 0, left + new_width, img.height))
    else:
        new_height = int(img.width / target_ratio)
        top = (img.height - new_height) // 2
        img = img.crop((0, top, img.width, top + new_height))

    img = img.resize((TARGET_WIDTH, TARGET_HEIGHT), Image.Resampling.LANCZOS)

    output = io.BytesIO()
    img.save(output, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    return output.getvalue()


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

@app.on_event("startup")
def on_startup():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    _db.init_db(DB_PATH)


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "esencia"}


@app.get("/api/products", response_model=List[ProductOut])
def api_list_products(conn=Depends(get_db)):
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
    whatsapp = _db.get_config(conn, "whatsapp", "5350000000")
    return ConfigOut(whatsapp=whatsapp)


# ---------------------------------------------------------------------------
# API de administración (protegida por clave)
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


@app.post("/api/admin/upload", response_model=UploadResponse)
async def admin_upload_image(
    file: UploadFile = File(...),
    _: bool = Depends(require_admin),
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "Solo se permiten archivos de imagen")

    raw = await file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(400, "La imagen es demasiado grande (máximo 12 MB)")

    compressed = compress_image(raw)

    filename = f"{uuid.uuid4().hex}.jpg"
    filepath = os.path.join(IMAGES_DIR, filename)

    with open(filepath, "wb") as f:
        f.write(compressed)

    return UploadResponse(path=f"/images/{filename}")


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
    product = _db.get_product(conn, product_id)
    if product and product["image"].startswith("/images/"):
        filename = product["image"].replace("/images/", "")
        filepath = os.path.join(IMAGES_DIR, filename)
        if os.path.isfile(filepath):
            try:
                os.remove(filepath)
            except OSError:
                pass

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
# Servir imágenes y frontend
# ---------------------------------------------------------------------------

@app.get("/images/{filename}")
def serve_image(filename: str):
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(400, "Nombre de archivo inválido")

    filepath = os.path.join(IMAGES_DIR, filename)
    if not os.path.isfile(filepath):
        raise HTTPException(404, "Imagen no encontrada")

    return FileResponse(filepath, media_type="image/jpeg")


@app.get("/", response_class=HTMLResponse)
def serve_index():
    path = os.path.join(ROOT, "index.html")
    if not os.path.exists(path):
        raise HTTPException(404, "index.html no encontrado")
    return FileResponse(path, media_type="text/html")


# Solo se sirve el admin en la ruta secreta definida en ADMIN_PATH
@app.get(f"/{ADMIN_PATH}", response_class=HTMLResponse)
def serve_admin():
    path = os.path.join(ROOT, "admin.html")
    if not os.path.exists(path):
        raise HTTPException(404, "admin.html no encontrado")
    return FileResponse(path, media_type="text/html")
