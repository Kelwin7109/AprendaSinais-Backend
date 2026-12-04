import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-jwt"
os.environ["JWT_EXPIRA_MINUTOS"] = "30"

from fastapi.testclient import TestClient

from app.main import app


def test_permite_cors_do_dominio_principal_vercel():
    origem = "https://aprenda-sinais.vercel.app"
    with TestClient(app) as client:
        resposta = client.options(
            "/usuarios/login",
            headers={
                "Origin": origem,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

    assert resposta.status_code == 200
    assert resposta.headers["access-control-allow-origin"] == origem
