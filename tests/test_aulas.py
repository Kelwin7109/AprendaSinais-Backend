import os
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-jwt"
os.environ["JWT_EXPIRA_MINUTOS"] = "30"

from fastapi.testclient import TestClient

from app.db.database import SessionLocal
from app.main import app
from app.models import Usuario


def _criar_conta(client: TestClient, papel: str) -> tuple[dict, dict[str, str]]:
    email = f"aula-{uuid.uuid4().hex}@example.com"
    cadastro = client.post(
        "/usuarios",
        json={"nome": "Conta de Teste", "email": email, "senha": "SenhaForte123"},
    )
    assert cadastro.status_code == 201

    with SessionLocal() as db:
        usuario = db.scalar(select(Usuario).where(Usuario.email == email))
        assert usuario is not None
        usuario.papel = papel
        db.commit()
        usuario_id = usuario.id

    login = client.post(
        "/usuarios/login",
        json={"email": email, "senha": "SenhaForte123"},
    )
    assert login.status_code == 200
    return {"id": usuario_id, "email": email}, {
        "Authorization": f"Bearer {login.json()['accessToken']}"
    }


def _dados_aula(**sobreposicoes) -> dict:
    dados = {
        "titulo": "Prática de conversação",
        "descricao": "Encontro de prática em Libras.",
        "inicioEm": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        "duracaoMinutos": 60,
        "capacidade": 1,
        "meetUrl": "https://meet.google.com/abc-defg-hij",
    }
    return {**dados, **sobreposicoes}


def test_professor_agenda_e_controla_presenca_e_aluno_se_inscreve():
    with TestClient(app) as client:
        _, professor_headers = _criar_conta(client, "professor")
        aluno, aluno_headers = _criar_conta(client, "aluno")

        criada = client.post("/aulas", headers=professor_headers, json=_dados_aula())
        assert criada.status_code == 201
        aula = criada.json()
        assert aula["professor"] == "Conta de Teste"
        assert aula["inscritosCount"] == 0

        agenda_professor = client.get(
            "/aulas?incluirInativas=true", headers=professor_headers
        )
        assert agenda_professor.status_code == 200
        assert agenda_professor.json()[0]["meetUrl"] == "https://meet.google.com/abc-defg-hij"

        aulas_aluno = client.get("/aulas", headers=aluno_headers)
        assert aulas_aluno.status_code == 200
        assert aulas_aluno.json()[0]["meetUrl"] is None
        assert aulas_aluno.json()[0]["vagasDisponiveis"] == 1

        inscricao = client.post(
            f"/aulas/{aula['id']}/inscricoes", headers=aluno_headers
        )
        assert inscricao.status_code == 201
        repetida = client.post(
            f"/aulas/{aula['id']}/inscricoes", headers=aluno_headers
        )
        assert repetida.status_code == 409

        aula_inscrita = client.get("/aulas", headers=aluno_headers).json()[0]
        assert aula_inscrita["inscrito"] is True
        assert aula_inscrita["meetUrl"] == "https://meet.google.com/abc-defg-hij"
        assert aula_inscrita["vagasDisponiveis"] == 0

        inscritos = client.get(
            f"/aulas/{aula['id']}/inscricoes", headers=professor_headers
        )
        assert inscritos.status_code == 200
        assert inscritos.json() == [
            {
                "alunoId": aluno["id"],
                "nome": "Conta de Teste",
                "email": aluno["email"],
                "presente": False,
            }
        ]

        chamada = client.patch(
            f"/aulas/{aula['id']}/inscricoes/{aluno['id']}",
            headers=professor_headers,
            json={"presente": True},
        )
        assert chamada.status_code == 200
        assert chamada.json()["presente"] is True

        desmarcada = client.patch(
            f"/aulas/{aula['id']}/inscricoes/{aluno['id']}",
            headers=professor_headers,
            json={"presente": False},
        )
        assert desmarcada.status_code == 200

        cancelada = client.delete(
            f"/aulas/{aula['id']}/inscricoes", headers=aluno_headers
        )
        assert cancelada.status_code == 200
        assert client.get("/aulas", headers=aluno_headers).json()[0]["inscrito"] is False

        aula_cancelada = client.patch(
            f"/aulas/{aula['id']}",
            headers=professor_headers,
            json={"ativa": False},
        )
        assert aula_cancelada.status_code == 200
        assert aula_cancelada.json()["ativa"] is False
        assert client.get("/aulas", headers=aluno_headers).json() == []


def test_aulas_protegem_acoes_de_professor_e_limitam_vagas():
    with TestClient(app) as client:
        _, aluno_headers = _criar_conta(client, "aluno")
        _, outro_aluno_headers = _criar_conta(client, "aluno")

        proibida = client.post("/aulas", headers=aluno_headers, json=_dados_aula())
        assert proibida.status_code == 403

        _, professor_headers = _criar_conta(client, "professor")
        link_invalido = client.post(
            "/aulas",
            headers=professor_headers,
            json=_dados_aula(meetUrl="https://example.com/meet"),
        )
        assert link_invalido.status_code == 422

        criada = client.post("/aulas", headers=professor_headers, json=_dados_aula())
        assert criada.status_code == 201
        aula_id = criada.json()["id"]

        assert client.post(
            f"/aulas/{aula_id}/inscricoes", headers=aluno_headers
        ).status_code == 201
        lotada = client.post(
            f"/aulas/{aula_id}/inscricoes", headers=outro_aluno_headers
        )
        assert lotada.status_code == 409

        outra_aula = client.patch(
            f"/aulas/{aula_id}",
            headers=aluno_headers,
            json={"ativa": False},
        )
        assert outra_aula.status_code == 403

        _, outro_professor_headers = _criar_conta(client, "professor")
        aula_alheia = client.patch(
            f"/aulas/{aula_id}",
            headers=outro_professor_headers,
            json={"ativa": False},
        )
        assert aula_alheia.status_code == 403

        sem_permissao = client.get(
            "/aulas?incluirInativas=true", headers=aluno_headers
        )
        assert sem_permissao.status_code == 403
