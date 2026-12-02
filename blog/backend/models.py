"""
Pydantic Models for Blog CMS REST API
Full-Site Management: Posts, Profile, Projects & Lifestyle (/uses)
With Universal Media (Photos, Videos) and Adaptive Links Support
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict

# --- MULTIMEDIA UPLOAD ---

class UploadRequest(BaseModel):
    filename: str = Field(..., description="Nombre del archivo con extensión, ej: photo.jpg, demo.mp4")
    data_base64: str = Field(..., description="Contenido en Base64 (data:image/... o raw base64)")

class UploadResponse(BaseModel):
    success: bool
    filename: str
    url: str
    size_bytes: int
    content_type: str

# --- POSTS ---

class PostBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=250, description="Título del artículo")
    slug: Optional[str] = Field(None, description="Slug URL único")
    excerpt: Optional[str] = Field("", description="Resumen o bajada editorial")
    content: str = Field(..., description="Cuerpo del artículo en formato Markdown o texto")
    category: str = Field("backend", description="Categoría clave: backend, movil, matematicas, cloud, general")
    category_label: Optional[str] = Field(None, description="Etiqueta visible, ej. #backend")
    read_time: Optional[str] = Field("5 min de lectura", description="Tiempo estimado de lectura")
    date_display: Optional[str] = Field(None, description="Fecha visible formato YYYY.MM")
    code_file: Optional[str] = Field("", description="Nombre del archivo de código")
    code_lang: Optional[str] = Field("", description="Lenguaje / versión del código")
    code_snippet: Optional[str] = Field("", description="Snippet de código de ejemplo")
    is_published: bool = Field(True, description="Estado de publicación (True = visible, False = borrador)")
    is_featured_home: bool = Field(True, description="¿Mostrar en la sección de Escritos Seleccionados del Inicio?")
    image_url: Optional[str] = Field("", description="URL de foto o portada del artículo")
    video_url: Optional[str] = Field("", description="URL de video explicativo/demo (YouTube, Vimeo, MP4)")
    link_url: Optional[str] = Field("", description="Enlace de referencia externa, paper o repositorio")
    link_label: Optional[str] = Field("", description="Texto visible del enlace, ej: Paper Original ↗")

class PostCreate(PostBase):
    pass

class PostUpdate(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    excerpt: Optional[str] = None
    content: Optional[str] = None
    category: Optional[str] = None
    category_label: Optional[str] = None
    read_time: Optional[str] = None
    date_display: Optional[str] = None
    code_file: Optional[str] = None
    code_lang: Optional[str] = None
    code_snippet: Optional[str] = None
    is_published: Optional[bool] = None
    is_featured_home: Optional[bool] = None
    image_url: Optional[str] = None
    video_url: Optional[str] = None
    link_url: Optional[str] = None
    link_label: Optional[str] = None

class PostResponse(BaseModel):
    id: int
    title: str
    slug: str
    excerpt: str
    content: str
    category: str
    category_label: str
    read_time: str
    date_display: str
    code_file: str
    code_lang: str
    code_snippet: str
    is_published: bool
    is_featured_home: bool
    image_url: str = ""
    video_url: str = ""
    link_url: str = ""
    link_label: str = ""
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

# --- PERFIL / INICIO ---

class ProfileUpdate(BaseModel):
    headline: str = Field(..., min_length=5, description="Titular principal del Home")
    bio: str = Field(..., min_length=10, description="Biografía o resumen descriptivo")
    status_text: str = Field(..., min_length=5, description="Línea de estado actual o ubicación")
    avatar_url: Optional[str] = Field("", description="URL de foto/avatar del perfil")
    banner_url: Optional[str] = Field("", description="URL de foto/banner de fondo")
    banner_video_url: Optional[str] = Field("", description="URL de video loop de fondo")
    github_url: Optional[str] = Field("", description="Enlace a perfil de GitHub")
    linkedin_url: Optional[str] = Field("", description="Enlace a perfil de LinkedIn")
    twitter_url: Optional[str] = Field("", description="Enlace a perfil de Twitter/X")
    email_url: Optional[str] = Field("", description="Email de contacto o mailto:")
    custom_link_url: Optional[str] = Field("", description="Enlace personalizado adicional")
    custom_link_label: Optional[str] = Field("", description="Texto para el enlace personalizado")

class ProfileResponse(BaseModel):
    id: int
    headline: str
    bio: str
    status_text: str
    avatar_url: str = ""
    banner_url: str = ""
    banner_video_url: str = ""
    github_url: str = ""
    linkedin_url: str = ""
    twitter_url: str = ""
    email_url: str = ""
    custom_link_url: str = ""
    custom_link_label: str = ""
    updated_at: str
    featured_project_id: Optional[int] = None
    featured_post_ids: Optional[List[int]] = None

class FeaturedPostsUpdateRequest(BaseModel):
    post_ids: List[int] = Field(..., description="Lista de IDs de publicaciones seleccionadas para el inicio")

class FeaturedProjectUpdateRequest(BaseModel):
    project_id: int = Field(..., description="ID del proyecto insignia a destacar en el inicio")

# --- PROYECTOS ---

class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=2, description="Nombre del proyecto")
    slug: Optional[str] = Field(None, description="Slug identificador")
    description: str = Field(..., min_length=5, description="Descripción técnica")
    tech_stack: str = Field(..., description="Stack tecnológico, ej: TypeScript · Tailwind · PostgreSQL")
    case_study_url: Optional[str] = Field("#", description="Enlace al caso de estudio")
    code_url: Optional[str] = Field("#", description="Enlace al repositorio de código")
    image_url: Optional[str] = Field("", description="URL de la imagen/mockup")
    video_url: Optional[str] = Field("", description="URL de video de demo (YouTube, MP4, Vimeo)")
    demo_url: Optional[str] = Field("", description="Enlace directo a demo interactiva")
    extra_link_url: Optional[str] = Field("", description="Enlace adicional adaptable")
    extra_link_label: Optional[str] = Field("", description="Texto del enlace adicional")
    is_flagship: bool = Field(False, description="¿Es el proyecto insignia destacado?")
    display_order: int = Field(0, description="Orden de aparición")

class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    tech_stack: Optional[str] = None
    case_study_url: Optional[str] = None
    code_url: Optional[str] = None
    image_url: Optional[str] = None
    video_url: Optional[str] = None
    demo_url: Optional[str] = None
    extra_link_url: Optional[str] = None
    extra_link_label: Optional[str] = None
    is_flagship: Optional[bool] = None
    display_order: Optional[int] = None

class ProjectResponse(BaseModel):
    id: int
    title: str
    slug: str
    description: str
    tech_stack: str
    case_study_url: str
    code_url: str
    image_url: str
    video_url: str = ""
    demo_url: str = ""
    extra_link_url: str = ""
    extra_link_label: str = ""
    is_flagship: bool
    display_order: int
    created_at: str
    updated_at: str

# --- LIFESTYLE: HARDWARE (/uses) ---

class HardwareItemCreate(BaseModel):
    category_label: str = Field(..., description="Categoría: PANTALLA, ESTACIÓN DE TRABAJO, PERIFÉRICOS, etc.")
    name: str = Field(..., description="Nombre del dispositivo/hardware")
    description: str = Field(..., description="Detalles y especificaciones")
    display_order: int = Field(0, description="Orden de aparición")

class HardwareItemResponse(BaseModel):
    id: int
    category_label: str
    name: str
    description: str
    display_order: int

# --- LIFESTYLE: FRAGANCIAS ---

class FragranceCreate(BaseModel):
    name: str = Field(..., description="Nombre del perfume")
    brand: str = Field(..., description="Marca / Diseñador y concentración (EDP, EDT)")
    notes: str = Field(..., description="Notas olfativas principales")
    occasion: str = Field(..., description="Ocasión de uso, ej: [Noche / Clima Frío]")
    display_order: int = Field(0, description="Orden")

class FragranceResponse(BaseModel):
    id: int
    name: str
    brand: str
    notes: str
    occasion: str
    display_order: int

# --- LIFESTYLE: GAMING & MEDIOS ---

class GamingMediaCreate(BaseModel):
    title: str = Field(..., description="Título del juego o medio")
    platform: str = Field(..., description="Plataforma, ej: PC, Switch, PS5")
    tag: str = Field(..., description="Etiqueta, ej: Ray Tracing Overdrive, Táctico")
    notes: str = Field(..., description="Micro-reseña o comentario de experiencia")
    display_order: int = Field(0, description="Orden")

class GamingMediaResponse(BaseModel):
    id: int
    title: str
    platform: str
    tag: str
    notes: str
    display_order: int

# --- LIFESTYLE: SECCIONES DINÁMICAS & ELEMENTOS CON MULTIMEDIA Y ENLACES ---

class LifestyleItemBase(BaseModel):
    title: str = Field(..., min_length=1, description="Nombre o título del elemento")
    subtitle: Optional[str] = Field("", description="Subtítulo, marca, categoría o plataforma")
    description: Optional[str] = Field("", description="Detalles, notas u observaciones")
    extra_badge: Optional[str] = Field("", description="Etiqueta extra, ej: [Uso Diario], [Noche / Clima Frío]")
    image_url: Optional[str] = Field("", description="URL de foto/preview del elemento")
    video_url: Optional[str] = Field("", description="URL de video del elemento")
    link_url: Optional[str] = Field("", description="Enlace adaptable (tienda, steam, ficha, repo)")
    link_label: Optional[str] = Field("", description="Texto del enlace, ej: Comprar ↗, Ver Ficha ↗")
    display_order: int = Field(0, description="Orden de aparición")

class LifestyleItemCreate(LifestyleItemBase):
    pass

class LifestyleItemUpdate(BaseModel):
    title: Optional[str] = None
    subtitle: Optional[str] = None
    description: Optional[str] = None
    extra_badge: Optional[str] = None
    image_url: Optional[str] = None
    video_url: Optional[str] = None
    link_url: Optional[str] = None
    link_label: Optional[str] = None
    display_order: Optional[int] = None

class LifestyleItemResponse(BaseModel):
    id: int
    section_id: int
    title: str
    subtitle: str
    description: str
    extra_badge: str
    image_url: str = ""
    video_url: str = ""
    link_url: str = ""
    link_label: str = ""
    display_order: int
    created_at: str
    updated_at: str

class LifestyleSectionBase(BaseModel):
    number_label: str = Field("04", description="Número visible de sección, ej: 01, 02, 03, 04")
    title: str = Field(..., min_length=2, description="Título visible de la sección")
    subtitle: Optional[str] = Field("", description="Subtítulo o badge descriptor, ej: rotación de temporada")
    accent_color: str = Field("amber", description="Color de acento: cyan, amber, emerald, purple, rose")
    image_url: Optional[str] = Field("", description="URL de foto/banner de cabecera de la sección")
    video_url: Optional[str] = Field("", description="URL de video showcase de la sección")
    link_url: Optional[str] = Field("", description="Enlace adaptable de la sección")
    link_label: Optional[str] = Field("", description="Texto del enlace")
    display_order: int = Field(0, description="Orden de aparición")

class LifestyleSectionCreate(LifestyleSectionBase):
    slug: Optional[str] = Field(None, description="Slug identificador opcional")

class LifestyleSectionUpdate(BaseModel):
    number_label: Optional[str] = None
    title: Optional[str] = None
    subtitle: Optional[str] = None
    accent_color: Optional[str] = None
    image_url: Optional[str] = None
    video_url: Optional[str] = None
    link_url: Optional[str] = None
    link_label: Optional[str] = None
    display_order: Optional[int] = None

class LifestyleSectionResponse(BaseModel):
    id: int
    slug: str
    number_label: str
    title: str
    subtitle: str
    accent_color: str
    image_url: str = ""
    video_url: str = ""
    link_url: str = ""
    link_label: str = ""
    display_order: int
    items: List[LifestyleItemResponse] = []
    created_at: str
    updated_at: str

# --- LIFESTYLE BUNDLE ---

class LifestyleBundleResponse(BaseModel):
    hardware: List[HardwareItemResponse]
    fragrances: List[FragranceResponse]
    gaming: List[GamingMediaResponse]
    sections: List[LifestyleSectionResponse] = []

# --- GENERAL / STATS ---

class StatsResponse(BaseModel):
    total_posts: int
    published_posts: int
    draft_posts: int
    total_projects: int
    total_hardware: int
    total_fragrances: int
    total_gaming: int
    categories: Dict[str, int]
    system_status: str

class AuthLoginRequest(BaseModel):
    key: str = Field(..., description="Clave maestra de administración")

class AuthLoginResponse(BaseModel):
    authenticated: bool
    message: str
    token: Optional[str] = None
