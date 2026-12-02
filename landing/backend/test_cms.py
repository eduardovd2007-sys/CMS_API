from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from fastapi.testclient import TestClient
from api_rest import app as rest_app
import database as db

rest_client = TestClient(rest_app)

TOKEN_CORRECTO = db.ADMIN_TOKEN
TOKEN_INVALIDO = "token-falso-xyz"


def probar_api_rest():
    print("==================================================")
    print("  [TESTS REST] PRUEBAS DE LA API REST (api_rest.py) ")
    print("==================================================")

    res = rest_client.get("/api/public/contenido")
    assert res.status_code == 200
    data = res.json()
    assert "secciones" in data
    assert "posts" in data
    print(f"[OK] GET /api/public/contenido -> Secciones: {len(data['secciones'])}, Posts publicados: {len(data['posts'])}")

    res = rest_client.post("/api/cms/posts", json={"titulo": "Test", "contenido": "Contenido"})
    assert res.status_code == 401
    print("[OK] POST /api/cms/posts sin token -> 401 Unauthorized verificado.")

    res = rest_client.post(
        "/api/cms/posts",
        json={"titulo": "Test", "contenido": "Contenido"},
        headers={"x-admin-token": TOKEN_INVALIDO},
    )
    assert res.status_code == 401
    print("[OK] POST /api/cms/posts con token inválido -> 401 Unauthorized.")

    res = rest_client.post(
        "/api/cms/posts",
        json={"titulo": "   ", "contenido": "Contenido"},
        headers={"x-admin-token": TOKEN_CORRECTO},
    )
    assert res.status_code == 400
    print("[OK] POST /api/cms/posts sin título -> 400 Bad Request.")

    titulo_test = "Nuevo Post de Prueba REST"
    res = rest_client.post(
        "/api/cms/posts",
        json={
            "titulo": titulo_test,
            "contenido": "Cuerpo del post en texto plano.",
            "img_portada": "https://ejemplo.com/portada.jpg",
        },
        headers={"Authorization": f"Bearer {TOKEN_CORRECTO}"},
    )
    assert res.status_code == 201
    post_creado = res.json()["post"]
    assert post_creado["estado"] == "BORRADOR"
    assert "nuevo-post-de-prueba-rest" in post_creado["slug"]
    post_id = post_creado["id"]
    print(f"[OK] POST /api/cms/posts -> 201 Created. Post ID: {post_id}, Slug: {post_creado['slug']}, Estado: {post_creado['estado']}")

    res_pub = rest_client.get("/api/public/contenido").json()
    ids_publicos = [p["id"] for p in res_pub["posts"]]
    assert post_id not in ids_publicos
    print(f"[OK] Regla 2.3 verificada: Post {post_id} en BORRADOR no aparece en contenido público.")

    res_act = rest_client.put(
        f"/api/cms/posts/{post_id}",
        json={"estado": "PUBLICADO"},
        headers={"x-admin-token": TOKEN_CORRECTO},
    )
    assert res_act.status_code == 200
    assert res_act.json()["post"]["estado"] == "PUBLICADO"
    print(f"[OK] PUT /api/cms/posts/{post_id} -> Estado actualizado a PUBLICADO.")

    res_pub2 = rest_client.get("/api/public/contenido").json()
    ids_publicos2 = [p["id"] for p in res_pub2["posts"]]
    assert post_id in ids_publicos2
    print(f"[OK] Post {post_id} ahora es visible públicamente.")

    res_sec = rest_client.put(
        "/api/cms/landing/seccion/hero",
        json={"cta_texto": "INICIAR PROYECTO 2026"},
        headers={"x-admin-token": TOKEN_CORRECTO},
    )
    assert res_sec.status_code == 200
    assert res_sec.json()["seccion"]["cta_texto"] == "INICIAR PROYECTO 2026"
    print("[OK] PUT /api/cms/landing/seccion/hero -> Sección actualizada.")

    res_del = rest_client.delete(f"/api/cms/posts/{post_id}", headers={"x-admin-token": TOKEN_CORRECTO})
    assert res_del.status_code == 200
    print(f"[OK] DELETE /api/cms/posts/{post_id} -> Borrado lógico completado.")


if __name__ == "__main__":
    db.init_db()
    probar_api_rest()
    print("\n========================================================")
    print("  ¡TODAS LAS PRUEBAS REST PASARON CON ÉXITO!             ")
    print("========================================================")
