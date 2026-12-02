from __future__ import annotations

import base64
import mimetypes
import os
import re
import secrets
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

backend_dir = Path(__file__).resolve().parent
root_dir = backend_dir.parent
for p in (str(root_dir), str(backend_dir)):
    if p not in sys.path:
        sys.path.insert(0, p)

import database as db

db.init_db()

app = FastAPI(title="CMS Promo - API REST", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = root_dir / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")


class UploadRequest(BaseModel):
    filename: str = Field(..., min_length=1)
    data_base64: str = Field(..., min_length=1)


class CrearProyectoRequest(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=150)
    subtitulo: Optional[str] = ""
    descripcion: Optional[str] = ""
    badge_estado: Optional[str] = ""
    detalles_json: Optional[str] = "[]"
    etiquetas: Optional[str] = ""
    enlace_url: Optional[str] = ""
    enlace_texto: Optional[str] = ""
    imagen_url: Optional[str] = ""
    video_url: Optional[str] = ""
    demo_url: Optional[str] = ""
    es_destacado: Optional[bool] = False
    orden: Optional[int] = 0


class ActualizarProyectoRequest(BaseModel):
    titulo: Optional[str] = Field(None, max_length=150)
    subtitulo: Optional[str] = None
    descripcion: Optional[str] = None
    badge_estado: Optional[str] = None
    detalles_json: Optional[str] = None
    etiquetas: Optional[str] = None
    enlace_url: Optional[str] = None
    enlace_texto: Optional[str] = None
    imagen_url: Optional[str] = None
    video_url: Optional[str] = None
    demo_url: Optional[str] = None
    es_destacado: Optional[bool] = None
    orden: Optional[int] = None
    activo: Optional[bool] = None


class CrearArchivoRequest(BaseModel):
    dominio: str = Field(..., min_length=1, max_length=150)
    subtitulo: Optional[str] = ""
    descripcion: Optional[str] = ""
    orden: Optional[int] = 0


class ActualizarArchivoRequest(BaseModel):
    dominio: Optional[str] = Field(None, max_length=150)
    subtitulo: Optional[str] = None
    descripcion: Optional[str] = None
    orden: Optional[int] = None
    activo: Optional[bool] = None


class CrearContactoRequest(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=150)
    subtitulo: Optional[str] = ""
    url: str = Field(..., min_length=1, max_length=255)
    tipo: Optional[str] = "otro"
    orden: Optional[int] = 0


class ActualizarContactoRequest(BaseModel):
    titulo: Optional[str] = Field(None, max_length=150)
    subtitulo: Optional[str] = None
    url: Optional[str] = None
    tipo: Optional[str] = None
    orden: Optional[int] = None
    activo: Optional[bool] = None


class ActualizarSeccionRequest(BaseModel):
    titulo: Optional[str] = Field(None, max_length=150)
    cuerpo_texto: Optional[str] = None
    cta_texto: Optional[str] = Field(None, max_length=120)
    orden: Optional[int] = None
    activo: Optional[bool] = None


class CrearPostRequest(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=150)
    contenido: str = Field(..., min_length=1)
    img_portada: Optional[str] = ""


class ActualizarPostRequest(BaseModel):
    titulo: Optional[str] = Field(None, max_length=150)
    contenido: Optional[str] = None
    img_portada: Optional[str] = None
    estado: Optional[str] = None


class CrearSeccionCustomRequest(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=150)
    numero_etiqueta: Optional[str] = "04"
    subtitulo: Optional[str] = ""
    color_acento: Optional[str] = "#D94E28"
    imagen_url: Optional[str] = ""
    video_url: Optional[str] = ""
    enlace_url: Optional[str] = ""
    enlace_texto: Optional[str] = ""
    orden: Optional[int] = 0


class ActualizarSeccionCustomRequest(BaseModel):
    titulo: Optional[str] = Field(None, max_length=150)
    numero_etiqueta: Optional[str] = None
    subtitulo: Optional[str] = None
    color_acento: Optional[str] = None
    imagen_url: Optional[str] = None
    video_url: Optional[str] = None
    enlace_url: Optional[str] = None
    enlace_texto: Optional[str] = None
    orden: Optional[int] = None
    activo: Optional[bool] = None


class CrearElementoSeccionRequest(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=150)
    subtitulo: Optional[str] = ""
    descripcion: Optional[str] = ""
    badge_extra: Optional[str] = ""
    imagen_url: Optional[str] = ""
    video_url: Optional[str] = ""
    enlace_url: Optional[str] = ""
    enlace_texto: Optional[str] = ""
    orden: Optional[int] = 0


class ActualizarElementoSeccionRequest(BaseModel):
    titulo: Optional[str] = Field(None, max_length=150)
    subtitulo: Optional[str] = None
    descripcion: Optional[str] = None
    badge_extra: Optional[str] = None
    imagen_url: Optional[str] = None
    video_url: Optional[str] = None
    enlace_url: Optional[str] = None
    enlace_texto: Optional[str] = None
    orden: Optional[int] = None
    activo: Optional[bool] = None


def autenticar_admin(authorization: Optional[str] = None, x_admin_token: Optional[str] = None):
    token = x_admin_token or authorization
    if not db.verificar_token(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso denegado: token inválido.",
        )


@app.get("/api/public/contenido")
def get_public_contenido():
    return db.obtener_contenido_publico()


@app.post("/api/auth/validar")
def validar_credenciales(authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return {"valido": True, "mensaje": "Token de CMS Promo verificado."}


@app.post("/api/upload")
def upload_media(datos: UploadRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    raw = datos.data_base64.strip()
    ext = Path(datos.filename).suffix.lower()
    if raw.startswith("data:") and ";base64," in raw:
        header, raw = raw.split(";base64,", 1)
        mime = header.replace("data:", "")
        ext = mimetypes.guess_extension(mime) or ext or ".bin"
    raw_bytes = base64.b64decode(raw)
    stem = re.sub(r"[^a-zA-Z0-9_-]", "_", Path(datos.filename).stem)[:40] or "media"
    fname = f"{stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(4)}{ext or '.png'}"
    (UPLOAD_DIR / fname).write_bytes(raw_bytes)
    return {"url": f"/uploads/{fname}", "filename": fname}


@app.get("/api/cms/proyectos")
def listar_proyectos(authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return db.listar_todos_proyectos()


@app.post("/api/cms/proyectos", status_code=201)
def crear_proyecto(datos: CrearProyectoRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    creado = db.crear_proyecto(**datos.model_dump())
    return {"mensaje": "Proyecto creado.", "proyecto": creado}


@app.put("/api/cms/proyectos/{proyecto_id}")
def actualizar_proyecto(proyecto_id: int, datos: ActualizarProyectoRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    actualizado = db.actualizar_proyecto(proyecto_id, **datos.model_dump())
    if not actualizado:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
    return {"mensaje": "Proyecto actualizado.", "proyecto": actualizado}


@app.put("/api/cms/proyectos/{proyecto_id}/destacar")
def destacar_proyecto(proyecto_id: int, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    actualizado = db.destacar_proyecto(proyecto_id)
    if not actualizado:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
    return {"mensaje": "Proyecto destacado.", "proyecto": actualizado}


@app.delete("/api/cms/proyectos/{proyecto_id}")
def eliminar_proyecto(proyecto_id: int, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    if not db.borrado_logico_proyecto(proyecto_id):
        raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
    return {"mensaje": "Proyecto desactivado."}


@app.get("/api/cms/archivo")
def listar_archivo(authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return db.listar_todo_archivo()


@app.post("/api/cms/archivo", status_code=201)
def crear_archivo(datos: CrearArchivoRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return {"mensaje": "Registro creado.", "archivo": db.crear_archivo(**datos.model_dump())}


@app.put("/api/cms/archivo/{archivo_id}")
def actualizar_archivo(archivo_id: int, datos: ActualizarArchivoRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    actualizado = db.actualizar_archivo(archivo_id, **datos.model_dump())
    if not actualizado:
        raise HTTPException(status_code=404, detail="Archivo no encontrado.")
    return {"mensaje": "Registro actualizado.", "archivo": actualizado}


@app.delete("/api/cms/archivo/{archivo_id}")
def eliminar_archivo(archivo_id: int, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    if not db.borrado_logico_archivo(archivo_id):
        raise HTTPException(status_code=404, detail="Archivo no encontrado.")
    return {"mensaje": "Archivo desactivado."}


@app.get("/api/cms/contacto")
def listar_contacto(authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return db.listar_todo_contacto()


@app.post("/api/cms/contacto", status_code=201)
def crear_contacto(datos: CrearContactoRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return {"mensaje": "Enlace creado.", "enlace": db.crear_contacto(**datos.model_dump())}


@app.put("/api/cms/contacto/{contacto_id}")
def actualizar_contacto(contacto_id: int, datos: ActualizarContactoRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    actualizado = db.actualizar_contacto(contacto_id, **datos.model_dump())
    if not actualizado:
        raise HTTPException(status_code=404, detail="Enlace no encontrado.")
    return {"mensaje": "Enlace actualizado.", "enlace": actualizado}


@app.delete("/api/cms/contacto/{contacto_id}")
def eliminar_contacto(contacto_id: int, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    if not db.borrado_logico_contacto(contacto_id):
        raise HTTPException(status_code=404, detail="Enlace no encontrado.")
    return {"mensaje": "Enlace desactivado."}


@app.get("/api/cms/landing/secciones")
def listar_secciones(authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return db.listar_todas_secciones()


@app.put("/api/cms/landing/seccion/{clave}")
def actualizar_seccion(clave: str, datos: ActualizarSeccionRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    actualizado = db.actualizar_seccion(clave, **datos.model_dump())
    if not actualizado:
        raise HTTPException(status_code=404, detail="Sección no encontrada.")
    return {"mensaje": "Sección actualizada.", "seccion": actualizado}


@app.get("/api/cms/posts")
def listar_posts(authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return db.listar_todos_posts()


@app.post("/api/cms/posts", status_code=201)
def crear_post(datos: CrearPostRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return {"mensaje": "Post creado.", "post": db.crear_post(**datos.model_dump())}


@app.put("/api/cms/posts/{post_id}")
def actualizar_post(post_id: int, datos: ActualizarPostRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    actualizado = db.actualizar_post(post_id, **datos.model_dump())
    if not actualizado:
        raise HTTPException(status_code=404, detail="Post no encontrado.")
    return {"mensaje": "Post actualizado.", "post": actualizado}


@app.delete("/api/cms/posts/{post_id}")
def eliminar_post(post_id: int, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    if not db.borrado_logico_post(post_id):
        raise HTTPException(status_code=404, detail="Post no encontrado.")
    return {"mensaje": "Post movido a borrador."}


@app.get("/api/cms/secciones-custom")
def listar_secciones_custom(authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return db.listar_secciones_custom()


@app.post("/api/cms/secciones-custom", status_code=201)
def crear_seccion_custom(datos: CrearSeccionCustomRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    return {"mensaje": "Sección creada.", "seccion": db.crear_seccion_custom(**datos.model_dump())}


@app.put("/api/cms/secciones-custom/{seccion_id}")
def actualizar_seccion_custom(seccion_id: int, datos: ActualizarSeccionCustomRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    actualizado = db.actualizar_seccion_custom(seccion_id, **datos.model_dump())
    if not actualizado:
        raise HTTPException(status_code=404, detail="Sección no encontrada.")
    return {"mensaje": "Sección actualizada.", "seccion": actualizado}


@app.delete("/api/cms/secciones-custom/{seccion_id}")
def eliminar_seccion_custom(seccion_id: int, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    if not db.eliminar_seccion_custom(seccion_id):
        raise HTTPException(status_code=404, detail="Sección no encontrada.")
    return {"mensaje": "Sección eliminada."}


@app.post("/api/cms/secciones-custom/{seccion_id}/items", status_code=201)
def crear_elemento_seccion(seccion_id: int, datos: CrearElementoSeccionRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    item = db.crear_elemento_seccion(seccion_id, **datos.model_dump())
    if not item:
        raise HTTPException(status_code=404, detail="Sección padre no encontrada.")
    return {"mensaje": "Elemento creado.", "item": item}


@app.put("/api/cms/elementos/{item_id}")
def actualizar_elemento_seccion(item_id: int, datos: ActualizarElementoSeccionRequest, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    item = db.actualizar_elemento_seccion(item_id, **datos.model_dump())
    if not item:
        raise HTTPException(status_code=404, detail="Elemento no encontrado.")
    return {"mensaje": "Elemento actualizado.", "item": item}


@app.delete("/api/cms/elementos/{item_id}")
def eliminar_elemento_seccion(item_id: int, authorization: Optional[str] = Header(None), x_admin_token: Optional[str] = Header(None)):
    autenticar_admin(authorization, x_admin_token)
    if not db.eliminar_elemento_seccion(item_id):
        raise HTTPException(status_code=404, detail="Elemento no encontrado.")
    return {"mensaje": "Elemento eliminado."}


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8004"))
    reload_enabled = os.getenv("UVICORN_RELOAD", "true").lower() == "true"
    uvicorn.run(
        "api_rest:app",
        host=host,
        port=port,
        reload=reload_enabled,
        reload_dirs=[str(backend_dir)] if reload_enabled else None,
    )
