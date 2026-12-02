from __future__ import annotations

import json
import os
import sqlite3
import re
import unicodedata
from pathlib import Path
from typing import Optional, List, Dict, Any, Union

DB_PATH = Path(__file__).parent / "cms.db"
ADMIN_TOKEN = os.environ["LANDING_ADMIN_TOKEN"]


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def generate_slug(texto: str) -> str:
    texto_norm = unicodedata.normalize("NFKD", texto)
    texto_ascii = "".join([c for c in texto_norm if not unicodedata.combining(c)])
    limpio = re.sub(r"[^\w\s-]", "", texto_ascii).strip().lower()
    slug = re.sub(r"[-\s]+", "-", limpio)
    return slug or "post"


def verificar_token(token: Optional[str]) -> bool:
    if not token or not isinstance(token, str):
        return False
    limpio = token.replace("Bearer ", "").strip()
    return limpio == ADMIN_TOKEN


def init_db():
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Articulos_Blog (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo VARCHAR(150) NOT NULL,
                slug VARCHAR(150) UNIQUE NOT NULL,
                contenido TEXT NOT NULL,
                img_portada VARCHAR(255),
                estado VARCHAR(20) DEFAULT 'BORRADOR',
                autor_id VARCHAR(50) DEFAULT '253462',
                fecha_act TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Secciones_Landing (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                clave_seccion VARCHAR(50) UNIQUE NOT NULL,
                titulo VARCHAR(100) NOT NULL,
                cuerpo_texto TEXT NOT NULL,
                cta_texto VARCHAR(100),
                orden INTEGER DEFAULT 0,
                activo BOOLEAN DEFAULT 1
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Proyectos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo VARCHAR(150) NOT NULL,
                subtitulo VARCHAR(255) DEFAULT '',
                descripcion TEXT DEFAULT '',
                badge_estado VARCHAR(50) DEFAULT '',
                detalles_json TEXT DEFAULT '[]',
                etiquetas TEXT DEFAULT '',
                enlace_url VARCHAR(255) DEFAULT '',
                enlace_texto VARCHAR(100) DEFAULT '',
                orden INTEGER DEFAULT 0,
                activo BOOLEAN DEFAULT 1
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Archivo_Ingenieria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dominio VARCHAR(150) NOT NULL,
                subtitulo VARCHAR(255) DEFAULT '',
                descripcion TEXT DEFAULT '',
                orden INTEGER DEFAULT 0,
                activo BOOLEAN DEFAULT 1
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Enlaces_Contacto (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo VARCHAR(150) NOT NULL,
                subtitulo VARCHAR(255) DEFAULT '',
                url VARCHAR(255) NOT NULL,
                tipo VARCHAR(50) DEFAULT 'otro',
                orden INTEGER DEFAULT 0,
                activo BOOLEAN DEFAULT 1
            );
            """
        )

        # Tablas para Secciones Dinámicas Personalizadas (equivalente a lifestyle_sections/items del Blog)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Secciones_Personalizadas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug VARCHAR(120) UNIQUE NOT NULL,
                numero_etiqueta VARCHAR(20) DEFAULT '//',
                titulo VARCHAR(150) NOT NULL,
                subtitulo VARCHAR(255) DEFAULT '',
                color_acento VARCHAR(30) DEFAULT 'blue',
                imagen_url TEXT DEFAULT '',
                video_url TEXT DEFAULT '',
                enlace_url TEXT DEFAULT '',
                enlace_texto VARCHAR(100) DEFAULT '',
                orden INTEGER DEFAULT 0,
                activo BOOLEAN DEFAULT 1
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Elementos_Seccion (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                seccion_id INTEGER NOT NULL,
                titulo VARCHAR(150) NOT NULL,
                subtitulo VARCHAR(255) DEFAULT '',
                descripcion TEXT DEFAULT '',
                badge_extra VARCHAR(100) DEFAULT '',
                imagen_url TEXT DEFAULT '',
                video_url TEXT DEFAULT '',
                enlace_url TEXT DEFAULT '',
                enlace_texto VARCHAR(100) DEFAULT '',
                orden INTEGER DEFAULT 0,
                activo BOOLEAN DEFAULT 1,
                FOREIGN KEY (seccion_id) REFERENCES Secciones_Personalizadas(id) ON DELETE CASCADE
            );
            """
        )

        # Migración automática de columnas multimedia / destacado (sin perder datos previos)
        cursor.execute("PRAGMA table_info(Proyectos);")
        proy_cols = {r["name"] for r in cursor.fetchall()}
        for col_name, col_def in [
            ("imagen_url", "TEXT DEFAULT ''"),
            ("video_url", "TEXT DEFAULT ''"),
            ("demo_url", "TEXT DEFAULT ''"),
            ("es_destacado", "BOOLEAN DEFAULT 0"),
        ]:
            if col_name not in proy_cols:
                cursor.execute(f"ALTER TABLE Proyectos ADD COLUMN {col_name} {col_def};")

        cursor.execute("PRAGMA table_info(Articulos_Blog);")
        post_cols = {r["name"] for r in cursor.fetchall()}
        for col_name, col_def in [
            ("resumen", "TEXT DEFAULT ''"),
            ("categoria", "VARCHAR(50) DEFAULT 'general'"),
            ("video_url", "TEXT DEFAULT ''"),
            ("enlace_url", "TEXT DEFAULT ''"),
            ("enlace_texto", "VARCHAR(100) DEFAULT ''"),
            ("es_destacado", "BOOLEAN DEFAULT 1"),
        ]:
            if col_name not in post_cols:
                cursor.execute(f"ALTER TABLE Articulos_Blog ADD COLUMN {col_name} {col_def};")

        cursor.execute("SELECT COUNT(*) FROM Secciones_Landing;")
        if cursor.fetchone()[0] == 0:
            claves = ("hero", "manifiesto", "devmatch", "nasa_space_apps", "paradigma_codigo")
            cursor.executemany(
                "INSERT INTO Secciones_Landing (clave_seccion, titulo, cuerpo_texto, orden) VALUES (?, ?, ?, ?)",
                [(clave, clave.replace("_", " ").title(), "", i) for i, clave in enumerate(claves, 1)],
            )

        conn.commit()


def crear_articulo_blog(titulo: str, contenido: str, img_portada: str = "", autor_id: str = "253462") -> dict:
    slug_base = generate_slug(titulo)
    slug = slug_base
    contador = 1

    with get_db_connection() as conn:
        cursor = conn.cursor()
        while True:
            cursor.execute("SELECT id FROM Articulos_Blog WHERE slug = ?;", (slug,))
            if not cursor.fetchone():
                break
            contador += 1
            slug = f"{slug_base}-{contador}"

        cursor.execute(
            """
            INSERT INTO Articulos_Blog (titulo, slug, contenido, img_portada, estado, autor_id, fecha_act)
            VALUES (?, ?, ?, ?, 'BORRADOR', ?, datetime('now'));
            """,
            (titulo, slug, contenido, img_portada, autor_id),
        )
        conn.commit()
        nuevo_id = cursor.lastrowid

        cursor.execute("SELECT * FROM Articulos_Blog WHERE id = ?;", (nuevo_id,))
        return dict(cursor.fetchone())


def actualizar_articulo_blog(
    post_id: int,
    titulo: Optional[str] = None,
    contenido: Optional[str] = None,
    img_portada: Optional[str] = None,
    estado: Optional[str] = None,
) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Articulos_Blog WHERE id = ?;", (post_id,))
        actual = cursor.fetchone()
        if not actual:
            return None

        nuevo_titulo = titulo if titulo is not None else actual["titulo"]
        nuevo_contenido = contenido if contenido is not None else actual["contenido"]
        nueva_img = img_portada if img_portada is not None else actual["img_portada"]
        nuevo_estado = estado.upper() if estado is not None else actual["estado"]

        cursor.execute(
            """
            UPDATE Articulos_Blog
            SET titulo = ?, contenido = ?, img_portada = ?, estado = ?, fecha_act = datetime('now')
            WHERE id = ?;
            """,
            (nuevo_titulo, nuevo_contenido, nueva_img, nuevo_estado, post_id),
        )
        conn.commit()

        cursor.execute("SELECT * FROM Articulos_Blog WHERE id = ?;", (post_id,))
        return dict(cursor.fetchone())


def borrado_logico_articulo(post_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Articulos_Blog SET estado = 'ELIMINADO', fecha_act = datetime('now') WHERE id = ?;", (post_id,))
        conn.commit()
        return cursor.rowcount > 0


def obtener_articulos_publicos() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, titulo, slug, contenido, img_portada, estado, autor_id, fecha_act
            FROM Articulos_Blog
            WHERE estado = 'PUBLICADO'
            ORDER BY fecha_act DESC;
            """
        )
        return [dict(row) for row in cursor.fetchall()]


def obtener_todos_los_articulos() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, titulo, slug, contenido, img_portada, estado, autor_id, fecha_act
            FROM Articulos_Blog
            WHERE estado != 'ELIMINADO'
            ORDER BY id DESC;
            """
        )
        return [dict(row) for row in cursor.fetchall()]


def obtener_articulo_por_slug(slug: str) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Articulos_Blog WHERE slug = ? AND estado = 'PUBLICADO';", (slug,))
        row = cursor.fetchone()
        return dict(row) if row else None


def actualizar_seccion_landing(
    clave_seccion: str,
    titulo: Optional[str] = None,
    cuerpo_texto: Optional[str] = None,
    cta_texto: Optional[str] = None,
    orden: Optional[int] = None,
    activo: Optional[bool] = None,
) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Secciones_Landing WHERE clave_seccion = ?;", (clave_seccion,))
        actual = cursor.fetchone()
        if not actual:
            return None

        nuevo_titulo = titulo if titulo is not None else actual["titulo"]
        nuevo_cuerpo = cuerpo_texto if cuerpo_texto is not None else actual["cuerpo_texto"]
        nuevo_cta = cta_texto if cta_texto is not None else actual["cta_texto"]
        nuevo_orden = orden if orden is not None else actual["orden"]
        nuevo_activo = activo if activo is not None else bool(actual["activo"])

        cursor.execute(
            """
            UPDATE Secciones_Landing
            SET titulo = ?, cuerpo_texto = ?, cta_texto = ?, orden = ?, activo = ?
            WHERE clave_seccion = ?;
            """,
            (nuevo_titulo, nuevo_cuerpo, nuevo_cta, nuevo_orden, 1 if nuevo_activo else 0, clave_seccion),
        )
        conn.commit()

        cursor.execute("SELECT * FROM Secciones_Landing WHERE clave_seccion = ?;", (clave_seccion,))
        row = cursor.fetchone()
        res = dict(row)
        res["activo"] = bool(res["activo"])
        return res


def borrado_logico_seccion(seccion_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Secciones_Landing SET activo = 0 WHERE id = ?;", (seccion_id,))
        conn.commit()
        return cursor.rowcount > 0


def obtener_secciones_activas() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, clave_seccion, titulo, cuerpo_texto, cta_texto, orden, activo
            FROM Secciones_Landing
            WHERE activo = 1
            ORDER BY orden ASC;
            """
        )
        filas = []
        for r in cursor.fetchall():
            item = dict(r)
            item["activo"] = bool(item["activo"])
            filas.append(item)
        return filas


def obtener_todas_las_secciones() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Secciones_Landing ORDER BY orden ASC;")
        filas = []
        for r in cursor.fetchall():
            item = dict(r)
            item["activo"] = bool(item["activo"])
            filas.append(item)
        return filas


def obtener_contenido_publico() -> dict:
    return {
        "secciones": obtener_secciones_activas(),
        "posts": obtener_articulos_publicos(),
        "proyectos": obtener_proyectos_activos(),
        "archivo": obtener_archivo_activo(),
        "contacto": obtener_enlaces_activos(),
        "secciones_custom": obtener_secciones_custom(solo_activas=True),
    }



# ==================== PROYECTOS ====================


def _normalizar_proyecto(row) -> dict:
    res = dict(row)
    res["activo"] = bool(res.get("activo", 1))
    res["es_destacado"] = bool(res.get("es_destacado", 0))
    res["imagen_url"] = res.get("imagen_url") or ""
    res["video_url"] = res.get("video_url") or ""
    res["demo_url"] = res.get("demo_url") or ""
    return res


def crear_proyecto(
    titulo: str,
    subtitulo: str = "",
    descripcion: str = "",
    badge_estado: str = "",
    detalles_json: str = "[]",
    etiquetas: str = "",
    enlace_url: str = "",
    enlace_texto: str = "",
    orden: int = 0,
    imagen_url: str = "",
    video_url: str = "",
    demo_url: str = "",
    es_destacado: bool = False,
) -> dict:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if es_destacado:
            cursor.execute("UPDATE Proyectos SET es_destacado = 0;")
        cursor.execute(
            """
            INSERT INTO Proyectos (
                titulo, subtitulo, descripcion, badge_estado, detalles_json,
                etiquetas, enlace_url, enlace_texto, orden, activo,
                imagen_url, video_url, demo_url, es_destacado
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?);
            """,
            (
                titulo,
                subtitulo,
                descripcion,
                badge_estado,
                detalles_json,
                etiquetas,
                enlace_url,
                enlace_texto,
                orden,
                imagen_url,
                video_url,
                demo_url,
                1 if es_destacado else 0,
            ),
        )
        conn.commit()
        nuevo_id = cursor.lastrowid
        cursor.execute("SELECT * FROM Proyectos WHERE id = ?;", (nuevo_id,))
        return _normalizar_proyecto(cursor.fetchone())


def actualizar_proyecto(
    proyecto_id: int,
    titulo: Optional[str] = None,
    subtitulo: Optional[str] = None,
    descripcion: Optional[str] = None,
    badge_estado: Optional[str] = None,
    detalles_json: Optional[str] = None,
    etiquetas: Optional[str] = None,
    enlace_url: Optional[str] = None,
    enlace_texto: Optional[str] = None,
    orden: Optional[int] = None,
    activo: Optional[bool] = None,
    imagen_url: Optional[str] = None,
    video_url: Optional[str] = None,
    demo_url: Optional[str] = None,
    es_destacado: Optional[bool] = None,
) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Proyectos WHERE id = ?;", (proyecto_id,))
        actual = cursor.fetchone()
        if not actual:
            return None

        if es_destacado is True:
            cursor.execute("UPDATE Proyectos SET es_destacado = 0;")

        campos = {
            "titulo": titulo if titulo is not None else actual["titulo"],
            "subtitulo": subtitulo if subtitulo is not None else actual["subtitulo"],
            "descripcion": descripcion if descripcion is not None else actual["descripcion"],
            "badge_estado": badge_estado if badge_estado is not None else actual["badge_estado"],
            "detalles_json": detalles_json if detalles_json is not None else actual["detalles_json"],
            "etiquetas": etiquetas if etiquetas is not None else actual["etiquetas"],
            "enlace_url": enlace_url if enlace_url is not None else actual["enlace_url"],
            "enlace_texto": enlace_texto if enlace_texto is not None else actual["enlace_texto"],
            "orden": orden if orden is not None else actual["orden"],
            "activo": (1 if activo else 0) if activo is not None else actual["activo"],
            "imagen_url": imagen_url if imagen_url is not None else (actual["imagen_url"] or ""),
            "video_url": video_url if video_url is not None else (actual["video_url"] or ""),
            "demo_url": demo_url if demo_url is not None else (actual["demo_url"] or ""),
            "es_destacado": (1 if es_destacado else 0) if es_destacado is not None else (actual["es_destacado"] or 0),
        }

        cursor.execute(
            """
            UPDATE Proyectos
            SET titulo=?, subtitulo=?, descripcion=?, badge_estado=?, detalles_json=?,
                etiquetas=?, enlace_url=?, enlace_texto=?, orden=?, activo=?,
                imagen_url=?, video_url=?, demo_url=?, es_destacado=?
            WHERE id = ?;
            """,
            (*campos.values(), proyecto_id),
        )
        conn.commit()

        cursor.execute("SELECT * FROM Proyectos WHERE id = ?;", (proyecto_id,))
        return _normalizar_proyecto(cursor.fetchone())


def borrado_logico_proyecto(proyecto_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Proyectos SET activo = 0 WHERE id = ?;", (proyecto_id,))
        conn.commit()
        return cursor.rowcount > 0


def obtener_proyectos_activos() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Proyectos WHERE activo = 1 ORDER BY es_destacado DESC, orden ASC;")
        return [_normalizar_proyecto(r) for r in cursor.fetchall()]


def obtener_todos_los_proyectos() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Proyectos ORDER BY es_destacado DESC, orden ASC;")
        return [_normalizar_proyecto(r) for r in cursor.fetchall()]


# ==================== ARCHIVO INGENIERÍA ====================


def crear_archivo(
    dominio: str,
    subtitulo: str = "",
    descripcion: str = "",
    orden: int = 0,
) -> dict:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO Archivo_Ingenieria (dominio, subtitulo, descripcion, orden, activo)
            VALUES (?, ?, ?, ?, 1);
            """,
            (dominio, subtitulo, descripcion, orden),
        )
        conn.commit()
        nuevo_id = cursor.lastrowid
        cursor.execute("SELECT * FROM Archivo_Ingenieria WHERE id = ?;", (nuevo_id,))
        row = cursor.fetchone()
        res = dict(row)
        res["activo"] = bool(res["activo"])
        return res


def actualizar_archivo(
    archivo_id: int,
    dominio: Optional[str] = None,
    subtitulo: Optional[str] = None,
    descripcion: Optional[str] = None,
    orden: Optional[int] = None,
    activo: Optional[bool] = None,
) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Archivo_Ingenieria WHERE id = ?;", (archivo_id,))
        actual = cursor.fetchone()
        if not actual:
            return None

        nuevo_dominio = dominio if dominio is not None else actual["dominio"]
        nuevo_subtitulo = subtitulo if subtitulo is not None else actual["subtitulo"]
        nueva_descripcion = descripcion if descripcion is not None else actual["descripcion"]
        nuevo_orden = orden if orden is not None else actual["orden"]
        nuevo_activo = (1 if activo else 0) if activo is not None else actual["activo"]

        cursor.execute(
            """
            UPDATE Archivo_Ingenieria
            SET dominio=?, subtitulo=?, descripcion=?, orden=?, activo=?
            WHERE id = ?;
            """,
            (nuevo_dominio, nuevo_subtitulo, nueva_descripcion, nuevo_orden, nuevo_activo, archivo_id),
        )
        conn.commit()

        cursor.execute("SELECT * FROM Archivo_Ingenieria WHERE id = ?;", (archivo_id,))
        row = cursor.fetchone()
        res = dict(row)
        res["activo"] = bool(res["activo"])
        return res


def borrado_logico_archivo(archivo_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Archivo_Ingenieria SET activo = 0 WHERE id = ?;", (archivo_id,))
        conn.commit()
        return cursor.rowcount > 0


def obtener_archivo_activo() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Archivo_Ingenieria WHERE activo = 1 ORDER BY orden ASC;")
        filas = []
        for r in cursor.fetchall():
            item = dict(r)
            item["activo"] = bool(item["activo"])
            filas.append(item)
        return filas


def obtener_todo_el_archivo() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Archivo_Ingenieria ORDER BY orden ASC;")
        filas = []
        for r in cursor.fetchall():
            item = dict(r)
            item["activo"] = bool(item["activo"])
            filas.append(item)
        return filas


# ==================== ENLACES DE CONTACTO ====================


def crear_enlace_contacto(
    titulo: str,
    subtitulo: str = "",
    url: str = "",
    tipo: str = "otro",
    orden: int = 0,
) -> dict:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO Enlaces_Contacto (titulo, subtitulo, url, tipo, orden, activo)
            VALUES (?, ?, ?, ?, ?, 1);
            """,
            (titulo, subtitulo, url, tipo, orden),
        )
        conn.commit()
        nuevo_id = cursor.lastrowid
        cursor.execute("SELECT * FROM Enlaces_Contacto WHERE id = ?;", (nuevo_id,))
        row = cursor.fetchone()
        res = dict(row)
        res["activo"] = bool(res["activo"])
        return res


def actualizar_enlace_contacto(
    enlace_id: int,
    titulo: Optional[str] = None,
    subtitulo: Optional[str] = None,
    url: Optional[str] = None,
    tipo: Optional[str] = None,
    orden: Optional[int] = None,
    activo: Optional[bool] = None,
) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Enlaces_Contacto WHERE id = ?;", (enlace_id,))
        actual = cursor.fetchone()
        if not actual:
            return None

        nuevo_titulo = titulo if titulo is not None else actual["titulo"]
        nuevo_subtitulo = subtitulo if subtitulo is not None else actual["subtitulo"]
        nueva_url = url if url is not None else actual["url"]
        nuevo_tipo = tipo if tipo is not None else actual["tipo"]
        nuevo_orden = orden if orden is not None else actual["orden"]
        nuevo_activo = (1 if activo else 0) if activo is not None else actual["activo"]

        cursor.execute(
            """
            UPDATE Enlaces_Contacto
            SET titulo=?, subtitulo=?, url=?, tipo=?, orden=?, activo=?
            WHERE id = ?;
            """,
            (nuevo_titulo, nuevo_subtitulo, nueva_url, nuevo_tipo, nuevo_orden, nuevo_activo, enlace_id),
        )
        conn.commit()

        cursor.execute("SELECT * FROM Enlaces_Contacto WHERE id = ?;", (enlace_id,))
        row = cursor.fetchone()
        res = dict(row)
        res["activo"] = bool(res["activo"])
        return res


def borrado_logico_enlace(enlace_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Enlaces_Contacto SET activo = 0 WHERE id = ?;", (enlace_id,))
        conn.commit()
        return cursor.rowcount > 0


def obtener_enlaces_activos() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Enlaces_Contacto WHERE activo = 1 ORDER BY orden ASC;")
        filas = []
        for r in cursor.fetchall():
            item = dict(r)
            item["activo"] = bool(item["activo"])
            filas.append(item)
        return filas


def obtener_todos_los_enlaces() -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Enlaces_Contacto ORDER BY orden ASC;")
        filas = []
        for r in cursor.fetchall():
            item = dict(r)
            item["activo"] = bool(item["activo"])
            filas.append(item)
        return filas


# ==================== SECCIONES PERSONALIZADAS & ELEMENTOS ====================


def obtener_secciones_custom(solo_activas: bool = False) -> list[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if solo_activas:
            cursor.execute("SELECT * FROM Secciones_Personalizadas WHERE activo = 1 ORDER BY orden ASC, id ASC;")
        else:
            cursor.execute("SELECT * FROM Secciones_Personalizadas ORDER BY orden ASC, id ASC;")
        secciones = []
        for s in cursor.fetchall():
            sec = dict(s)
            sec["activo"] = bool(sec["activo"])
            if solo_activas:
                cursor.execute(
                    "SELECT * FROM Elementos_Seccion WHERE seccion_id = ? AND activo = 1 ORDER BY orden ASC, id ASC;",
                    (sec["id"],),
                )
            else:
                cursor.execute(
                    "SELECT * FROM Elementos_Seccion WHERE seccion_id = ? ORDER BY orden ASC, id ASC;",
                    (sec["id"],),
                )
            items = []
            for it in cursor.fetchall():
                d = dict(it)
                d["activo"] = bool(d["activo"])
                items.append(d)
            sec["items"] = items
            secciones.append(sec)
        return secciones


def crear_seccion_custom(
    titulo: str,
    numero_etiqueta: str = "//",
    subtitulo: str = "",
    color_acento: str = "blue",
    imagen_url: str = "",
    video_url: str = "",
    enlace_url: str = "",
    enlace_texto: str = "",
    orden: int = 0,
) -> dict:
    slug_base = generate_slug(titulo)
    slug = slug_base
    contador = 1
    with get_db_connection() as conn:
        cursor = conn.cursor()
        while True:
            cursor.execute("SELECT id FROM Secciones_Personalizadas WHERE slug = ?;", (slug,))
            if not cursor.fetchone():
                break
            contador += 1
            slug = f"{slug_base}-{contador}"

        if orden == 0:
            cursor.execute("SELECT COALESCE(MAX(orden), 0) + 1 FROM Secciones_Personalizadas;")
            orden = cursor.fetchone()[0]

        cursor.execute(
            """
            INSERT INTO Secciones_Personalizadas
                (slug, numero_etiqueta, titulo, subtitulo, color_acento, imagen_url, video_url, enlace_url, enlace_texto, orden, activo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
            """,
            (slug, numero_etiqueta, titulo, subtitulo, color_acento, imagen_url, video_url, enlace_url, enlace_texto, orden),
        )
        conn.commit()
        nuevo_id = cursor.lastrowid
        cursor.execute("SELECT * FROM Secciones_Personalizadas WHERE id = ?;", (nuevo_id,))
        res = dict(cursor.fetchone())
        res["activo"] = bool(res["activo"])
        res["items"] = []
        return res


def actualizar_seccion_custom(seccion_id: int, **kwargs) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Secciones_Personalizadas WHERE id = ?;", (seccion_id,))
        actual = cursor.fetchone()
        if not actual:
            return None

        campos = dict(actual)
        for k in ["numero_etiqueta", "titulo", "subtitulo", "color_acento", "imagen_url", "video_url", "enlace_url", "enlace_texto", "orden"]:
            if kwargs.get(k) is not None:
                campos[k] = kwargs[k]
        if kwargs.get("activo") is not None:
            campos["activo"] = 1 if kwargs["activo"] else 0

        cursor.execute(
            """
            UPDATE Secciones_Personalizadas
            SET numero_etiqueta=?, titulo=?, subtitulo=?, color_acento=?, imagen_url=?,
                video_url=?, enlace_url=?, enlace_texto=?, orden=?, activo=?
            WHERE id = ?;
            """,
            (
                campos["numero_etiqueta"],
                campos["titulo"],
                campos["subtitulo"],
                campos["color_acento"],
                campos["imagen_url"],
                campos["video_url"],
                campos["enlace_url"],
                campos["enlace_texto"],
                campos["orden"],
                campos["activo"],
                seccion_id,
            ),
        )
        conn.commit()
    return next((s for s in obtener_secciones_custom() if s["id"] == seccion_id), None)


def eliminar_seccion_custom(seccion_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Elementos_Seccion WHERE seccion_id = ?;", (seccion_id,))
        cursor.execute("DELETE FROM Secciones_Personalizadas WHERE id = ?;", (seccion_id,))
        conn.commit()
        return cursor.rowcount > 0


def crear_elemento_seccion(
    seccion_id: int,
    titulo: str,
    subtitulo: str = "",
    descripcion: str = "",
    badge_extra: str = "",
    imagen_url: str = "",
    video_url: str = "",
    enlace_url: str = "",
    enlace_texto: str = "",
    orden: int = 0,
) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM Secciones_Personalizadas WHERE id = ?;", (seccion_id,))
        if not cursor.fetchone():
            return None

        if orden == 0:
            cursor.execute("SELECT COALESCE(MAX(orden), 0) + 1 FROM Elementos_Seccion WHERE seccion_id = ?;", (seccion_id,))
            orden = cursor.fetchone()[0]

        cursor.execute(
            """
            INSERT INTO Elementos_Seccion
                (seccion_id, titulo, subtitulo, descripcion, badge_extra, imagen_url, video_url, enlace_url, enlace_texto, orden, activo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
            """,
            (seccion_id, titulo, subtitulo, descripcion, badge_extra, imagen_url, video_url, enlace_url, enlace_texto, orden),
        )
        conn.commit()
        nuevo_id = cursor.lastrowid
        cursor.execute("SELECT * FROM Elementos_Seccion WHERE id = ?;", (nuevo_id,))
        res = dict(cursor.fetchone())
        res["activo"] = bool(res["activo"])
        return res


def actualizar_elemento_seccion(item_id: int, **kwargs) -> Optional[dict]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Elementos_Seccion WHERE id = ?;", (item_id,))
        actual = cursor.fetchone()
        if not actual:
            return None

        campos = dict(actual)
        for k in ["titulo", "subtitulo", "descripcion", "badge_extra", "imagen_url", "video_url", "enlace_url", "enlace_texto", "orden"]:
            if kwargs.get(k) is not None:
                campos[k] = kwargs[k]
        if kwargs.get("activo") is not None:
            campos["activo"] = 1 if kwargs["activo"] else 0

        cursor.execute(
            """
            UPDATE Elementos_Seccion
            SET titulo=?, subtitulo=?, descripcion=?, badge_extra=?, imagen_url=?,
                video_url=?, enlace_url=?, enlace_texto=?, orden=?, activo=?
            WHERE id = ?;
            """,
            (
                campos["titulo"],
                campos["subtitulo"],
                campos["descripcion"],
                campos["badge_extra"],
                campos["imagen_url"],
                campos["video_url"],
                campos["enlace_url"],
                campos["enlace_texto"],
                campos["orden"],
                campos["activo"],
                item_id,
            ),
        )
        conn.commit()
        cursor.execute("SELECT * FROM Elementos_Seccion WHERE id = ?;", (item_id,))
        res = dict(cursor.fetchone())
        res["activo"] = bool(res["activo"])
        return res


def eliminar_elemento_seccion(item_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Elementos_Seccion WHERE id = ?;", (item_id,))
        conn.commit()
        return cursor.rowcount > 0


if __name__ == "__main__":
    init_db()
