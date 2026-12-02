"""
Database layer for Eduardo's Personal & Engineering Blog CMS.
Using SQLite with Python's built-in sqlite3.
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "blog.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Tabla de publicaciones
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        slug TEXT UNIQUE NOT NULL,
        excerpt TEXT,
        content TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'backend',
        category_label TEXT NOT NULL DEFAULT '#backend',
        read_time TEXT DEFAULT '6 min de lectura',
        date_display TEXT DEFAULT '',
        code_file TEXT DEFAULT '',
        code_lang TEXT DEFAULT '',
        code_snippet TEXT DEFAULT '',
        is_published INTEGER NOT NULL DEFAULT 1,
        is_featured_home INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """)

    # Migración automática si la tabla posts ya existía sin is_featured_home
    cursor.execute("PRAGMA table_info(posts)")
    post_columns = [col["name"] for col in cursor.fetchall()]
    if "is_featured_home" not in post_columns:
        cursor.execute("ALTER TABLE posts ADD COLUMN is_featured_home INTEGER NOT NULL DEFAULT 1")

    # 2. Tabla de perfil del inicio (Hero & Bio)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS site_profile (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        headline TEXT NOT NULL,
        bio TEXT NOT NULL,
        status_text TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """)

    # 3. Tabla de proyectos de ingeniería
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        slug TEXT UNIQUE NOT NULL,
        description TEXT NOT NULL,
        tech_stack TEXT NOT NULL,
        case_study_url TEXT DEFAULT '#',
        code_url TEXT DEFAULT '#',
        image_url TEXT DEFAULT '',
        is_flagship INTEGER NOT NULL DEFAULT 0,
        display_order INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """)

    # 4. Tabla de hardware y escritorio (/uses)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS hardware_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_label TEXT NOT NULL,
        name TEXT NOT NULL,
        description TEXT NOT NULL,
        display_order INTEGER NOT NULL DEFAULT 0
    );
    """)

    # 5. Tabla de fragancias
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fragrances (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        brand TEXT NOT NULL,
        notes TEXT NOT NULL,
        occasion TEXT NOT NULL,
        display_order INTEGER NOT NULL DEFAULT 0
    );
    """)

    # 6. Tabla de medios y gaming
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS gaming_media (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        platform TEXT NOT NULL,
        tag TEXT NOT NULL,
        notes TEXT NOT NULL,
        display_order INTEGER NOT NULL DEFAULT 0
    );
    """)

    # 7. Tablas dinámicas de secciones y elementos de Estilo de Vida (/uses)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS lifestyle_sections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT UNIQUE NOT NULL,
        number_label TEXT NOT NULL,
        title TEXT NOT NULL,
        subtitle TEXT DEFAULT '',
        accent_color TEXT DEFAULT 'amber',
        display_order INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS lifestyle_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        section_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        subtitle TEXT DEFAULT '',
        description TEXT DEFAULT '',
        extra_badge TEXT DEFAULT '',
        display_order INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (section_id) REFERENCES lifestyle_sections(id) ON DELETE CASCADE
    );
    """)

    # Seed inicial de publicaciones
    cursor.execute("SELECT COUNT(*) AS count FROM posts")
    if cursor.fetchone()["count"] == 0:
        seed_initial_posts(cursor)

    # Seed inicial de perfil
    cursor.execute("SELECT COUNT(*) AS count FROM site_profile")
    if cursor.fetchone()["count"] == 0:
        seed_initial_profile(cursor)

    # Seed inicial de proyectos
    cursor.execute("SELECT COUNT(*) AS count FROM projects")
    if cursor.fetchone()["count"] == 0:
        seed_initial_projects(cursor)

    # Seed inicial de hardware
    cursor.execute("SELECT COUNT(*) AS count FROM hardware_items")
    if cursor.fetchone()["count"] == 0:
        seed_initial_hardware(cursor)

    # Seed inicial de fragancias
    cursor.execute("SELECT COUNT(*) AS count FROM fragrances")
    if cursor.fetchone()["count"] == 0:
        seed_initial_fragrances(cursor)

    # Seed inicial de gaming
    cursor.execute("SELECT COUNT(*) AS count FROM gaming_media")
    if cursor.fetchone()["count"] == 0:
        seed_initial_gaming(cursor)

    # Seed y migración unificada para secciones de estilo de vida dinámicas
    seed_or_migrate_lifestyle(cursor)

    # Migración de campos multimedia y enlaces adaptables
    migrate_media_and_links(cursor)

    conn.commit()
    conn.close()

def seed_initial_profile(cursor):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
    INSERT INTO site_profile (id, headline, bio, status_text, updated_at)
    VALUES (
        1,
        'Eduardo — Ingeniero de Software construyendo arquitecturas backend, interfaces móviles y herramientas matemáticas.',
        'Escribiendo sobre sistemas distribuidos, composición precisa de software y herramientas pragmáticas. Enfocado en la simplicidad y el diseño profundo de sistemas sobre la escala prematura.',
        'Actualmente cursando Ingeniería en TI y desarrollando sistemas híbridos FastAPI/GraphQL en Chiapas, MX.',
        ?
    );
    """, (now,))

def seed_initial_projects(cursor):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    projects = [
        (
            "DevMatch",
            "devmatch",
            "Motor heurístico bidireccional de vinculación de talento que conecta estudiantes desarrolladores con iniciativas de investigación académica y patrocinadores corporativos. Construido con clasificación algorítmica determinista, sincronización de presencia en tiempo real y auditoría de portafolios basada en roles.",
            "TypeScript · Tailwind CSS · PostgreSQL · WebSocket",
            "#",
            "#",
            "https://lh3.googleusercontent.com/aida-public/AB6AXuDRaODbXGkrRjn-THFu2_acdzDI-E2_U-G1AmsnvFD8tcnFdGD4JslVgogrJte8aDWteJFOPRay1_-d7Sa-rluRi_OZqYK25GfI98ogzuekOx3uZkMN7ZCu7_l9Fzb_AUNjJt0OatGDgqsxiihB4C3dORTm3L-a2hiVNXn8xBgFt17HS-yTLjEQ6GynAorXJkJS-2tos8Nt3_2lw-Y2rRPTpYkKevDhSL5FcK2c",
            1,
            1,
            now,
            now
        ),
        (
            "Backend CMS con Doble API",
            "cms-dual",
            "Repositorio de contenidos de alto rendimiento con pipeline unificado que expone simultáneamente endpoints REST autodocumentados y esquemas tipados de Strawberry GraphQL sobre un pool asíncrono.",
            "Python 3.11 · FastAPI · Strawberry GraphQL · PostgreSQL",
            "#",
            "#",
            "",
            0,
            2,
            now,
            now
        ),
        (
            "Suite de Cálculo & Análisis Numérico",
            "calculo-suite",
            "Entorno computacional autónomo que ejecuta aproximaciones cuadráticas de Simpson 1/3 y resolución iterativa de raíces polinomiales con renderizado dinámico de fórmulas en LaTeX y generación automatizada de reportes.",
            "Python · SymPy · Tkinter · Matplotlib",
            "#",
            "#",
            "",
            0,
            3,
            now,
            now
        ),
        (
            "Analizador de Hipótesis Estadísticas",
            "estadistica-gemini",
            "Plataforma analítica interactiva que calcula pruebas paramétricas Z con curvas de distribución automatizadas, integrada con la API de Gemini para síntesis textual e interpretación pedagógica de valores p.",
            "Streamlit · SciPy · Gemini API · Pandas",
            "#",
            "#",
            "",
            0,
            4,
            now,
            now
        )
    ]

    cursor.executemany("""
    INSERT INTO projects (
        title, slug, description, tech_stack, case_study_url, code_url, image_url,
        is_flagship, display_order, created_at, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, projects)

def seed_initial_hardware(cursor):
    hardware = [
        (
            "PANTALLA",
            "Samsung Odyssey OLED G9 49″ Ultrawide",
            "Panel dual QHD (5120x1440) a 240Hz, curva 1800R, calibrado para programación en terminal panorámica y graduación sRGB.",
            1
        ),
        (
            "ESTACIÓN DE TRABAJO",
            "Torre Personalizada RTX 5070 & ASUS ROG Strix G16",
            "Chasis con flujo de aire optimizado y silencioso; laptop móvil secundaria con doble arranque (Linux Arch / Windows 11) para compilaciones portátiles.",
            2
        ),
        (
            "PERIFÉRICOS & AUDIO",
            "Logitech G502 X & Teclado Mecánico Custom",
            "Switches lineales lubricados a mano, peso de latón macizo, keycaps PBT doubleshot y auriculares AirPods Pro 2 / monitores IEM para aislamiento acústico.",
            3
        )
    ]
    cursor.executemany("""
    INSERT INTO hardware_items (category_label, name, description, display_order)
    VALUES (?, ?, ?, ?);
    """, hardware)

def seed_initial_fragrances(cursor):
    fragrances = [
        (
            "Azzaro Forever Wanted Elixir",
            "Azzaro • Eau de Parfum Elixir",
            "Cardamomo, Frambuesa, Cuero & Ámbar Cálido",
            "[Noche / Clima Frío]",
            1
        ),
        (
            "Jean Paul Gaultier Le Beau",
            "Jean Paul Gaultier • Eau de Toilette",
            "Madera de Coco, Bergamota Fresca, Haba Tonka",
            "[Uso Diario Versátil]",
            2
        ),
        (
            "Halloween Man X",
            "Jesús Del Pozo • Eau de Toilette",
            "Café Tostado, Whisky, Cardamomo & Ámbar",
            "[Estudio Nocturno]",
            3
        ),
        (
            "Armaf Hunter Intense & Kaiak Sonar",
            "Rotación de alta versatilidad",
            "Notas marinas metálicas, cítricos luminosos & cedro",
            "[Calor & Entorno Casual]",
            4
        )
    ]
    cursor.executemany("""
    INSERT INTO fragrances (name, brand, notes, occasion, display_order)
    VALUES (?, ?, ?, ?, ?);
    """, fragrances)

def seed_initial_gaming(cursor):
    gaming = [
        (
            "Cyberpunk 2077",
            "PC",
            "Ray Tracing Overdrive",
            "Revisitando Dogtown a altas horas de la noche; sigue siendo el referente definitivo en arquitectura espacial, iluminación volumétrica y dirección de arte distópica.",
            1
        ),
        (
            "Helldivers 2",
            "PC",
            "Operaciones Tácticas",
            "Coordinación estratégica de escuadrón bajo fuego intenso; diseño sonoro magistral y física de proyectiles emergente.",
            2
        ),
        (
            "Zelda: Echoes of Wisdom",
            "Switch",
            "Creatividad Espacial",
            "Mecánicas basadas en la invocación de réplicas que convierten cada puzzle en un pequeño problema de composición algorítmica.",
            3
        )
    ]
    cursor.executemany("""
    INSERT INTO gaming_media (title, platform, tag, notes, display_order)
    VALUES (?, ?, ?, ?, ?);
    """, gaming)

def seed_or_migrate_lifestyle(cursor):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Asegurar las secciones iniciales
    default_sections = [
        (1, "hardware", "01", "EL ESCRITORIO & HARDWARE (/uses)", "/uses", "cyan", 1, now, now),
        (2, "fragancias", "02", "ARCHIVO DE FRAGANCIAS", "rotación de temporada", "amber", 2, now, now),
        (3, "gaming", "03", "MEDIOS & JUEGOS ACTUALES", "sesión activa", "emerald", 3, now, now)
    ]
    cursor.executemany("""
    INSERT OR IGNORE INTO lifestyle_sections (id, slug, number_label, title, subtitle, accent_color, display_order, created_at, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, default_sections)

    # 2. Migrar hardware existente si no hay items para sección 1
    cursor.execute("SELECT COUNT(*) AS count FROM lifestyle_items WHERE section_id = 1")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("SELECT * FROM hardware_items ORDER BY display_order ASC, id ASC")
        for hw in cursor.fetchall():
            cursor.execute("""
            INSERT INTO lifestyle_items (section_id, title, subtitle, description, extra_badge, display_order, created_at, updated_at)
            VALUES (1, ?, ?, ?, '', ?, ?, ?)
            """, (hw["name"], hw["category_label"], hw["description"], hw["display_order"], now, now))

    # 3. Migrar fragancias si no hay items para sección 2
    cursor.execute("SELECT COUNT(*) AS count FROM lifestyle_items WHERE section_id = 2")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("SELECT * FROM fragrances ORDER BY display_order ASC, id ASC")
        for f in cursor.fetchall():
            cursor.execute("""
            INSERT INTO lifestyle_items (section_id, title, subtitle, description, extra_badge, display_order, created_at, updated_at)
            VALUES (2, ?, ?, ?, ?, ?, ?, ?)
            """, (f["name"], f["brand"], f["notes"], f["occasion"], f["display_order"], now, now))

    # 4. Migrar gaming si no hay items para sección 3
    cursor.execute("SELECT COUNT(*) AS count FROM lifestyle_items WHERE section_id = 3")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("SELECT * FROM gaming_media ORDER BY display_order ASC, id ASC")
        for g in cursor.fetchall():
            cursor.execute("""
            INSERT INTO lifestyle_items (section_id, title, subtitle, description, extra_badge, display_order, created_at, updated_at)
            VALUES (3, ?, ?, ?, ?, ?, ?, ?)
            """, (g["title"], g["platform"], g["notes"], g["tag"], g["display_order"], now, now))

def seed_initial_posts(cursor):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    posts = [
        (
            "REST vs. GraphQL: Construyendo Backends Híbridos con FastAPI & Strawberry",
            "fastapi-graphql-dual-api",
            "Explorando la síntesis entre endpoints orientados a recursos y esquemas de tipado estricto sobre el runtime asíncrono moderno de Python.",
            """Al diseñar capas de datos distribuidas, a menudo se asume que REST y GraphQL responden a dogmas incompatibles: uno prioriza recursos predecibles y cacheados mediante interfaces uniformes, mientras que el otro destaca por su capacidad de consulta granular y composición flexible impulsada por el cliente. En la práctica, las arquitecturas backend maduras raramente se benefician de tratar esta dicotomía como un compromiso excluyente.

FastAPI proporciona una base asíncrona de alto rendimiento con sobrecarga mínima para operaciones HTTP idiomáticas. Al integrarlo con Strawberry —una biblioteca moderna de GraphQL basada en dataclasses y las anotaciones nativas de tipos de Python—, es posible consolidar un modelo de dominio unificado donde la lógica interna permanece completamente desacoplada del protocolo de transporte.

## 01. Capa de Persistencia Compartida

La clave para sostener una pasarela dual radica en aislar la lógica de dominio tras límites de servicio claros. Ni tus controladores Pydantic en FastAPI ni tus resolvers en Strawberry deben consultar directamente los registros de la base de datos. Canalizar ambas vías a través de repositorios asíncronos idénticos con deduplicación por dataloaders neutraliza por completo los riesgos de consultas N+1 en relaciones complejas.""",
            "backend",
            "#backend",
            "6 min de lectura",
            "2026.11",
            "schema.py",
            "PYTHON 3.12",
            """import strawberry
from typing import List, Optional
from fastapi import Depends

@strawberry.type
class TelemetryNode:
    id: strawberry.ID
    cluster_ref: str
    latency_p99: float
    is_operational: bool

@strawberry.type
class Query:
    @strawberry.field
    async def telemetry(self, cluster_id: str) -> Optional[TelemetryNode]:
        # Ejecución desacoplada mediante capa de servicio compartida
        return await fetch_cluster_metrics(cluster_id)""",
            1,
            1,
            now,
            now
        ),
        (
            "Orquestación Confiable de Colas de Tareas con Celery y Redis Streams",
            "celery-redis-streams",
            "Patrones de consumo garantizado at-least-once, reintentos exponenciales con jitter y monitoreo de backpressure en workers distribuidos.",
            """En sistemas en producción donde la consistencia de eventos es crítica, las listas tradicionales de Redis (usando primitivas como LPUSH y BRPOP) sufren de una limitación intrínseca: si un worker sufre un kernel panic o un reinicio forzado tras extraer un mensaje pero antes de persistir su resultado, el evento se disuelve en el éter sin rastro auditable.

Redis Streams introduce una estructura append-only inmutable con grupos de consumidores, identificadores basados en marcas de tiempo con microsegundos y listas de mensajes pendientes (Pending Entries List o PEL). Al acoplar este paradigma con Celery y un modelo de acknowledge explícito diferido (acks_late = True), el sistema adquiere tolerancia a fallos de grado bancario.

## 01. La Tripleta de Confiabilidad: ACKs Late, Reintentos con Jitter y PEL

Habilitar acks_late = True por sí solo no basta; si un proceso falla repetidamente por un error de lógica interna (un mensaje "venenoso"), entrará en un ciclo infinito de caídas. La solución consiste en combinar backoff exponencial con jitter estocástico para descongestionar el clúster y enrutar las tareas fallidas a un stream de Dead Letter (DLQ) tras alcanzar el umbral de reintentos máximos.""",
            "backend",
            "#backend",
            "8 min de lectura",
            "2026.10",
            "tasks.py",
            "PYTHON 3.12 / CELERY 5.4",
            """from celery import shared_task
import structlog

logger = structlog.get_logger()

@shared_task(
    bind=True,
    acks_late=True,
    reject_on_worker_lost=True,
    autoretry_for=(TransientNetworkError,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5
)
def reconcile_transaction_stream(self, payload: dict):
    tx_id = payload.get("tx_id")
    logger.info("Procesando conciliación determinista", tx_id=tx_id)
    return execute_ledger_sync(payload)""",
            1,
            1,
            now,
            now
        ),
        (
            "Renderizado Determinista de Vistas en Frameworks Móviles Declarativos",
            "jetpack-compose-render",
            "Análisis del árbol de recomposición en Jetpack Compose, aislamiento de efectos secundarios y optimización de estados derivados.",
            """En el desarrollo móvil nativo moderno con Jetpack Compose, la promesa de una interfaz declarativa suele romperse cuando una lista compleja experimenta micro-tirones (jank) durante el scroll. La causa fundamental rara vez es la complejidad del diseño; es casi siempre la inestabilidad inadvertida de tipos que obliga al compilador de Compose a descartar el mecanismo de omisión (skipping).

## 01. Colecciones Mutables vs. kotlinx.collections.immutable

La biblioteca estándar de Kotlin define interfaces como List<T> que son de solo lectura pero no garantizan inmutabilidad en tiempo de ejecución. Por ello, el compilador de Compose trata cualquier List<T> como inestable por defecto. Reemplazar listas estándar con ImmutableList<T> o anotar modelos de datos con @Immutable transforma de inmediato recomposiciones obligatorias en saltos eficientes de cero milisegundos.""",
            "movil",
            "#móvil",
            "7 min de lectura",
            "2026.08",
            "TelemetryCard.kt",
            "KOTLIN 2.0 / COMPOSE",
            """@Immutable
data class NodeState(
    val id: String,
    val metrics: ImmutableList<Float>,
    val isHealthy: Boolean
)

@Composable
fun TelemetryCard(
    state: NodeState,
    onInspectNode: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    Column(modifier = modifier.fillMaxWidth()) {
        Text(text = state.id, style = MaterialTheme.typography.titleMedium)
        MetricSparkline(values = state.metrics)
    }
}""",
            1,
            1,
            now,
            now
        ),
        (
            "Reducciones de Grafos Aplicadas a la Resolución de Árboles de Dependencias",
            "reduccion-grafos-dependencias",
            "Modelado de grafos dirigidos acíclicos (DAG), ordenación topológica y detección de ciclos en sistemas de resolución de paquetes a gran escala.",
            """Resolver un árbol de dependencias con restricciones semánticas de versiones (SemVer) es formalmente un problema NP-completo reducible a SAT. Sin embargo, en la práctica de ingeniería de software, la gran mayoría de grafos de compilación presentan una topología con modularidad estructural explotable que permite reducir drásticamente el espacio de búsqueda.

## 01. Detección Temprana de Ciclos y Poda de Kahn

El algoritmo de Kahn, combinado con una estructura de grados de entrada (in-degree), permite paralelizar compilaciones desacopladas identificando las capas de frontera que pueden ejecutarse concurrentemente sin colisión de estado.""",
            "matematicas",
            "#matemáticas",
            "9 min de lectura",
            "2026.05",
            "dag_solver.py",
            "PYTHON 3.12 / GRAPH THEORY",
            """from collections import defaultdict, deque

def topological_reduction(adj_matrix: dict[str, set[str]]) -> list[str]:
    in_degree = {u: 0 for u in adj_matrix}
    for u in adj_matrix:
        for v in adj_matrix[u]:
            in_degree[v] += 1
            
    queue = deque([u for u, deg in in_degree.items() if deg == 0])
    linear_order = []
    
    while queue:
        node = queue.popleft()
        linear_order.append(node)
        for neighbor in adj_matrix[node]:
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)
                
    if len(linear_order) != len(adj_matrix):
        raise CyclicDependencyError("Ciclo detectado en el grafo")
    return linear_order""",
            1,
            1,
            now,
            now
        ),
        (
            "Transformaciones de Cargas Útiles Zero-Copy en Python Asíncrono",
            "zero-copy-python-asincrono",
            "Uso de memoryview, buffer protocol y os.sendfile en sockets asíncronos para minimizar asignaciones en el recolector de basura de CPython.",
            """Cada vez que un servidor HTTP o WebSocket en Python concatena objetos bytes (por ejemplo con chunk_a + chunk_b), el intérprete solicita al sistema operativo un nuevo bloque contiguo de memoria heap, copia los bytes de ambos orígenes y deja el objeto antiguo en manos del recolector de basura. A 50,000 solicitudes por segundo, la presión sobre el GC genera latencias de cola (p99) catastróficas.

## 01. El Protocolo de Búfer (PEP 3118)

El tipo nativo memoryview permite manipular rebanadas (slices) de secuencias binarias compartiendo el mismo puntero en memoria de bajo nivel (puntero C subyacente). Combinado con loop.sendfile() en Linux para transferir descriptores de archivo directo al socket mediante la llamada al sistema splice, la CPU queda liberada de mover bytes entre el espacio de kernel y el espacio de usuario.""",
            "backend",
            "#backend",
            "5 min de lectura",
            "2026.02",
            "zero_copy.py",
            "PYTHON 3.12 / LOW-LEVEL ASYNC",
            """import asyncio

async def zero_copy_dispatch(writer: asyncio.StreamWriter, raw_data: bytearray):
    view = memoryview(raw_data)
    header_view = view[:32]
    payload_view = view[32:]
    
    writer.write(header_view)
    writer.write(payload_view)
    await writer.drain()""",
            1,
            1,
            now,
            now
        )
    ]

    cursor.executemany("""
    INSERT INTO posts (
        title, slug, excerpt, content, category, category_label, 
        read_time, date_display, code_file, code_lang, code_snippet, 
        is_published, is_featured_home, created_at, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, posts)


def migrate_media_and_links(cursor):
    """Garantiza columnas de fotos, videos y enlaces en todas las tablas del sistema."""
    # 1. Tabla posts
    cursor.execute("PRAGMA table_info(posts)")
    cols = [col["name"] for col in cursor.fetchall()]
    for col_name in ["image_url", "video_url", "link_url", "link_label"]:
        if col_name not in cols:
            cursor.execute(f"ALTER TABLE posts ADD COLUMN {col_name} TEXT DEFAULT ''")

    # 2. Tabla site_profile
    cursor.execute("PRAGMA table_info(site_profile)")
    cols = [col["name"] for col in cursor.fetchall()]
    profile_cols = [
        ("avatar_url", "TEXT DEFAULT ''"),
        ("banner_url", "TEXT DEFAULT ''"),
        ("banner_video_url", "TEXT DEFAULT ''"),
        ("github_url", "TEXT DEFAULT 'https://github.com'"),
        ("linkedin_url", "TEXT DEFAULT 'https://linkedin.com'"),
        ("twitter_url", "TEXT DEFAULT ''"),
        ("email_url", "TEXT DEFAULT 'contacto@example.com'"),
        ("custom_link_url", "TEXT DEFAULT ''"),
        ("custom_link_label", "TEXT DEFAULT ''")
    ]
    for col_name, col_def in profile_cols:
        if col_name not in cols:
            cursor.execute(f"ALTER TABLE site_profile ADD COLUMN {col_name} {col_def}")

    # 3. Tabla projects
    cursor.execute("PRAGMA table_info(projects)")
    cols = [col["name"] for col in cursor.fetchall()]
    for col_name in ["video_url", "demo_url", "extra_link_url", "extra_link_label"]:
        if col_name not in cols:
            cursor.execute(f"ALTER TABLE projects ADD COLUMN {col_name} TEXT DEFAULT ''")

    # 4. Tabla lifestyle_sections
    cursor.execute("PRAGMA table_info(lifestyle_sections)")
    cols = [col["name"] for col in cursor.fetchall()]
    for col_name in ["image_url", "video_url", "link_url", "link_label"]:
        if col_name not in cols:
            cursor.execute(f"ALTER TABLE lifestyle_sections ADD COLUMN {col_name} TEXT DEFAULT ''")

    cursor.execute("""
    UPDATE lifestyle_sections
    SET image_url = 'https://lh3.googleusercontent.com/aida-public/AB6AXuDczySK9hFfPK1qaEKbxEaQawean57NNGPL__z0KDNzOrV2YF29NN6GPgxKXgtmQIbeoyG4YzOs1jGIxkge7JsqNtE-nyg24rG0xuc_nBkmcY8dokgJlyCHaEk24jEUo6FqgddD-pfrJ9RVXMOGw0UxcOEa40MYxZbiB23nnZu1Ntx-wJ0Z7cNu2n3za-QpsejDVIWIBSoBpFnoBQswq0KHXwCqFXcWC-F3DOYf'
    WHERE slug = 'hardware' AND (image_url IS NULL OR image_url = '')
    """)

    # 5. Tabla lifestyle_items
    cursor.execute("PRAGMA table_info(lifestyle_items)")
    cols = [col["name"] for col in cursor.fetchall()]
    for col_name in ["image_url", "video_url", "link_url", "link_label"]:
        if col_name not in cols:
            cursor.execute(f"ALTER TABLE lifestyle_items ADD COLUMN {col_name} TEXT DEFAULT ''")
