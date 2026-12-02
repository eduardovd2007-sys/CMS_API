from __future__ import annotations

import json
import os
import re
import sqlite3
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional

DB_PATH = Path(__file__).parent / "promo.db"
ADMIN_TOKEN = os.environ["PROMO_ADMIN_TOKEN"]


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def generate_slug(texto: str) -> str:
    texto_norm = unicodedata.normalize("NFKD", texto)
    texto_ascii = "".join(c for c in texto_norm if not unicodedata.combining(c))
    limpio = re.sub(r"[^\w\s-]", "", texto_ascii).strip().lower()
    slug = re.sub(r"[-\s]+", "-", limpio)
    return slug or "item"


def verificar_token(token: Optional[str]) -> bool:
    if not token or not isinstance(token, str):
        return False
    limpio = token.replace("Bearer ", "").strip()
    return limpio == ADMIN_TOKEN


def _normalizar_proyecto(row_dict: Dict[str, Any]) -> Dict[str, Any]:
    row_dict["activo"] = bool(row_dict.get("activo", 1))
    row_dict["es_destacado"] = bool(row_dict.get("es_destacado", 0))
    row_dict.setdefault("imagen_url", "")
    row_dict.setdefault("video_url", "")
    row_dict.setdefault("demo_url", "")
    return row_dict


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
                img_portada VARCHAR(255) DEFAULT '',
                estado VARCHAR(20) DEFAULT 'BORRADOR',
                autor_id VARCHAR(50) DEFAULT 'promo-admin',
                resumen TEXT DEFAULT '',
                categoria VARCHAR(80) DEFAULT 'Producto',
                video_url VARCHAR(255) DEFAULT '',
                enlace_url VARCHAR(255) DEFAULT '',
                enlace_texto VARCHAR(100) DEFAULT '',
                es_destacado BOOLEAN DEFAULT 0,
                fecha_act TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Secciones_Landing (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                clave_seccion VARCHAR(50) UNIQUE NOT NULL,
                titulo VARCHAR(150) NOT NULL,
                cuerpo_texto TEXT NOT NULL,
                cta_texto VARCHAR(120) DEFAULT '',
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
                imagen_url VARCHAR(255) DEFAULT '',
                video_url VARCHAR(255) DEFAULT '',
                demo_url VARCHAR(255) DEFAULT '',
                es_destacado BOOLEAN DEFAULT 0,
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
            CREATE TABLE IF NOT EXISTS Enlace_Contacto (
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

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS Secciones_Personalizadas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug VARCHAR(120) UNIQUE NOT NULL,
                numero_etiqueta VARCHAR(20) DEFAULT '04',
                titulo VARCHAR(150) NOT NULL,
                subtitulo TEXT DEFAULT '',
                color_acento VARCHAR(40) DEFAULT '#D94E28',
                imagen_url VARCHAR(255) DEFAULT '',
                video_url VARCHAR(255) DEFAULT '',
                enlace_url VARCHAR(255) DEFAULT '',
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
                badge_extra VARCHAR(60) DEFAULT '',
                imagen_url VARCHAR(255) DEFAULT '',
                video_url VARCHAR(255) DEFAULT '',
                enlace_url VARCHAR(255) DEFAULT '',
                enlace_texto VARCHAR(100) DEFAULT '',
                orden INTEGER DEFAULT 0,
                activo BOOLEAN DEFAULT 1,
                FOREIGN KEY (seccion_id) REFERENCES Secciones_Personalizadas(id) ON DELETE CASCADE
            );
            """
        )

        cursor.execute("SELECT COUNT(*) FROM Secciones_Landing")
        if cursor.fetchone()[0] == 0:
            cursor.executemany(
                """
                INSERT INTO Secciones_Landing (clave_seccion, titulo, cuerpo_texto, cta_texto, orden, activo)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        "hero",
                        "Un solo estudio editorial para todos tus sitios web.",
                        "Centraliza tu Landing Page, tu Blog técnico y cualquier proyecto nuevo desde una sola consola. Sin acoplar diseño ni repetir backends: conecta un endpoint REST, autentica tu token y publica al instante.",
                        "Probar simulador multi-sitio",
                        1,
                        1,
                    ),
                    (
                        "arquitectura_intro",
                        "Diseñado para crecer con cada página que lances.",
                        "Headless CMS · FastAPI, SQLite 3FN & REST API",
                        "Explorar API REST",
                        2,
                        1,
                    ),
                ],
            )

        cursor.execute("SELECT COUNT(*) FROM Proyectos")
        if cursor.fetchone()[0] == 0:
            cursor.executemany(
                """
                INSERT INTO Proyectos (
                    titulo, subtitulo, descripcion, badge_estado,
                    detalles_json, etiquetas, enlace_url, enlace_texto,
                    imagen_url, video_url, demo_url, es_destacado, orden, activo
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        "Mi Landing (Portafolio)",
                        "DANIELVAZQUEZ.DEV // BRUTALISTA",
                        "Portafolio brutalista de ingeniería conectado por REST API con proyectos, archivo técnico y secciones dinámicas.",
                        "PRODUCCIÓN",
                        json.dumps(
                            [
                                {
                                    "titulo": "[01] ESTÉTICA BRUTALISTA //",
                                    "descripcion": "Diseño modular de alto contraste independiente del almacenamiento SQLite.",
                                },
                                {
                                    "titulo": "[02] SECCIONES DINÁMICAS //",
                                    "descripcion": "Creación de nuevas secciones y tarjetas multimedia sin tocar HTML.",
                                },
                            ],
                            ensure_ascii=False,
                        ),
                        "HTML5, Tailwind, FastAPI, SQLite",
                        "/landing/",
                        "VER LANDING [↗]",
                        "",
                        "",
                        "/cms/",
                        1,
                        1,
                        1,
                    ),
                    (
                        "Mi Blog (eduardo.dev)",
                        "QUIET TERMINAL // DIGITAL GARDEN",
                        "Blog técnico minimalista en modo oscuro con editor Markdown, snippets, proyectos flagship y secciones /uses.",
                        "BLOG API",
                        json.dumps(
                            [
                                {
                                    "titulo": "[01] MARKDOWN EN VIVO //",
                                    "descripcion": "Vista previa dark terminal actualizada en tiempo real al escribir.",
                                },
                                {
                                    "titulo": "[02] MULTIMEDIA & /USES //",
                                    "descripcion": "Subida de imágenes y gestión modular de secciones de estilo y equipo.",
                                },
                            ],
                            ensure_ascii=False,
                        ),
                        "Markdown, FastAPI, SQLite, /uploads",
                        "/blog/",
                        "VER BLOG [↗]",
                        "",
                        "",
                        "/cms/",
                        0,
                        2,
                        1,
                    ),
                ],
            )

        cursor.execute("SELECT COUNT(*) FROM Archivo_Ingenieria")
        if cursor.fetchone()[0] == 0:
            cursor.executemany(
                """
                INSERT INTO Archivo_Ingenieria (dominio, subtitulo, descripcion, orden, activo)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        "01 · Registro ilimitado",
                        "MULTI-SITIO",
                        "Agrega cualquier sitio compatible con Blog Full API o Landing API, verifica si su servidor responde en vivo y cambia de espacio de trabajo en un clic.",
                        1,
                        1,
                    ),
                    (
                        "02 · Libertad visual total",
                        "HEADLESS",
                        "Administra al mismo tiempo un portafolio brutalista claro y un digital garden en modo oscuro sin contaminar la base de datos con HTML embebido.",
                        2,
                        1,
                    ),
                    (
                        "03 · Cascada InkStack",
                        "3 CAPAS",
                        "Sistema jerárquico en 3 capas (Sitio -> Escenario -> Bloque) que compila variables CSS limpias y JSON listo para inyectar en cualquier frontend.",
                        3,
                        1,
                    ),
                ],
            )

        cursor.execute("SELECT COUNT(*) FROM Enlace_Contacto")
        if cursor.fetchone()[0] == 0:
            cursor.executemany(
                """
                INSERT INTO Enlace_Contacto (titulo, subtitulo, url, tipo, orden, activo)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    ("Abrir CMS Studio", "Panel multi-sitio completo", "/cms/", "otro", 1, 1),
                    ("Ver Landing", "danielvazquez.dev", "/landing/", "otro", 2, 1),
                    ("Ver Blog", "eduardo.dev", "/blog/", "otro", 3, 1),
                ],
            )

        conn.commit()


# ── LECTURA PÚBLICA ──────────────────────────────────────────────────────

def obtener_contenido_publico() -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Secciones_Landing WHERE activo = 1 ORDER BY orden ASC")
        secciones = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM Proyectos WHERE activo = 1 ORDER BY es_destacado DESC, orden ASC, id DESC")
        proyectos = [_normalizar_proyecto(dict(r)) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM Archivo_Ingenieria WHERE activo = 1 ORDER BY orden ASC, id ASC")
        archivo = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM Enlace_Contacto WHERE activo = 1 ORDER BY orden ASC, id ASC")
        contacto = [dict(r) for r in cursor.fetchall()]

        cursor.execute("SELECT * FROM Articulos_Blog WHERE estado = 'PUBLICADO' ORDER BY id DESC")
        posts = [dict(r) for r in cursor.fetchall()]

    secciones_custom = listar_secciones_custom(solo_activas=True)
    return {
        "secciones": secciones,
        "posts": posts,
        "proyectos": proyectos,
        "archivo": archivo,
        "contacto": contacto,
        "secciones_custom": secciones_custom,
    }


# ── CRUD PROYECTOS ───────────────────────────────────────────────────────

def listar_todos_proyectos() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Proyectos ORDER BY es_destacado DESC, orden ASC, id DESC")
        return [_normalizar_proyecto(dict(r)) for r in cursor.fetchall()]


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
) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if es_destacado:
            cursor.execute("UPDATE Proyectos SET es_destacado = 0")
        cursor.execute(
            """
            INSERT INTO Proyectos (
                titulo, subtitulo, descripcion, badge_estado, detalles_json,
                etiquetas, enlace_url, enlace_texto, orden, activo,
                imagen_url, video_url, demo_url, es_destacado
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?)
            """,
            (
                titulo.strip(), subtitulo.strip(), descripcion.strip(), badge_estado.strip(),
                detalles_json, etiquetas.strip(), enlace_url.strip(), enlace_texto.strip(),
                orden, imagen_url.strip(), video_url.strip(), demo_url.strip(), 1 if es_destacado else 0,
            ),
        )
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM Proyectos WHERE id = ?", (new_id,))
        return _normalizar_proyecto(dict(cursor.fetchone()))


def actualizar_proyecto(proyecto_id: int, **campos: Any) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Proyectos WHERE id = ?", (proyecto_id,))
        if not cursor.fetchone():
            return None
        updates, params = [], []
        allowed = {
            "titulo", "subtitulo", "descripcion", "badge_estado", "detalles_json",
            "etiquetas", "enlace_url", "enlace_texto", "orden", "activo",
            "imagen_url", "video_url", "demo_url", "es_destacado",
        }
        for key, val in campos.items():
            if key in allowed and val is not None:
                if key == "es_destacado" and bool(val):
                    cursor.execute("UPDATE Proyectos SET es_destacado = 0")
                updates.append(f"{key} = ?")
                if key in ("activo", "es_destacado"):
                    params.append(1 if val else 0)
                else:
                    params.append(val.strip() if isinstance(val, str) else val)
        if updates:
            params.append(proyecto_id)
            cursor.execute(f"UPDATE Proyectos SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
        cursor.execute("SELECT * FROM Proyectos WHERE id = ?", (proyecto_id,))
        return _normalizar_proyecto(dict(cursor.fetchone()))


def destacar_proyecto(proyecto_id: int) -> Optional[Dict[str, Any]]:
    return actualizar_proyecto(proyecto_id, es_destacado=True)


def borrado_logico_proyecto(proyecto_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Proyectos SET activo = 0 WHERE id = ?", (proyecto_id,))
        conn.commit()
        return cursor.rowcount > 0


# ── CRUD ARCHIVO DE INGENIERÍA ───────────────────────────────────────────

def listar_todo_archivo() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Archivo_Ingenieria ORDER BY orden ASC, id ASC")
        return [dict(r) for r in cursor.fetchall()]


def crear_archivo(dominio: str, subtitulo: str = "", descripcion: str = "", orden: int = 0) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO Archivo_Ingenieria (dominio, subtitulo, descripcion, orden, activo) VALUES (?, ?, ?, ?, 1)",
            (dominio.strip(), subtitulo.strip(), descripcion.strip(), orden),
        )
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM Archivo_Ingenieria WHERE id = ?", (new_id,))
        return dict(cursor.fetchone())


def actualizar_archivo(archivo_id: int, **campos: Any) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Archivo_Ingenieria WHERE id = ?", (archivo_id,))
        if not cursor.fetchone():
            return None
        updates, params = [], []
        for key in ("dominio", "subtitulo", "descripcion", "orden", "activo"):
            val = campos.get(key)
            if val is not None:
                updates.append(f"{key} = ?")
                params.append((1 if val else 0) if key == "activo" else (val.strip() if isinstance(val, str) else val))
        if updates:
            params.append(archivo_id)
            cursor.execute(f"UPDATE Archivo_Ingenieria SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
        cursor.execute("SELECT * FROM Archivo_Ingenieria WHERE id = ?", (archivo_id,))
        return dict(cursor.fetchone())


def borrado_logico_archivo(archivo_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Archivo_Ingenieria SET activo = 0 WHERE id = ?", (archivo_id,))
        conn.commit()
        return cursor.rowcount > 0


# ── CRUD CONTACTO ────────────────────────────────────────────────────────

def listar_todo_contacto() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Enlace_Contacto ORDER BY orden ASC, id ASC")
        return [dict(r) for r in cursor.fetchall()]


def crear_contacto(titulo: str, url: str, subtitulo: str = "", tipo: str = "otro", orden: int = 0) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO Enlace_Contacto (titulo, subtitulo, url, tipo, orden, activo) VALUES (?, ?, ?, ?, ?, 1)",
            (titulo.strip(), subtitulo.strip(), url.strip(), tipo.strip(), orden),
        )
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM Enlace_Contacto WHERE id = ?", (new_id,))
        return dict(cursor.fetchone())


def actualizar_contacto(contacto_id: int, **campos: Any) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Enlace_Contacto WHERE id = ?", (contacto_id,))
        if not cursor.fetchone():
            return None
        updates, params = [], []
        for key in ("titulo", "subtitulo", "url", "tipo", "orden", "activo"):
            val = campos.get(key)
            if val is not None:
                updates.append(f"{key} = ?")
                params.append((1 if val else 0) if key == "activo" else (val.strip() if isinstance(val, str) else val))
        if updates:
            params.append(contacto_id)
            cursor.execute(f"UPDATE Enlace_Contacto SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
        cursor.execute("SELECT * FROM Enlace_Contacto WHERE id = ?", (contacto_id,))
        return dict(cursor.fetchone())


def borrado_logico_contacto(contacto_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Enlace_Contacto SET activo = 0 WHERE id = ?", (contacto_id,))
        conn.commit()
        return cursor.rowcount > 0


# ── CRUD SECCIONES LANDING & POSTS ───────────────────────────────────────

def listar_todas_secciones() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Secciones_Landing ORDER BY orden ASC")
        return [dict(r) for r in cursor.fetchall()]


def actualizar_seccion(clave_seccion: str, **campos: Any) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Secciones_Landing WHERE clave_seccion = ?", (clave_seccion,))
        if not cursor.fetchone():
            return None
        updates, params = [], []
        for key in ("titulo", "cuerpo_texto", "cta_texto", "orden", "activo"):
            val = campos.get(key)
            if val is not None:
                updates.append(f"{key} = ?")
                params.append((1 if val else 0) if key == "activo" else (val.strip() if isinstance(val, str) else val))
        if updates:
            params.append(clave_seccion)
            cursor.execute(f"UPDATE Secciones_Landing SET {', '.join(updates)} WHERE clave_seccion = ?", params)
            conn.commit()
        cursor.execute("SELECT * FROM Secciones_Landing WHERE clave_seccion = ?", (clave_seccion,))
        return dict(cursor.fetchone())


def listar_todos_posts() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Articulos_Blog ORDER BY id DESC")
        return [dict(r) for r in cursor.fetchall()]


def crear_post(titulo: str, contenido: str, img_portada: str = "") -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        base = generate_slug(titulo)
        slug = base
        idx = 1
        while True:
            cursor.execute("SELECT id FROM Articulos_Blog WHERE slug = ?", (slug,))
            if not cursor.fetchone():
                break
            slug = f"{base}-{idx}"
            idx += 1
        cursor.execute(
            "INSERT INTO Articulos_Blog (titulo, slug, contenido, img_portada, estado) VALUES (?, ?, ?, ?, 'BORRADOR')",
            (titulo.strip(), slug, contenido.strip(), img_portada.strip()),
        )
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM Articulos_Blog WHERE id = ?", (new_id,))
        return dict(cursor.fetchone())


def actualizar_post(post_id: int, **campos: Any) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Articulos_Blog WHERE id = ?", (post_id,))
        if not cursor.fetchone():
            return None
        updates, params = [], []
        for key in ("titulo", "contenido", "img_portada", "estado"):
            val = campos.get(key)
            if val is not None:
                updates.append(f"{key} = ?")
                params.append(val.strip() if isinstance(val, str) else val)
        if updates:
            params.append(post_id)
            cursor.execute(f"UPDATE Articulos_Blog SET {', '.join(updates)}, fecha_act = CURRENT_TIMESTAMP WHERE id = ?", params)
            conn.commit()
        cursor.execute("SELECT * FROM Articulos_Blog WHERE id = ?", (post_id,))
        return dict(cursor.fetchone())


def borrado_logico_post(post_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Articulos_Blog SET estado = 'BORRADOR', fecha_act = CURRENT_TIMESTAMP WHERE id = ?", (post_id,))
        conn.commit()
        return cursor.rowcount > 0


# ── CRUD SECCIONES PERSONALIZADAS & ELEMENTOS ────────────────────────────

def listar_secciones_custom(solo_activas: bool = False) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if solo_activas:
            cursor.execute("SELECT * FROM Secciones_Personalizadas WHERE activo = 1 ORDER BY orden ASC, id ASC")
        else:
            cursor.execute("SELECT * FROM Secciones_Personalizadas ORDER BY orden ASC, id ASC")
        secciones = []
        for s_row in cursor.fetchall():
            sec = dict(s_row)
            sec["activo"] = bool(sec.get("activo", 1))
            if solo_activas:
                cursor.execute("SELECT * FROM Elementos_Seccion WHERE seccion_id = ? AND activo = 1 ORDER BY orden ASC, id ASC", (sec["id"],))
            else:
                cursor.execute("SELECT * FROM Elementos_Seccion WHERE seccion_id = ? ORDER BY orden ASC, id ASC", (sec["id"],))
            items = []
            for i_row in cursor.fetchall():
                item = dict(i_row)
                item["activo"] = bool(item.get("activo", 1))
                items.append(item)
            sec["items"] = items
            secciones.append(sec)
        return secciones


def crear_seccion_custom(
    titulo: str,
    numero_etiqueta: str = "04",
    subtitulo: str = "",
    color_acento: str = "#D94E28",
    imagen_url: str = "",
    video_url: str = "",
    enlace_url: str = "",
    enlace_texto: str = "",
    orden: int = 0,
    slug: Optional[str] = None,
) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        base = generate_slug(slug or titulo)
        cand = base
        idx = 1
        while True:
            cursor.execute("SELECT id FROM Secciones_Personalizadas WHERE slug = ?", (cand,))
            if not cursor.fetchone():
                break
            cand = f"{base}-{idx}"
            idx += 1
        cursor.execute(
            """
            INSERT INTO Secciones_Personalizadas (
                slug, numero_etiqueta, titulo, subtitulo, color_acento,
                imagen_url, video_url, enlace_url, enlace_texto, orden, activo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                cand, numero_etiqueta.strip(), titulo.strip(), subtitulo.strip(),
                color_acento.strip(), imagen_url.strip(), video_url.strip(),
                enlace_url.strip(), enlace_texto.strip(), orden,
            ),
        )
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM Secciones_Personalizadas WHERE id = ?", (new_id,))
        sec = dict(cursor.fetchone())
        sec["activo"] = bool(sec.get("activo", 1))
        sec["items"] = []
        return sec


def actualizar_seccion_custom(seccion_id: int, **campos: Any) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Secciones_Personalizadas WHERE id = ?", (seccion_id,))
        if not cursor.fetchone():
            return None
        updates, params = [], []
        for key in ("numero_etiqueta", "titulo", "subtitulo", "color_acento", "imagen_url", "video_url", "enlace_url", "enlace_texto", "orden", "activo"):
            val = campos.get(key)
            if val is not None:
                updates.append(f"{key} = ?")
                params.append((1 if val else 0) if key == "activo" else (val.strip() if isinstance(val, str) else val))
        if updates:
            params.append(seccion_id)
            cursor.execute(f"UPDATE Secciones_Personalizadas SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
        for sec in listar_secciones_custom():
            if sec["id"] == seccion_id:
                return sec
        return None


def eliminar_seccion_custom(seccion_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Elementos_Seccion WHERE seccion_id = ?", (seccion_id,))
        cursor.execute("DELETE FROM Secciones_Personalizadas WHERE id = ?", (seccion_id,))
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
) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM Secciones_Personalizadas WHERE id = ?", (seccion_id,))
        if not cursor.fetchone():
            return None
        cursor.execute(
            """
            INSERT INTO Elementos_Seccion (
                seccion_id, titulo, subtitulo, descripcion, badge_extra,
                imagen_url, video_url, enlace_url, enlace_texto, orden, activo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                seccion_id, titulo.strip(), subtitulo.strip(), descripcion.strip(),
                badge_extra.strip(), imagen_url.strip(), video_url.strip(),
                enlace_url.strip(), enlace_texto.strip(), orden,
            ),
        )
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM Elementos_Seccion WHERE id = ?", (new_id,))
        item = dict(cursor.fetchone())
        item["activo"] = bool(item.get("activo", 1))
        return item


def actualizar_elemento_seccion(item_id: int, **campos: Any) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Elementos_Seccion WHERE id = ?", (item_id,))
        if not cursor.fetchone():
            return None
        updates, params = [], []
        for key in ("titulo", "subtitulo", "descripcion", "badge_extra", "imagen_url", "video_url", "enlace_url", "enlace_texto", "orden", "activo"):
            val = campos.get(key)
            if val is not None:
                updates.append(f"{key} = ?")
                params.append((1 if val else 0) if key == "activo" else (val.strip() if isinstance(val, str) else val))
        if updates:
            params.append(item_id)
            cursor.execute(f"UPDATE Elementos_Seccion SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
        cursor.execute("SELECT * FROM Elementos_Seccion WHERE id = ?", (item_id,))
        item = dict(cursor.fetchone())
        item["activo"] = bool(item.get("activo", 1))
        return item


def eliminar_elemento_seccion(item_id: int) -> bool:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Elementos_Seccion WHERE id = ?", (item_id,))
        conn.commit()
        return cursor.rowcount > 0
