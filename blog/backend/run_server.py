"""
Launcher for Eduardo's Blog CMS REST API
Runs Uvicorn on 127.0.0.1:8002 with reload.
"""

import sys
import os

# Asegurar que el directorio raíz de BLOG esté en sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import uvicorn

if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8002"))
    reload_enabled = os.getenv("UVICORN_RELOAD", "true").lower() == "true"
    print("=" * 60)
    print("🚀 Iniciando CMS REST API para eduardo.dev")
    print(f"📡 Servidor:   http://{host}:{port}")
    print(f"📖 Docs REST:  http://{host}:{port}/docs")
    print("🔑 Clave de administrador configurada mediante CMS_ADMIN_KEY")
    print("=" * 60)
    uvicorn.run("backend.main:app", host=host, port=port, reload=reload_enabled)

