"""
Main FastAPI Application for Eduardo's Blog CMS
API-First REST Architecture with full site control:
Posts, Profile (Hero & Bio), Projects & Lifestyle (/uses).
"""

import os
import re
import secrets
from datetime import datetime
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, HTTPException, Header, Depends, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.staticfiles import StaticFiles

import strawberry
from strawberry.fastapi import GraphQLRouter

from .database import get_connection, init_db
from .models import (
    UploadRequest,
    UploadResponse,
    PostCreate,
    PostUpdate,
    PostResponse,
    ProfileUpdate,
    ProfileResponse,
    FeaturedPostsUpdateRequest,
    FeaturedProjectUpdateRequest,
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    HardwareItemCreate,
    HardwareItemResponse,
    FragranceCreate,
    FragranceResponse,
    GamingMediaCreate,
    GamingMediaResponse,
    LifestyleItemCreate,
    LifestyleItemUpdate,
    LifestyleItemResponse,
    LifestyleSectionCreate,
    LifestyleSectionUpdate,
    LifestyleSectionResponse,
    LifestyleBundleResponse,
    StatsResponse,
    AuthLoginRequest,
    AuthLoginResponse
)

ADMIN_SECRET_KEY = os.environ["CMS_ADMIN_KEY"]
ACTIVE_TOKENS = set()

app = FastAPI(
    title="eduardo.dev Full CMS — REST API",
    description="API-First Content Management System para administrar todas las secciones de eduardo.dev: Artículos, Inicio/Perfil, Proyectos y Estilo & /uses.",
    version="2.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")




def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[áàäâ]", "a", text)
    text = re.sub(r"[éèëê]", "e", text)
    text = re.sub(r"[íìïî]", "i", text)
    text = re.sub(r"[óòöô]", "o", text)
    text = re.sub(r"[úùüû]", "u", text)
    text = re.sub(r"[ñ]", "n", text)
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text.strip("-")

def estimate_read_time(content: str) -> str:
    words = len(content.split())
    minutes = max(1, round(words / 200))
    return f"{minutes} min de lectura"

def verify_admin(
    authorization: Optional[str] = Header(None),
    x_admin_key: Optional[str] = Header(None)
):
    if x_admin_key and x_admin_key == ADMIN_SECRET_KEY:
        return True

    if authorization:
        parts = authorization.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            token = parts[1]
            if token in ACTIVE_TOKENS or token == ADMIN_SECRET_KEY:
                return True

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales de administración inválidas. Acceso denegado."
    )

@app.on_event("startup")
def startup_event():
    init_db()

@app.get("/", tags=["Health"])
def health_check():
    return {
        "status": "online",
        "service": "eduardo.dev CMS REST API",
        "version": "2.1.0",
        "docs": "/docs",
        "graphql": "/graphql",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/upload", response_model=UploadResponse, tags=["Media Upload"])
def upload_media_file(
    payload: UploadRequest,
    is_admin: bool = Depends(verify_admin)
):
    """
    Sube un archivo multimedia (imagen o video) codificado en Base64
    y devuelve su URL estática accesible vía /uploads/...
    """
    import base64
    import mimetypes

    clean_name = re.sub(r'[^a-zA-Z0-9_.-]', '_', payload.filename)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    token = secrets.token_hex(4)
    name_parts = os.path.splitext(clean_name)
    ext = name_parts[1].lower() if name_parts[1] else ".bin"
    final_filename = f"{name_parts[0][:30]}_{timestamp}_{token}{ext}"

    raw_b64 = payload.data_base64
    if "," in raw_b64:
        _, raw_b64 = raw_b64.split(",", 1)

    try:
        file_bytes = base64.b64decode(raw_b64)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error decodificando Base64: {str(e)}")

    file_path = os.path.join(UPLOAD_DIR, final_filename)
    with open(file_path, "wb") as f:
        f.write(file_bytes)

    content_type = mimetypes.guess_type(final_filename)[0] or "application/octet-stream"

    return UploadResponse(
        success=True,
        filename=final_filename,
        url=f"/uploads/{final_filename}",
        size_bytes=len(file_bytes),
        content_type=content_type
    )

# ==========================================
# 1. AUTENTICACIÓN
# ==========================================

@app.post("/api/auth/login", response_model=AuthLoginResponse, tags=["Auth"])
def admin_login(payload: AuthLoginRequest):
    if payload.key == ADMIN_SECRET_KEY:
        token = secrets.token_hex(16)
        ACTIVE_TOKENS.add(token)
        return AuthLoginResponse(
            authenticated=True,
            message="Autenticación exitosa en el CMS",
            token=token
        )
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Clave de administración incorrecta"
    )

# ==========================================
# 2. PERFIL / INICIO (HERO, BIO, STATUS)
# ==========================================

@app.get("/api/profile", response_model=ProfileResponse, tags=["Profile"])
def get_profile():
    """Obtiene los datos del perfil y encabezado principal del Home."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM site_profile WHERE id = 1")
    row = cursor.fetchone()

    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Perfil no inicializado")

    # Obtener el proyecto insignia destacado actual
    cursor.execute("SELECT id FROM projects WHERE is_flagship = 1 LIMIT 1")
    flagship_row = cursor.fetchone()
    featured_project_id = flagship_row["id"] if flagship_row else None

    # Obtener los IDs de artículos destacados en el inicio
    cursor.execute("SELECT id FROM posts WHERE is_featured_home = 1 AND is_published = 1 ORDER BY date_display DESC, id DESC")
    featured_rows = cursor.fetchall()
    featured_post_ids = [r["id"] for r in featured_rows]

    conn.close()

    return ProfileResponse(
        id=row["id"],
        headline=row["headline"],
        bio=row["bio"],
        status_text=row["status_text"],
        avatar_url=row["avatar_url"] if "avatar_url" in row.keys() and row["avatar_url"] else "",
        banner_url=row["banner_url"] if "banner_url" in row.keys() and row["banner_url"] else "",
        banner_video_url=row["banner_video_url"] if "banner_video_url" in row.keys() and row["banner_video_url"] else "",
        github_url=row["github_url"] if "github_url" in row.keys() and row["github_url"] else "",
        linkedin_url=row["linkedin_url"] if "linkedin_url" in row.keys() and row["linkedin_url"] else "",
        twitter_url=row["twitter_url"] if "twitter_url" in row.keys() and row["twitter_url"] else "",
        email_url=row["email_url"] if "email_url" in row.keys() and row["email_url"] else "",
        custom_link_url=row["custom_link_url"] if "custom_link_url" in row.keys() and row["custom_link_url"] else "",
        custom_link_label=row["custom_link_label"] if "custom_link_label" in row.keys() and row["custom_link_label"] else "",
        updated_at=row["updated_at"],
        featured_project_id=featured_project_id,
        featured_post_ids=featured_post_ids
    )

@app.put("/api/profile", response_model=ProfileResponse, tags=["Profile"])
def update_profile(
    payload: ProfileUpdate,
    is_admin: bool = Depends(verify_admin)
):
    """Actualiza el titular, bio y status del inicio (requiere admin)."""
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
    UPDATE site_profile
    SET headline = ?, bio = ?, status_text = ?,
        avatar_url = ?, banner_url = ?, banner_video_url = ?,
        github_url = ?, linkedin_url = ?, twitter_url = ?,
        email_url = ?, custom_link_url = ?, custom_link_label = ?,
        updated_at = ?
    WHERE id = 1
    """, (
        payload.headline, payload.bio, payload.status_text,
        payload.avatar_url or "", payload.banner_url or "", payload.banner_video_url or "",
        payload.github_url or "", payload.linkedin_url or "", payload.twitter_url or "",
        payload.email_url or "", payload.custom_link_url or "", payload.custom_link_label or "",
        now
    ))

    conn.commit()
    conn.close()
    return get_profile()

@app.put("/api/profile/featured-posts", tags=["Profile"])
def update_featured_posts(
    payload: FeaturedPostsUpdateRequest,
    is_admin: bool = Depends(verify_admin)
):
    """Actualiza la selección de publicaciones destacadas en el Inicio (requiere admin)."""
    conn = get_connection()
    cursor = conn.cursor()

    # Desmarcar todas
    cursor.execute("UPDATE posts SET is_featured_home = 0")

    # Marcar los seleccionados
    if payload.post_ids:
        placeholders = ",".join("?" for _ in payload.post_ids)
        cursor.execute(f"UPDATE posts SET is_featured_home = 1 WHERE id IN ({placeholders})", payload.post_ids)

    conn.commit()
    conn.close()
    return {"success": True, "message": "Selección de escritos en el inicio actualizada", "featured_post_ids": payload.post_ids}

@app.put("/api/profile/featured-project/{project_id}", tags=["Profile"])
def set_featured_project(
    project_id: int,
    is_admin: bool = Depends(verify_admin)
):
    """Establece cuál proyecto protagoniza la portada en '02 / PROYECTO DESTACADO'."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM projects WHERE id = ?", (project_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")

    cursor.execute("UPDATE projects SET is_flagship = 0")
    cursor.execute("UPDATE projects SET is_flagship = 1 WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()
    return {"success": True, "message": f"'{row['title']}' establecido como proyecto destacado", "featured_project_id": project_id}

# ==========================================
# 3. PUBLICACIONES / BLOG (CRUD)
# ==========================================

@app.get("/api/posts", response_model=List[PostResponse], tags=["Posts"])
def list_posts(
    category: Optional[str] = None,
    published_only: bool = True,
    featured_home_only: bool = False,
    search: Optional[str] = None
):
    conn = get_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM posts WHERE 1=1"
    params = []

    if published_only:
        query += " AND is_published = 1"

    if featured_home_only:
        query += " AND is_featured_home = 1"

    if category and category != "all":
        query += " AND (category = ? OR category_label = ?)"
        params.extend([category, f"#{category}"])

    if search:
        query += " AND (title LIKE ? OR excerpt LIKE ? OR content LIKE ?)"
        wildcard = f"%{search}%"
        params.extend([wildcard, wildcard, wildcard])

    query += " ORDER BY date_display DESC, id DESC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    return [
        PostResponse(
            id=row["id"],
            title=row["title"],
            slug=row["slug"],
            excerpt=row["excerpt"] or "",
            content=row["content"] or "",
            category=row["category"],
            category_label=row["category_label"],
            read_time=row["read_time"] or "5 min de lectura",
            date_display=row["date_display"] or "",
            code_file=row["code_file"] or "",
            code_lang=row["code_lang"] or "",
            code_snippet=row["code_snippet"] or "",
            is_published=bool(row["is_published"]),
            is_featured_home=bool(row["is_featured_home"]) if "is_featured_home" in row.keys() else True,
            image_url=row["image_url"] if "image_url" in row.keys() and row["image_url"] else "",
            video_url=row["video_url"] if "video_url" in row.keys() and row["video_url"] else "",
            link_url=row["link_url"] if "link_url" in row.keys() and row["link_url"] else "",
            link_label=row["link_label"] if "link_label" in row.keys() and row["link_label"] else "",
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )
        for row in rows
    ]

@app.get("/api/posts/{slug_or_id}", response_model=PostResponse, tags=["Posts"])
def get_post(slug_or_id: str):
    conn = get_connection()
    cursor = conn.cursor()

    if slug_or_id.isdigit():
        cursor.execute("SELECT * FROM posts WHERE id = ?", (int(slug_or_id),))
    else:
        cursor.execute("SELECT * FROM posts WHERE slug = ?", (slug_or_id,))

    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Publicación no encontrada")

    return PostResponse(
        id=row["id"],
        title=row["title"],
        slug=row["slug"],
        excerpt=row["excerpt"] or "",
        content=row["content"] or "",
        category=row["category"],
        category_label=row["category_label"],
        read_time=row["read_time"] or "5 min de lectura",
        date_display=row["date_display"] or "",
        code_file=row["code_file"] or "",
        code_lang=row["code_lang"] or "",
        code_snippet=row["code_snippet"] or "",
        is_published=bool(row["is_published"]),
        is_featured_home=bool(row["is_featured_home"]) if "is_featured_home" in row.keys() else True,
        image_url=row["image_url"] if "image_url" in row.keys() and row["image_url"] else "",
        video_url=row["video_url"] if "video_url" in row.keys() and row["video_url"] else "",
        link_url=row["link_url"] if "link_url" in row.keys() and row["link_url"] else "",
        link_label=row["link_label"] if "link_label" in row.keys() and row["link_label"] else "",
        created_at=row["created_at"],
        updated_at=row["updated_at"]
    )

@app.post("/api/posts", response_model=PostResponse, status_code=status.HTTP_201_CREATED, tags=["Posts"])
def create_post(post: PostCreate, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()

    slug = post.slug if post.slug and post.slug.strip() else slugify(post.title)
    cursor.execute("SELECT id FROM posts WHERE slug = ?", (slug,))
    if cursor.fetchone():
        slug = f"{slug}-{secrets.token_hex(2)}"

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    date_display = post.date_display or datetime.now().strftime("%Y.%m")
    category_label = post.category_label or f"#{post.category}"
    read_time = post.read_time or estimate_read_time(post.content)

    cursor.execute("""
    INSERT INTO posts (
        title, slug, excerpt, content, category, category_label,
        read_time, date_display, code_file, code_lang, code_snippet,
        is_published, is_featured_home, image_url, video_url, link_url, link_label,
        created_at, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        post.title, slug, post.excerpt or "", post.content, post.category,
        category_label, read_time, date_display, post.code_file or "",
        post.code_lang or "", post.code_snippet or "",
        1 if post.is_published else 0,
        1 if post.is_featured_home else 0,
        post.image_url or "", post.video_url or "", post.link_url or "", post.link_label or "",
        now, now
    ))

    post_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return get_post(str(post_id))

@app.put("/api/posts/{post_id}", response_model=PostResponse, tags=["Posts"])
def update_post(post_id: int, post: PostUpdate, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM posts WHERE id = ?", (post_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Publicación no encontrada")

    updates, params = [], []
    fields = [
        "title", "slug", "excerpt", "content", "category", "category_label",
        "read_time", "date_display", "code_file", "code_lang", "code_snippet",
        "image_url", "video_url", "link_url", "link_label"
    ]
    for f in fields:
        val = getattr(post, f)
        if val is not None:
            updates.append(f"{f} = ?")
            params.append(val)

    if post.is_published is not None:
        updates.append("is_published = ?")
        params.append(1 if post.is_published else 0)

    if post.is_featured_home is not None:
        updates.append("is_featured_home = ?")
        params.append(1 if post.is_featured_home else 0)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    updates.append("updated_at = ?")
    params.append(now)
    params.append(post_id)

    cursor.execute(f"UPDATE posts SET {', '.join(updates)} WHERE id = ?", params)
    conn.commit()
    conn.close()

    return get_post(str(post_id))

@app.delete("/api/posts/{post_id}", tags=["Posts"])
def delete_post(post_id: int, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT title FROM posts WHERE id = ?", (post_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Publicación no encontrada")

    title = row["title"]
    cursor.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()

    return {"success": True, "message": f"Publicación '{title}' eliminada exitosamente."}

# ==========================================
# 4. PROYECTOS & SISTEMAS (CRUD)
# ==========================================

@app.get("/api/projects", response_model=List[ProjectResponse], tags=["Projects"])
def list_projects():
    """Obtiene todos los proyectos ordenados por prioridad y destacados."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM projects ORDER BY is_flagship DESC, display_order ASC, id ASC")
    rows = cursor.fetchall()
    conn.close()

    return [
        ProjectResponse(
            id=r["id"],
            title=r["title"],
            slug=r["slug"],
            description=r["description"],
            tech_stack=r["tech_stack"],
            case_study_url=r["case_study_url"] or "#",
            code_url=r["code_url"] or "#",
            image_url=r["image_url"] or "",
            video_url=r["video_url"] if "video_url" in r.keys() and r["video_url"] else "",
            demo_url=r["demo_url"] if "demo_url" in r.keys() and r["demo_url"] else "",
            extra_link_url=r["extra_link_url"] if "extra_link_url" in r.keys() and r["extra_link_url"] else "",
            extra_link_label=r["extra_link_label"] if "extra_link_label" in r.keys() and r["extra_link_label"] else "",
            is_flagship=bool(r["is_flagship"]),
            display_order=r["display_order"],
            created_at=r["created_at"],
            updated_at=r["updated_at"]
        )
        for r in rows
    ]

@app.post("/api/projects", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED, tags=["Projects"])
def create_project(project: ProjectCreate, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()

    slug = project.slug if project.slug and project.slug.strip() else slugify(project.title)
    cursor.execute("SELECT id FROM projects WHERE slug = ?", (slug,))
    if cursor.fetchone():
        slug = f"{slug}-{secrets.token_hex(2)}"

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
    INSERT INTO projects (
        title, slug, description, tech_stack, case_study_url, code_url, image_url,
        video_url, demo_url, extra_link_url, extra_link_label,
        is_flagship, display_order, created_at, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        project.title, slug, project.description, project.tech_stack,
        project.case_study_url or "#", project.code_url or "#", project.image_url or "",
        project.video_url or "", project.demo_url or "", project.extra_link_url or "", project.extra_link_label or "",
        1 if project.is_flagship else 0, project.display_order, now, now
    ))

    proj_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return get_project(proj_id)

def get_project(proj_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM projects WHERE id = ?", (proj_id,))
    r = cursor.fetchone()
    conn.close()
    if not r:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    return ProjectResponse(
        id=r["id"], title=r["title"], slug=r["slug"], description=r["description"],
        tech_stack=r["tech_stack"], case_study_url=r["case_study_url"] or "#",
        code_url=r["code_url"] or "#", image_url=r["image_url"] or "",
        video_url=r["video_url"] if "video_url" in r.keys() and r["video_url"] else "",
        demo_url=r["demo_url"] if "demo_url" in r.keys() and r["demo_url"] else "",
        extra_link_url=r["extra_link_url"] if "extra_link_url" in r.keys() and r["extra_link_url"] else "",
        extra_link_label=r["extra_link_label"] if "extra_link_label" in r.keys() and r["extra_link_label"] else "",
        is_flagship=bool(r["is_flagship"]), display_order=r["display_order"],
        created_at=r["created_at"], updated_at=r["updated_at"]
    )

@app.put("/api/projects/{project_id}", response_model=ProjectResponse, tags=["Projects"])
def update_project(project_id: int, project: ProjectUpdate, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM projects WHERE id = ?", (project_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")

    updates, params = [], []
    fields = ["title", "slug", "description", "tech_stack", "case_study_url", "code_url", "image_url", "video_url", "demo_url", "extra_link_url", "extra_link_label", "display_order"]
    for f in fields:
        val = getattr(project, f)
        if val is not None:
            updates.append(f"{f} = ?")
            params.append(val)

    if project.is_flagship is not None:
        if project.is_flagship:
            cursor.execute("UPDATE projects SET is_flagship = 0")
        updates.append("is_flagship = ?")
        params.append(1 if project.is_flagship else 0)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    updates.append("updated_at = ?")
    params.append(now)
    params.append(project_id)

    cursor.execute(f"UPDATE projects SET {', '.join(updates)} WHERE id = ?", params)
    conn.commit()
    conn.close()
    return get_project(project_id)

@app.delete("/api/projects/{project_id}", tags=["Projects"])
def delete_project(project_id: int, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Proyecto eliminado exitosamente."}

# ==========================================
# 5. ESTILO & /USES (SECCIONES DINÁMICAS & ELEMENTOS)
# ==========================================

def get_all_lifestyle_sections_with_items(cursor) -> List[LifestyleSectionResponse]:
    cursor.execute("SELECT * FROM lifestyle_sections ORDER BY display_order ASC, id ASC")
    sections_rows = cursor.fetchall()
    result = []
    for s in sections_rows:
        cursor.execute("SELECT * FROM lifestyle_items WHERE section_id = ? ORDER BY display_order ASC, id ASC", (s["id"],))
        item_rows = cursor.fetchall()
        items = [
            LifestyleItemResponse(
                id=it["id"],
                section_id=it["section_id"],
                title=it["title"],
                subtitle=it["subtitle"] or "",
                description=it["description"] or "",
                extra_badge=it["extra_badge"] or "",
                image_url=it["image_url"] if "image_url" in it.keys() and it["image_url"] else "",
                video_url=it["video_url"] if "video_url" in it.keys() and it["video_url"] else "",
                link_url=it["link_url"] if "link_url" in it.keys() and it["link_url"] else "",
                link_label=it["link_label"] if "link_label" in it.keys() and it["link_label"] else "",
                display_order=it["display_order"],
                created_at=it["created_at"],
                updated_at=it["updated_at"]
            )
            for it in item_rows
        ]
        result.append(
            LifestyleSectionResponse(
                id=s["id"],
                slug=s["slug"],
                number_label=s["number_label"],
                title=s["title"],
                subtitle=s["subtitle"] or "",
                accent_color=s["accent_color"] or "amber",
                image_url=s["image_url"] if "image_url" in s.keys() and s["image_url"] else "",
                video_url=s["video_url"] if "video_url" in s.keys() and s["video_url"] else "",
                link_url=s["link_url"] if "link_url" in s.keys() and s["link_url"] else "",
                link_label=s["link_label"] if "link_label" in s.keys() and s["link_label"] else "",
                display_order=s["display_order"],
                items=items,
                created_at=s["created_at"],
                updated_at=s["updated_at"]
            )
        )
    return result

@app.get("/api/lifestyle", response_model=LifestyleBundleResponse, tags=["Lifestyle"])
def get_lifestyle_bundle():
    """Obtiene todos los elementos y secciones dinámicas de /uses."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM hardware_items ORDER BY display_order ASC, id ASC")
    hw_rows = cursor.fetchall()

    cursor.execute("SELECT * FROM fragrances ORDER BY display_order ASC, id ASC")
    frag_rows = cursor.fetchall()

    cursor.execute("SELECT * FROM gaming_media ORDER BY display_order ASC, id ASC")
    game_rows = cursor.fetchall()

    sections = get_all_lifestyle_sections_with_items(cursor)
    conn.close()

    return LifestyleBundleResponse(
        hardware=[HardwareItemResponse(id=r["id"], category_label=r["category_label"], name=r["name"], description=r["description"], display_order=r["display_order"]) for r in hw_rows],
        fragrances=[FragranceResponse(id=r["id"], name=r["name"], brand=r["brand"], notes=r["notes"], occasion=r["occasion"], display_order=r["display_order"]) for r in frag_rows],
        gaming=[GamingMediaResponse(id=r["id"], title=r["title"], platform=r["platform"], tag=r["tag"], notes=r["notes"], display_order=r["display_order"]) for r in game_rows],
        sections=sections
    )

@app.get("/api/lifestyle/sections", response_model=List[LifestyleSectionResponse], tags=["Lifestyle"])
def list_lifestyle_sections():
    """Obtiene todas las secciones dinámicas de Estilo de Vida (/uses) con sus elementos."""
    conn = get_connection()
    cursor = conn.cursor()
    sections = get_all_lifestyle_sections_with_items(cursor)
    conn.close()
    return sections

@app.post("/api/lifestyle/sections", response_model=LifestyleSectionResponse, status_code=status.HTTP_201_CREATED, tags=["Lifestyle"])
def create_lifestyle_section(
    payload: LifestyleSectionCreate,
    is_admin: bool = Depends(verify_admin)
):
    """Crea una nueva sección personalizada en Estilo de Vida (requiere admin)."""
    conn = get_connection()
    cursor = conn.cursor()

    slug = payload.slug if payload.slug and payload.slug.strip() else slugify(payload.title)
    cursor.execute("SELECT id FROM lifestyle_sections WHERE slug = ?", (slug,))
    if cursor.fetchone():
        slug = f"{slug}-{secrets.token_hex(2)}"

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Si display_order es 0, ponerlo al final
    display_order = payload.display_order
    if display_order == 0:
        cursor.execute("SELECT COALESCE(MAX(display_order), 0) + 1 AS next_order FROM lifestyle_sections")
        display_order = cursor.fetchone()["next_order"]

    cursor.execute("""
    INSERT INTO lifestyle_sections (slug, number_label, title, subtitle, accent_color, image_url, video_url, link_url, link_label, display_order, created_at, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (slug, payload.number_label, payload.title, payload.subtitle or "", payload.accent_color, payload.image_url or "", payload.video_url or "", payload.link_url or "", payload.link_label or "", display_order, now, now))

    sec_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return LifestyleSectionResponse(
        id=sec_id,
        slug=slug,
        number_label=payload.number_label,
        title=payload.title,
        subtitle=payload.subtitle or "",
        accent_color=payload.accent_color,
        image_url=payload.image_url or "",
        video_url=payload.video_url or "",
        link_url=payload.link_url or "",
        link_label=payload.link_label or "",
        display_order=display_order,
        items=[],
        created_at=now,
        updated_at=now
    )

@app.put("/api/lifestyle/sections/{section_id}", response_model=LifestyleSectionResponse, tags=["Lifestyle"])
def update_lifestyle_section(
    section_id: int,
    payload: LifestyleSectionUpdate,
    is_admin: bool = Depends(verify_admin)
):
    """Actualiza una sección existente de Estilo de Vida (requiere admin)."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM lifestyle_sections WHERE id = ?", (section_id,))
    existing = cursor.fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Sección de estilo de vida no encontrada")

    updates, params = [], []
    for f in ["number_label", "title", "subtitle", "accent_color", "image_url", "video_url", "link_url", "link_label", "display_order"]:
        val = getattr(payload, f)
        if val is not None:
            updates.append(f"{f} = ?")
            params.append(val)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    updates.append("updated_at = ?")
    params.append(now)
    params.append(section_id)

    if updates:
        cursor.execute(f"UPDATE lifestyle_sections SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()

    sections = get_all_lifestyle_sections_with_items(cursor)
    conn.close()

    updated = next((s for s in sections if s.id == section_id), None)
    if not updated:
        raise HTTPException(status_code=404, detail="Error recuperando sección actualizada")
    return updated

@app.delete("/api/lifestyle/sections/{section_id}", tags=["Lifestyle"])
def delete_lifestyle_section(
    section_id: int,
    is_admin: bool = Depends(verify_admin)
):
    """Elimina una sección completa de Estilo de Vida junto con todos sus elementos (requiere admin)."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT title FROM lifestyle_sections WHERE id = ?", (section_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Sección no encontrada")

    title = row["title"]
    cursor.execute("DELETE FROM lifestyle_items WHERE section_id = ?", (section_id,))
    cursor.execute("DELETE FROM lifestyle_sections WHERE id = ?", (section_id,))
    conn.commit()
    conn.close()

    return {"success": True, "message": f"Sección '{title}' y todos sus elementos fueron eliminados correctamente."}

@app.post("/api/lifestyle/sections/{section_id}/items", response_model=LifestyleItemResponse, status_code=status.HTTP_201_CREATED, tags=["Lifestyle"])
def create_lifestyle_item(
    section_id: int,
    payload: LifestyleItemCreate,
    is_admin: bool = Depends(verify_admin)
):
    """Agrega un elemento a una sección de Estilo de Vida (requiere admin)."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM lifestyle_sections WHERE id = ?", (section_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Sección no encontrada")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    display_order = payload.display_order
    if display_order == 0:
        cursor.execute("SELECT COALESCE(MAX(display_order), 0) + 1 AS next_order FROM lifestyle_items WHERE section_id = ?", (section_id,))
        display_order = cursor.fetchone()["next_order"]

    cursor.execute("""
    INSERT INTO lifestyle_items (section_id, title, subtitle, description, extra_badge, image_url, video_url, link_url, link_label, display_order, created_at, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (section_id, payload.title, payload.subtitle or "", payload.description or "", payload.extra_badge or "", payload.image_url or "", payload.video_url or "", payload.link_url or "", payload.link_label or "", display_order, now, now))

    item_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return LifestyleItemResponse(
        id=item_id,
        section_id=section_id,
        title=payload.title,
        subtitle=payload.subtitle or "",
        description=payload.description or "",
        extra_badge=payload.extra_badge or "",
        image_url=payload.image_url or "",
        video_url=payload.video_url or "",
        link_url=payload.link_url or "",
        link_label=payload.link_label or "",
        display_order=display_order,
        created_at=now,
        updated_at=now
    )

@app.put("/api/lifestyle/items/{item_id}", response_model=LifestyleItemResponse, tags=["Lifestyle"])
def update_lifestyle_item(
    item_id: int,
    payload: LifestyleItemUpdate,
    is_admin: bool = Depends(verify_admin)
):
    """Actualiza cualquier campo de un elemento de estilo de vida (requiere admin)."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM lifestyle_items WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Elemento no encontrado")

    updates, params = [], []
    for f in ["title", "subtitle", "description", "extra_badge", "image_url", "video_url", "link_url", "link_label", "display_order"]:
        val = getattr(payload, f)
        if val is not None:
            updates.append(f"{f} = ?")
            params.append(val)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    updates.append("updated_at = ?")
    params.append(now)
    params.append(item_id)

    cursor.execute(f"UPDATE lifestyle_items SET {', '.join(updates)} WHERE id = ?", params)
    conn.commit()

    cursor.execute("SELECT * FROM lifestyle_items WHERE id = ?", (item_id,))
    updated = cursor.fetchone()
    conn.close()

    return LifestyleItemResponse(
        id=updated["id"],
        section_id=updated["section_id"],
        title=updated["title"],
        subtitle=updated["subtitle"] or "",
        description=updated["description"] or "",
        extra_badge=updated["extra_badge"] or "",
        image_url=updated["image_url"] if "image_url" in updated.keys() and updated["image_url"] else "",
        video_url=updated["video_url"] if "video_url" in updated.keys() and updated["video_url"] else "",
        link_url=updated["link_url"] if "link_url" in updated.keys() and updated["link_url"] else "",
        link_label=updated["link_label"] if "link_label" in updated.keys() and updated["link_label"] else "",
        display_order=updated["display_order"],
        created_at=updated["created_at"],
        updated_at=updated["updated_at"]
    )

@app.delete("/api/lifestyle/items/{item_id}", tags=["Lifestyle"])
def delete_lifestyle_item(
    item_id: int,
    is_admin: bool = Depends(verify_admin)
):
    """Elimina un elemento de una sección de estilo de vida (requiere admin)."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT title FROM lifestyle_items WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Elemento no encontrado")

    title = row["title"]
    cursor.execute("DELETE FROM lifestyle_items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()

    return {"success": True, "message": f"Elemento '{title}' eliminado exitosamente."}

# --- Legacy endpoints preservados por compatibilidad retroactiva ---
@app.post("/api/lifestyle/hardware", tags=["Lifestyle"])
def add_hardware(item: HardwareItemCreate, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO hardware_items (category_label, name, description, display_order)
    VALUES (?, ?, ?, ?)
    """, (item.category_label, item.name, item.description, item.display_order))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
    INSERT INTO lifestyle_items (section_id, title, subtitle, description, extra_badge, display_order, created_at, updated_at)
    VALUES (1, ?, ?, ?, '', ?, ?, ?)
    """, (item.name, item.category_label, item.description, item.display_order, now, now))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Dispositivo de hardware agregado."}

@app.delete("/api/lifestyle/hardware/{item_id}", tags=["Lifestyle"])
def delete_hardware(item_id: int, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM hardware_items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Dispositivo de hardware eliminado."}

@app.post("/api/lifestyle/fragrance", tags=["Lifestyle"])
def add_fragrance(item: FragranceCreate, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO fragrances (name, brand, notes, occasion, display_order)
    VALUES (?, ?, ?, ?, ?)
    """, (item.name, item.brand, item.notes, item.occasion, item.display_order))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
    INSERT INTO lifestyle_items (section_id, title, subtitle, description, extra_badge, display_order, created_at, updated_at)
    VALUES (2, ?, ?, ?, ?, ?, ?, ?)
    """, (item.name, item.brand, item.notes, item.occasion, item.display_order, now, now))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Fragancia agregada al archivo."}

@app.delete("/api/lifestyle/fragrance/{item_id}", tags=["Lifestyle"])
def delete_fragrance(item_id: int, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM fragrances WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Fragancia eliminada."}

@app.post("/api/lifestyle/gaming", tags=["Lifestyle"])
def add_gaming(item: GamingMediaCreate, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO gaming_media (title, platform, tag, notes, display_order)
    VALUES (?, ?, ?, ?, ?)
    """, (item.title, item.platform, item.tag, item.notes, item.display_order))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
    INSERT INTO lifestyle_items (section_id, title, subtitle, description, extra_badge, display_order, created_at, updated_at)
    VALUES (3, ?, ?, ?, ?, ?, ?, ?)
    """, (item.title, item.platform, item.notes, item.tag, item.display_order, now, now))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Entrada de juego/medio agregada."}

@app.delete("/api/lifestyle/gaming/{item_id}", tags=["Lifestyle"])
def delete_gaming(item_id: int, is_admin: bool = Depends(verify_admin)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM gaming_media WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Entrada de juego/medio eliminada."}

# ==========================================
# 6. ESTADÍSTICAS Y TELEMETRÍA GLOBAL
# ==========================================

@app.get("/api/stats", response_model=StatsResponse, tags=["Stats"])
def get_stats():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS total FROM posts")
    total_posts = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS published FROM posts WHERE is_published = 1")
    published = cursor.fetchone()["published"]

    cursor.execute("SELECT COUNT(*) AS total FROM projects")
    total_projects = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM hardware_items")
    total_hw = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM fragrances")
    total_frag = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM gaming_media")
    total_game = cursor.fetchone()["total"]

    cursor.execute("SELECT category, COUNT(*) AS count FROM posts GROUP BY category")
    cat_rows = cursor.fetchall()
    categories = {row["category"]: row["count"] for row in cat_rows}

    conn.close()

    return StatsResponse(
        total_posts=total_posts,
        published_posts=published,
        draft_posts=total_posts - published,
        total_projects=total_projects,
        total_hardware=total_hw,
        total_fragrances=total_frag,
        total_gaming=total_game,
        categories=categories,
        system_status="ONLINE • Fast-Path Asynchronous"
    )

# ==========================================
# 7. GRAPHQL ROUTER
# ==========================================

@strawberry.type
class GQLPost:
    id: int
    title: str
    slug: str
    excerpt: str
    content: str
    category: str
    category_label: str
    read_time: str
    date_display: str
    is_published: bool
    is_featured_home: bool

@strawberry.type
class GraphQLQuery:
    @strawberry.field
    def posts(self, category: Optional[str] = None) -> List[GQLPost]:
        conn = get_connection()
        cursor = conn.cursor()
        if category:
            cursor.execute("SELECT * FROM posts WHERE is_published = 1 AND category = ?", (category,))
        else:
            cursor.execute("SELECT * FROM posts WHERE is_published = 1 ORDER BY id DESC")
        rows = cursor.fetchall()
        conn.close()
        return [
            GQLPost(
                id=r["id"],
                title=r["title"],
                slug=r["slug"],
                excerpt=r["excerpt"] or "",
                content=r["content"] or "",
                category=r["category"],
                category_label=r["category_label"],
                read_time=r["read_time"] or "",
                date_display=r["date_display"] or "",
                is_published=bool(r["is_published"]),
                is_featured_home=bool(r["is_featured_home"]) if "is_featured_home" in r.keys() else True
            )
            for r in rows
        ]

schema = strawberry.Schema(query=GraphQLQuery)
graphql_app = GraphQLRouter(schema)
app.include_router(graphql_app, prefix="/graphql", tags=["GraphQL"])
