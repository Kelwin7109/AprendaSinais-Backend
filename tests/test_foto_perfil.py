import base64
import os
import uuid

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-jwt"
os.environ["JWT_EXPIRA_MINUTOS"] = "30"

from fastapi.testclient import TestClient

from app.main import app


def _sessao_autenticada(client: TestClient) -> tuple[dict, dict[str, str]]:
    email = f"foto-{uuid.uuid4().hex}@example.com"
    cadastro = client.post(
        "/usuarios",
        json={"nome": "Conta de Teste", "email": email, "senha": "SenhaForte123"},
    )
    assert cadastro.status_code == 201

    login = client.post(
        "/usuarios/login",
        json={"email": email, "senha": "SenhaForte123"},
    )
    assert login.status_code == 200
    sessao = login.json()
    return sessao["usuario"], {"Authorization": f"Bearer {sessao['accessToken']}"}


def test_uploada_e_substitui_foto_de_perfil():
    with TestClient(app) as client:
        usuario, headers = _sessao_autenticada(client)
        png = b"\x89PNG\r\n\x1a\n" + b"imagem-de-teste"
        resposta = client.post(
            "/usuarios/me/foto",
            headers=headers,
            json={"imagemBase64": f"data:image/png;base64,{base64.b64encode(png).decode()}"},
        )

        assert resposta.status_code == 200
        perfil = resposta.json()
        assert perfil["fotoUrl"].startswith(f"/usuarios/{usuario['id']}/foto?")

        imagem = client.get(f"/usuarios/{usuario['id']}/foto")
        assert imagem.status_code == 200
        assert imagem.headers["content-type"] == "image/png"
        assert imagem.content == png

        nova_png = b"\x89PNG\r\n\x1a\n" + b"outra-imagem"
        atualizacao = client.post(
            "/usuarios/me/foto",
            headers=headers,
            json={"imagemBase64": f"data:image/png;base64,{base64.b64encode(nova_png).decode()}"},
        )
        assert atualizacao.status_code == 200
        assert client.get(f"/usuarios/{usuario['id']}/foto").content == nova_png


def test_rejeita_imagem_que_nao_corresponde_ao_mime():
    with TestClient(app) as client:
        _, headers = _sessao_autenticada(client)
        resposta = client.post(
            "/usuarios/me/foto",
            headers=headers,
            json={"imagemBase64": f"data:image/png;base64,{base64.b64encode(b'nao-e-png').decode()}"},
        )

        assert resposta.status_code == 422


def test_exige_autenticacao_para_atualizar_foto():
    with TestClient(app) as client:
        png = b"\x89PNG\r\n\x1a\n" + b"imagem-de-teste"
        resposta = client.post(
            "/usuarios/me/foto",
            json={"imagemBase64": f"data:image/png;base64,{base64.b64encode(png).decode()}"},
        )

        assert resposta.status_code == 401
