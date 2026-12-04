"""Inicialização e tradução de erros HTTP da API."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.api.routers import atividades, aulas, usuarios
from app.core.config import obter_configuracao
from app.core.exceptions import (
    EmailJaCadastrado,
    ErroDeDominio,
    LinkDeRedefinicaoInvalido,
    NaoAutenticado,
    RegraDeNegocioViolada,
    ValorInvalido,
)
from app.db.database import criar_tabelas

STATUS_POR_ERRO = (
    (NaoAutenticado, 401),
    (EmailJaCadastrado, 409),
    (ValorInvalido, 422),
    (RegraDeNegocioViolada, 422),
    (ErroDeDominio, 400),
)


@asynccontextmanager
async def ciclo_de_vida(_app: FastAPI):
    obter_configuracao().segredo_jwt()
    criar_tabelas()
    yield


app = FastAPI(title="AprendaSinais API", version="0.1.0", lifespan=ciclo_de_vida)
app.add_middleware(
    CORSMiddleware,
    allow_origins=obter_configuracao().origens_frontend,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ErroDeDominio)
async def tratar_erro_de_dominio(_request: Request, erro: ErroDeDominio) -> JSONResponse:
    codigo = next(status for tipo, status in STATUS_POR_ERRO if isinstance(erro, tipo))
    cabecalhos = {"WWW-Authenticate": "Bearer"} if codigo == 401 else None
    nome = type(erro).__name__
    codigos = {
        "EmailJaCadastrado": "EMAIL_JA_CADASTRADO",
        "CredenciaisInvalidas": "CREDENCIAIS_INVALIDAS",
        "TokenInvalido": "TOKEN_INVALIDO",
        "NaoAutenticado": "NAO_AUTENTICADO",
        "LinkDeRedefinicaoInvalido": "LINK_REDEFINICAO_INVALIDO",
    }
    return JSONResponse(
        status_code=codigo,
        content={"error": {"code": codigos.get(nome, "ERRO_DE_DOMINIO"), "message": erro.mensagem, "details": None}},
        headers=cabecalhos,
    )


@app.exception_handler(RequestValidationError)
async def tratar_validacao(_request: Request, erro: RequestValidationError) -> JSONResponse:
    mensagens = []
    for item in erro.errors():
        tipo = item.get("type", "")
        campo = ".".join(str(parte) for parte in item.get("loc", []) if parte != "body")
        rotulo = {"nome": "nome", "email": "e-mail", "senha": "senha"}.get(campo, campo or "dados")
        if tipo == "missing":
            mensagem = f"Informe {rotulo}."
        elif campo == "email":
            mensagem = "Digite um endereço de e-mail válido."
        elif tipo == "value_error":
            mensagem = str(item.get("ctx", {}).get("error", "Valor inválido."))
        elif "string_too_short" in tipo:
            mensagem = f"{rotulo.capitalize()} abaixo do tamanho mínimo permitido."
        elif "string_too_long" in tipo:
            mensagem = f"{rotulo.capitalize()} acima do tamanho máximo permitido."
        else:
            mensagem = f"Verifique o campo {rotulo}."
        mensagens.append({"field": campo, "message": mensagem})
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "DADOS_INVALIDOS", "message": "Confira os dados informados.", "details": mensagens}},
    )


@app.exception_handler(IntegrityError)
async def tratar_integridade(_request: Request, _erro: IntegrityError) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={"error": {"code": "EMAIL_JA_CADASTRADO", "message": "Este e-mail já possui uma conta.", "details": None}},
    )


@app.get("/", tags=["Saúde"])
def inicio() -> dict[str, str]:
    return {"mensagem": "API AprendaSinais no ar."}


app.include_router(usuarios.router)
app.include_router(atividades.router)
app.include_router(aulas.router)
