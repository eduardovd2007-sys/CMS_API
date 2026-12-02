from __future__ import annotations

import base64
import mimetypes
import re
import secrets
from datetime import datetime
from fastapi import FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Optional
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent
root_dir = backend_dir.parent
for p in (str(root_dir), str(backend_dir)):
    if p not in sys.path:
        sys.path.insert(0, p)

import database as db

db.init_db()

app = FastAPI(
    title="CMS Headless - API REST",
    version="2.0.0",
)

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


class CrearSeccionCustomRequest(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=150)
    numero_etiqueta: Optional[str] = "//"
    subtitulo: Optional[str] = ""
    color_acento: Optional[str] = "blue"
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


class CrearPostRequest(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=150)
    contenido: str = Field(..., min_length=1)
    img_portada: Optional[str] = ""
    autor_id: Optional[str] = "253462"


class ActualizarPostRequest(BaseModel):
    titulo: Optional[str] = Field(None, max_length=150)
    contenido: Optional[str] = None
    img_portada: Optional[str] = None
    estado: Optional[str] = None


class ActualizarSeccionRequest(BaseModel):
    clave_seccion: Optional[str] = None
    titulo: Optional[str] = Field(None, max_length=100)
    cuerpo_texto: Optional[str] = None
    cta_texto: Optional[str] = None
    orden: Optional[int] = None
    activo: Optional[bool] = None


class CrearProyectoRequest(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=150)
    subtitulo: Optional[str] = ""
    descripcion: Optional[str] = ""
    badge_estado: Optional[str] = ""
    detalles_json: Optional[str] = "[]"
    etiquetas: Optional[str] = ""
    enlace_url: Optional[str] = ""
    enlace_texto: Optional[str] = ""
    orden: Optional[int] = 0
    imagen_url: Optional[str] = ""
    video_url: Optional[str] = ""
    demo_url: Optional[str] = ""
    es_destacado: Optional[bool] = False


class ActualizarProyectoRequest(BaseModel):
    titulo: Optional[str] = Field(None, max_length=150)
    subtitulo: Optional[str] = None
    descripcion: Optional[str] = None
    badge_estado: Optional[str] = None
    detalles_json: Optional[str] = None
    etiquetas: Optional[str] = None
    enlace_url: Optional[str] = None
    enlace_texto: Optional[str] = None
    orden: Optional[int] = None
    activo: Optional[bool] = None
    imagen_url: Optional[str] = None
    video_url: Optional[str] = None
    demo_url: Optional[str] = None
    es_destacado: Optional[bool] = None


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


class CrearEnlaceRequest(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=150)
    subtitulo: Optional[str] = ""
    url: str = Field(..., min_length=1)
    tipo: Optional[str] = "otro"
    orden: Optional[int] = 0


class ActualizarEnlaceRequest(BaseModel):
    titulo: Optional[str] = Field(None, max_length=150)
    subtitulo: Optional[str] = None
    url: Optional[str] = None
    tipo: Optional[str] = None
    orden: Optional[int] = None
    activo: Optional[bool] = None


def autenticar_admin(
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    token = authorization if isinstance(authorization, str) else None
    if not token and isinstance(x_admin_token, str):
        token = x_admin_token

    if not token or not db.verificar_token(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Acceso no autorizado. Se requiere un token de administrador valido.",
            headers={"WWW-Authenticate": "Bearer"},
        )


@app.post("/api/auth/validar")
def validar_credenciales(
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    return {"ok": True, "mensaje": "Token de administrador válido", "autor_ref": "253462"}


@app.post("/api/upload")
def subir_multimedia(
    datos: UploadRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    clean_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", datos.filename)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    token_hex = secrets.token_hex(4)
    stem, ext = clean_name.rsplit(".", 1) if "." in clean_name else (clean_name, "bin")
    final_filename = f"{stem[:30]}_{timestamp}_{token_hex}.{ext.lower()}"

    raw_b64 = datos.data_base64
    if "," in raw_b64:
        _, raw_b64 = raw_b64.split(",", 1)

    try:
        file_bytes = base64.b64decode(raw_b64)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error decodificando Base64: {e}")

    file_path = UPLOAD_DIR / final_filename
    file_path.write_bytes(file_bytes)
    content_type = mimetypes.guess_type(final_filename)[0] or "application/octet-stream"

    return {
        "success": True,
        "filename": final_filename,
        "url": f"/uploads/{final_filename}",
        "size_bytes": len(file_bytes),
        "content_type": content_type,
    }


@app.get("/api/public/contenido")
def obtener_contenido_publico():
    return db.obtener_contenido_publico()


@app.get("/api/public/posts/{slug}")
def obtener_post_publico_por_slug(slug: str):
    post = db.obtener_articulo_por_slug(slug)
    if not post:
        raise HTTPException(status_code=404, detail="Articulo no encontrado.")
    return post


@app.post("/api/cms/posts", status_code=status.HTTP_201_CREATED)
def crear_post(
    datos: CrearPostRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    if not datos.titulo.strip() or not datos.contenido.strip():
        raise HTTPException(status_code=400, detail="El titulo y el contenido son obligatorios.")

    nuevo_post = db.crear_articulo_blog(
        titulo=datos.titulo.strip(),
        contenido=datos.contenido.strip(),
        img_portada=datos.img_portada.strip() if datos.img_portada else "",
        autor_id=datos.autor_id or "253462",
    )

    return {
        "mensaje": "Articulo creado exitosamente en estado BORRADOR.",
        "post": nuevo_post,
    }


@app.put("/api/cms/posts/{post_id}")
def actualizar_post(
    post_id: int,
    datos: ActualizarPostRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    post_actualizado = db.actualizar_articulo_blog(
        post_id=post_id,
        titulo=datos.titulo,
        contenido=datos.contenido,
        img_portada=datos.img_portada,
        estado=datos.estado,
    )

    if not post_actualizado:
        raise HTTPException(status_code=404, detail="No se encontro el articulo.")

    return {
        "mensaje": "Articulo actualizado con exito.",
        "post": post_actualizado,
    }


@app.delete("/api/cms/posts/{post_id}")
def eliminar_post_logico(
    post_id: int,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    exito = db.borrado_logico_articulo(post_id)
    if not exito:
        raise HTTPException(status_code=404, detail="No se encontro el articulo.")

    return {"mensaje": f"Articulo con ID {post_id} marcado como ELIMINADO."}


@app.get("/api/cms/posts")
def listar_todos_los_posts(
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    return db.obtener_todos_los_articulos()


@app.put("/api/cms/landing/seccion/{clave_seccion}")
def actualizar_seccion_por_clave(
    clave_seccion: str,
    datos: ActualizarSeccionRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    seccion = db.actualizar_seccion_landing(
        clave_seccion=clave_seccion,
        titulo=datos.titulo,
        cuerpo_texto=datos.cuerpo_texto,
        cta_texto=datos.cta_texto,
        orden=datos.orden,
        activo=datos.activo,
    )

    if not seccion:
        raise HTTPException(status_code=404, detail="No existe la seccion.")

    return {
        "mensaje": f"Seccion '{clave_seccion}' actualizada.",
        "seccion": seccion,
    }


@app.put("/api/cms/landing/seccion")
def actualizar_seccion_cuerpo(
    datos: ActualizarSeccionRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    if not datos.clave_seccion:
        raise HTTPException(status_code=400, detail="Debe proporcionar 'clave_seccion'.")
    return actualizar_seccion_por_clave(datos.clave_seccion, datos, authorization, x_admin_token)


@app.delete("/api/cms/landing/seccion/{seccion_id}")
def eliminar_seccion_logico(
    seccion_id: int,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    exito = db.borrado_logico_seccion(seccion_id)
    if not exito:
        raise HTTPException(status_code=404, detail="No se encontro la seccion.")

    return {"mensaje": f"Seccion con ID {seccion_id} desactivada."}


@app.delete("/api/cms/landing/{tipo}/{id}")
def eliminar_unificado(
    tipo: str,
    id: int,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    if tipo.lower() in ("post", "posts"):
        exito = db.borrado_logico_articulo(id)
        if not exito:
            raise HTTPException(status_code=404, detail=f"No se encontro el articulo con ID {id}.")
        return {"mensaje": "Borrado logico ejecutado", "registro": {"id": id, "estado": "BORRADOR"}}
    else:
        exito = db.borrado_logico_seccion(id)
        if not exito:
            raise HTTPException(status_code=404, detail=f"No se encontro la seccion con ID {id}.")
        return {"mensaje": "Borrado logico ejecutado", "registro": {"id": id, "activo": False}}


@app.get("/api/cms/landing/secciones")
def listar_todas_las_secciones(
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    return db.obtener_todas_las_secciones()


# ── Proyectos ──────────────────────────────────────────────────────────


@app.get("/api/cms/proyectos")
def listar_todos_los_proyectos(
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    return db.obtener_todos_los_proyectos()


@app.post("/api/cms/proyectos", status_code=status.HTTP_201_CREATED)
def crear_proyecto(
    datos: CrearProyectoRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    if not datos.titulo.strip():
        raise HTTPException(status_code=400, detail="El titulo es obligatorio.")

    nuevo = db.crear_proyecto(
        titulo=datos.titulo.strip(),
        subtitulo=datos.subtitulo or "",
        descripcion=datos.descripcion or "",
        badge_estado=datos.badge_estado or "",
        detalles_json=datos.detalles_json or "[]",
        etiquetas=datos.etiquetas or "",
        enlace_url=datos.enlace_url or "",
        enlace_texto=datos.enlace_texto or "",
        orden=datos.orden or 0,
        imagen_url=datos.imagen_url or "",
        video_url=datos.video_url or "",
        demo_url=datos.demo_url or "",
        es_destacado=bool(datos.es_destacado),
    )

    return {
        "mensaje": "Proyecto creado exitosamente.",
        "proyecto": nuevo,
    }


@app.put("/api/cms/proyectos/{proyecto_id}")
def actualizar_proyecto(
    proyecto_id: int,
    datos: ActualizarProyectoRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    actualizado = db.actualizar_proyecto(
        proyecto_id=proyecto_id,
        titulo=datos.titulo,
        subtitulo=datos.subtitulo,
        descripcion=datos.descripcion,
        badge_estado=datos.badge_estado,
        detalles_json=datos.detalles_json,
        etiquetas=datos.etiquetas,
        enlace_url=datos.enlace_url,
        enlace_texto=datos.enlace_texto,
        orden=datos.orden,
        activo=datos.activo,
        imagen_url=datos.imagen_url,
        video_url=datos.video_url,
        demo_url=datos.demo_url,
        es_destacado=datos.es_destacado,
    )

    if not actualizado:
        raise HTTPException(status_code=404, detail="No se encontro el proyecto.")

    return {
        "mensaje": "Proyecto actualizado con exito.",
        "proyecto": actualizado,
    }


@app.put("/api/cms/proyectos/{proyecto_id}/destacar")
def destacar_proyecto(
    proyecto_id: int,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    actualizado = db.actualizar_proyecto(proyecto_id=proyecto_id, es_destacado=True)
    if not actualizado:
        raise HTTPException(status_code=404, detail="No se encontro el proyecto.")
    return {"mensaje": "Proyecto marcado como destacado principal.", "proyecto": actualizado}


@app.delete("/api/cms/proyectos/{proyecto_id}")
def eliminar_proyecto_logico(
    proyecto_id: int,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    exito = db.borrado_logico_proyecto(proyecto_id)
    if not exito:
        raise HTTPException(status_code=404, detail="No se encontro el proyecto.")

    return {"mensaje": f"Proyecto con ID {proyecto_id} marcado como ELIMINADO."}


# ── Archivo de Ingeniería ─────────────────────────────────────────────


@app.get("/api/cms/archivo")
def listar_todo_el_archivo(
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    return db.obtener_todo_el_archivo()


@app.post("/api/cms/archivo", status_code=status.HTTP_201_CREATED)
def crear_archivo(
    datos: CrearArchivoRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    if not datos.dominio.strip():
        raise HTTPException(status_code=400, detail="El dominio es obligatorio.")

    nuevo = db.crear_archivo(
        dominio=datos.dominio.strip(),
        subtitulo=datos.subtitulo or "",
        descripcion=datos.descripcion or "",
        orden=datos.orden or 0,
    )

    return {
        "mensaje": "Registro de archivo creado exitosamente.",
        "archivo": nuevo,
    }


@app.put("/api/cms/archivo/{archivo_id}")
def actualizar_archivo(
    archivo_id: int,
    datos: ActualizarArchivoRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    actualizado = db.actualizar_archivo(
        archivo_id=archivo_id,
        dominio=datos.dominio,
        subtitulo=datos.subtitulo,
        descripcion=datos.descripcion,
        orden=datos.orden,
        activo=datos.activo,
    )

    if not actualizado:
        raise HTTPException(status_code=404, detail="No se encontro el registro de archivo.")

    return {
        "mensaje": "Registro de archivo actualizado con exito.",
        "archivo": actualizado,
    }


@app.delete("/api/cms/archivo/{archivo_id}")
def eliminar_archivo_logico(
    archivo_id: int,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    exito = db.borrado_logico_archivo(archivo_id)
    if not exito:
        raise HTTPException(status_code=404, detail="No se encontro el registro de archivo.")

    return {"mensaje": f"Registro de archivo con ID {archivo_id} marcado como ELIMINADO."}


# ── Enlaces de Contacto ───────────────────────────────────────────────


@app.get("/api/cms/contacto")
def listar_todos_los_enlaces(
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    return db.obtener_todos_los_enlaces()


@app.post("/api/cms/contacto", status_code=status.HTTP_201_CREATED)
def crear_enlace_contacto(
    datos: CrearEnlaceRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    if not datos.titulo.strip():
        raise HTTPException(status_code=400, detail="El titulo es obligatorio.")

    nuevo = db.crear_enlace_contacto(
        titulo=datos.titulo.strip(),
        subtitulo=datos.subtitulo or "",
        url=datos.url.strip(),
        tipo=datos.tipo or "otro",
        orden=datos.orden or 0,
    )

    return {
        "mensaje": "Enlace de contacto creado exitosamente.",
        "enlace": nuevo,
    }


@app.put("/api/cms/contacto/{enlace_id}")
def actualizar_enlace_contacto(
    enlace_id: int,
    datos: ActualizarEnlaceRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    actualizado = db.actualizar_enlace_contacto(
        enlace_id=enlace_id,
        titulo=datos.titulo,
        subtitulo=datos.subtitulo,
        url=datos.url,
        tipo=datos.tipo,
        orden=datos.orden,
        activo=datos.activo,
    )

    if not actualizado:
        raise HTTPException(status_code=404, detail="No se encontro el enlace de contacto.")

    return {
        "mensaje": "Enlace de contacto actualizado con exito.",
        "enlace": actualizado,
    }


@app.delete("/api/cms/contacto/{enlace_id}")
def eliminar_enlace_logico(
    enlace_id: int,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)

    exito = db.borrado_logico_enlace(enlace_id)
    if not exito:
        raise HTTPException(status_code=404, detail="No se encontro el enlace de contacto.")

    return {"mensaje": f"Enlace de contacto con ID {enlace_id} marcado como ELIMINADO."}


# ── Secciones Personalizadas & Elementos (funciones del Blog CMS adaptadas) ──


@app.get("/api/cms/secciones-custom")
def listar_secciones_custom(
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    return db.obtener_secciones_custom(solo_activas=False)


@app.post("/api/cms/secciones-custom", status_code=status.HTTP_201_CREATED)
def crear_seccion_custom(
    datos: CrearSeccionCustomRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    nueva = db.crear_seccion_custom(
        titulo=datos.titulo.strip(),
        numero_etiqueta=datos.numero_etiqueta or "//",
        subtitulo=datos.subtitulo or "",
        color_acento=datos.color_acento or "blue",
        imagen_url=datos.imagen_url or "",
        video_url=datos.video_url or "",
        enlace_url=datos.enlace_url or "",
        enlace_texto=datos.enlace_texto or "",
        orden=datos.orden or 0,
    )
    return {"mensaje": "Seccion personalizada creada.", "seccion": nueva}


@app.put("/api/cms/secciones-custom/{seccion_id}")
def actualizar_seccion_custom(
    seccion_id: int,
    datos: ActualizarSeccionCustomRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    actualizada = db.actualizar_seccion_custom(
        seccion_id,
        titulo=datos.titulo,
        numero_etiqueta=datos.numero_etiqueta,
        subtitulo=datos.subtitulo,
        color_acento=datos.color_acento,
        imagen_url=datos.imagen_url,
        video_url=datos.video_url,
        enlace_url=datos.enlace_url,
        enlace_texto=datos.enlace_texto,
        orden=datos.orden,
        activo=datos.activo,
    )
    if not actualizada:
        raise HTTPException(status_code=404, detail="Seccion personalizada no encontrada.")
    return {"mensaje": "Seccion personalizada actualizada.", "seccion": actualizada}


@app.delete("/api/cms/secciones-custom/{seccion_id}")
def eliminar_seccion_custom(
    seccion_id: int,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    if not db.eliminar_seccion_custom(seccion_id):
        raise HTTPException(status_code=404, detail="Seccion personalizada no encontrada.")
    return {"mensaje": f"Seccion personalizada {seccion_id} eliminada."}


@app.post("/api/cms/secciones-custom/{seccion_id}/items", status_code=status.HTTP_201_CREATED)
def crear_elemento_seccion(
    seccion_id: int,
    datos: CrearElementoSeccionRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    nuevo = db.crear_elemento_seccion(
        seccion_id=seccion_id,
        titulo=datos.titulo.strip(),
        subtitulo=datos.subtitulo or "",
        descripcion=datos.descripcion or "",
        badge_extra=datos.badge_extra or "",
        imagen_url=datos.imagen_url or "",
        video_url=datos.video_url or "",
        enlace_url=datos.enlace_url or "",
        enlace_texto=datos.enlace_texto or "",
        orden=datos.orden or 0,
    )
    if not nuevo:
        raise HTTPException(status_code=404, detail="Seccion personalizada no encontrada.")
    return {"mensaje": "Elemento agregado a la seccion.", "item": nuevo}


@app.put("/api/cms/elementos/{item_id}")
def actualizar_elemento_seccion(
    item_id: int,
    datos: ActualizarElementoSeccionRequest,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    actualizado = db.actualizar_elemento_seccion(
        item_id,
        titulo=datos.titulo,
        subtitulo=datos.subtitulo,
        descripcion=datos.descripcion,
        badge_extra=datos.badge_extra,
        imagen_url=datos.imagen_url,
        video_url=datos.video_url,
        enlace_url=datos.enlace_url,
        enlace_texto=datos.enlace_texto,
        orden=datos.orden,
        activo=datos.activo,
    )
    if not actualizado:
        raise HTTPException(status_code=404, detail="Elemento no encontrado.")
    return {"mensaje": "Elemento actualizado.", "item": actualizado}


@app.delete("/api/cms/elementos/{item_id}")
def eliminar_elemento_seccion(
    item_id: int,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    autenticar_admin(authorization, x_admin_token)
    if not db.eliminar_elemento_seccion(item_id):
        raise HTTPException(status_code=404, detail="Elemento no encontrado.")
    return {"mensaje": f"Elemento {item_id} eliminado."}


if __name__ == "__main__":
    import os
    import uvicorn

    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    reload_enabled = os.getenv("UVICORN_RELOAD", "true").lower() == "true"
    uvicorn.run(
        "api_rest:app",
        host=host,
        port=port,
        reload=reload_enabled,
        reload_dirs=[str(backend_dir)] if reload_enabled else None,
    )
