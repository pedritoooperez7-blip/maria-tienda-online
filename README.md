# Esencia — Tienda Online de Perfumes

Tienda online elegante construida con la **misma tecnología** que `responde-ai-telegram`.

## Tecnología

| Capa | Tecnología |
|------|------------|
| Backend | **Python + FastAPI** |
| Base de datos | **SQLite** |
| Servidor | **Uvicorn** |
| Frontend | HTML + CSS + JavaScript vanilla |
| Contenedor | Docker |
| Despliegue | **Railway** |

## Estructura del proyecto

```
maria-tienda-online/
├── backend/
│   ├── __init__.py
│   ├── main.py          ← API FastAPI
│   ├── db.py            ← SQLite (productos + config)
│   └── requirements.txt
├── index.html          ← Tienda pública
├── admin.html          ← Panel de administración
├── Dockerfile
├── railway.json
├── .env.example
└── README.md
```

## API disponible

### Pública
- `GET /api/products` → Lista de productos activos
- `GET /api/config` → Número de WhatsApp
- `GET /api/health` → Healthcheck

### Administración (requiere header `X-Admin-Key`)
- `GET  /api/admin/products`
- `POST /api/admin/products`
- `PUT  /api/admin/products/{id}`
- `DELETE /api/admin/products/{id}`
- `GET  /api/admin/config`
- `PUT  /api/admin/config`

## Cómo desplegar en Railway

1. Ve a [railway.app](https://railway.app) e inicia sesión con GitHub
2. **New Project** → **Deploy from GitHub repo**
3. Selecciona `maria-tienda-online`
4. Railway detectará el `Dockerfile` automáticamente
5. En **Variables** agrega:
   ```
   ADMIN_KEY=tu_clave_secreta_aqui
   ```
6. Despliega. Railway te dará una URL pública (ej: `https://esencia-xxx.up.railway.app`)

## Desarrollo local

```bash
# Instalar dependencias
pip install -r backend/requirements.txt

# Ejecutar
uvicorn backend.main:app --reload --port 8000
```

Luego abre:
- Tienda: http://localhost:8000
- Admin:  http://localhost:8000/admin

Clave por defecto: `esencia2026`

## Qué puedes hacer en el Admin

1. Cambiar el número de WhatsApp (se aplica a todos los botones)
2. Agregar productos (nombre + precio + URL de imagen)
3. Eliminar productos

Todo se guarda en SQLite y persiste entre reinicios del servidor.
