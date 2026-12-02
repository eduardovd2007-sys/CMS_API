# CMS API

Backend del CMS que administra la página principal, el blog y la página promocional. El panel de administración usa estas APIs para editar contenido. Cada sitio consulta su servicio para mostrar el contenido publicado. Los tres servicios están escritos en Python con FastAPI y cada uno guarda sus datos en una base SQLite independiente.

| Servicio | Contenido que administra | Documentación local |
| --- | --- | --- |
| Landing | Secciones de la página principal, artículos, proyectos, archivo y enlaces de contacto | [Swagger UI · puerto 8000](http://127.0.0.1:8000/docs) |
| Blog | Publicaciones, perfil, proyectos y secciones de lifestyle. También ofrece consultas GraphQL en `/graphql` | [Swagger UI · puerto 8002](http://127.0.0.1:8002/docs) |
| CMS Promo | Contenido de la página promocional, proyectos destacados, artículos y secciones personalizadas | [Swagger UI · puerto 8004](http://127.0.0.1:8004/docs) |

## Ejecutar en Windows

Con Git y Python 3.11 instalados, abre PowerShell y prepara el entorno una vez.

```powershell
git clone https://github.com/eduardovd2007-sys/CMS_API.git
cd CMS_API
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r landing/backend/requirements.txt -r blog/backend/requirements.txt -r cms-promo/backend/requirements.txt
```

Abre una terminal en la raíz de `CMS_API` por cada servicio que quieras ejecutar. Cada bloque pide la clave que usarás para administrar ese servicio y la guarda en una variable de entorno de esa terminal.

**Landing**

```powershell
$env:LANDING_ADMIN_TOKEN = Read-Host "Clave de la landing"
.\.venv\Scripts\python.exe -m uvicorn api_rest:app --app-dir landing/backend --port 8000
```

**Blog**

```powershell
$env:CMS_ADMIN_KEY = Read-Host "Clave del blog"
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --app-dir blog --port 8002
```

**CMS Promo**

```powershell
$env:PROMO_ADMIN_TOKEN = Read-Host "Clave de la pagina promocional"
.\.venv\Scripts\python.exe -m uvicorn api_rest:app --app-dir cms-promo/backend --port 8004
```

Al arrancar, cada servicio inicializa su propia base de datos. Los cambios se conservan entre reinicios en `landing/backend/cms.db`, `blog/backend/blog.db` y `cms-promo/backend/promo.db`, respectivamente. Los archivos multimedia se sirven desde `/uploads` en el puerto del servicio que los recibió.

## Consultar y administrar contenido

Con la landing en ejecución, abre otra terminal. Esta petición pública devuelve el contenido en JSON.

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/public/contenido" | ConvertTo-Json -Depth 6
```

Para consultar los artículos desde el panel administrativo, introduce la misma clave con la que arrancaste la landing. La primera petición valida la credencial y la segunda la usa para consultar los artículos.

```powershell
$clave = Read-Host "Clave de la landing"
$cabeceras = @{ "X-Admin-Token" = $clave }
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/auth/validar" -Headers $cabeceras
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/cms/posts" -Headers $cabeceras
```

CMS Promo usa el mismo flujo en el puerto `8004`, con su propia clave. En el blog, el panel envía la clave en el campo JSON `key` a `POST /api/auth/login`. La respuesta contiene un `token` que se envía como `Authorization: Bearer <token>` en las peticiones administrativas. Los tokens de sesión del blog caducan al reiniciar el proceso.

## Rutas frecuentes

Todas las rutas son relativas al servicio indicado. En `/docs` puedes consultar los campos obligatorios de cada petición y los modelos de respuesta.

| Servicio | Método y ruta | Uso |
| --- | --- | --- |
| Landing y CMS Promo | `GET /api/public/contenido` | Obtener el contenido público del sitio correspondiente |
| Landing y CMS Promo | `POST /api/cms/proyectos` | Crear un proyecto desde el panel |
| Landing y CMS Promo | `PUT /api/cms/landing/seccion/{clave}` | Editar una sección por su clave, por ejemplo `hero` en la landing |
| Blog | `GET /api/posts` | Consultar las publicaciones |
| Blog | `GET /api/posts/{slug_or_id}` | Leer una publicación por su slug o identificador |
| Blog | `PUT /api/profile` | Actualizar el perfil del blog |
| Los tres servicios | `POST /api/upload` | Subir un archivo con credenciales administrativas |
