"""Endpoints de cadastro, login, perfil e recuperação de senha."""

import hashlib
import secrets
from datetime import timedelta
from urllib.parse import urlencode
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.dependencies import UsuarioAtual, obter_usuario_servico
from app.core.config import obter_configuracao
from app.core.datas import agora_utc
from app.core.exceptions import LinkDeRedefinicaoInvalido
from app.db.database import obter_sessao
from app.models import Usuario
from app.models.redefinicao_senha import RedefinicaoSenha
from app.schemas.usuario import (
    RecuperarSenhaIn,
    RedefinirSenhaIn,
    SessaoOut,
    UsuarioAtualizacao,
    UsuarioCreate,
    UsuarioLogin,
    UsuarioOut,
)
from app.services.usuario import UsuarioServico

router = APIRouter(prefix="/usuarios", tags=["Usuários"])
SessaoDB = Annotated[Session, Depends(obter_sessao)]


@router.post("", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED, summary="Cadastrar usuário")
def cadastrar_usuario(
    dados: UsuarioCreate,
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> UsuarioOut:
    if dados.papel == "professor":
        codigo_configurado = obter_configuracao().teacher_signup_code
        codigo_informado = dados.codigo_convite or ""
        if not codigo_configurado or not secrets.compare_digest(
            codigo_informado.encode("utf-8"), codigo_configurado.encode("utf-8")
        ):
            raise HTTPException(status_code=403, detail="Código de convite inválido ou não configurado.")
    return servico.cadastrar(dados.nome, dados.email, dados.senha, papel=dados.papel)


@router.post("/login", response_model=SessaoOut, summary="Entrar na conta")
def entrar(
    dados: UsuarioLogin,
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> SessaoOut:
    sessao = servico.entrar(dados.email, dados.senha)
    return SessaoOut(
        access_token=sessao.token.valor,
        expira_em=sessao.token.expira_em,
        usuario=UsuarioOut.model_validate(sessao.usuario),
    )


@router.get("/me", response_model=UsuarioOut, summary="Consultar o usuário logado")
def quem_sou_eu(usuario: UsuarioAtual) -> Usuario:
    return usuario


@router.patch("/me", response_model=UsuarioOut, summary="Atualizar perfil do usuario logado")
def atualizar_perfil(
    dados: UsuarioAtualizacao,
    usuario: UsuarioAtual,
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> Usuario:
    return servico.atualizar(
        usuario,
        nome=dados.nome,
        email=dados.email,
        bio=dados.bio,
        senha_atual=dados.senha_atual,
        nova_senha=dados.nova_senha,
    )


@router.post("/recuperar-senha")
def recuperar_senha(
    dados: RecuperarSenhaIn,
    db: SessaoDB,
) -> dict[str, str]:
    usuario = db.scalar(
        select(Usuario).where(Usuario.email == Usuario.normalizar_email(str(dados.email)))
    )
    if usuario is not None:
        db.execute(
            update(RedefinicaoSenha)
            .where(
                RedefinicaoSenha.usuario_id == usuario.id,
                RedefinicaoSenha.usado_em.is_(None),
            )
            .values(usado_em=agora_utc())
        )
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        db.add(RedefinicaoSenha(
            usuario_id=usuario.id,
            token_hash=token_hash,
            expira_em=agora_utc() + timedelta(minutes=30),
        ))
        db.commit()

        config = obter_configuracao()
        if config.resend_api_key and config.email_from:
            parametros = urlencode({"token": token})
            separador = "&" if "?" in config.password_reset_url else "?"
            link = f"{config.password_reset_url.rstrip('/')}{separador}{parametros}"
            try:
                resposta = httpx.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {config.resend_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "from": config.email_from,
                        "to": [usuario.email],
                        "subject": "Redefinição de senha - Aprenda Sinais",
                        "html": (
                            "<p>Você solicitou a redefinição da sua senha.</p>"
                            f'<p><a href="{link}">Criar nova senha</a></p>'
                            "<p>Este link expira em 30 minutos.</p>"
                        ),
                    },
                    timeout=10,
                )
                resposta.raise_for_status()
            except httpx.HTTPError:
                pass

    return {"mensagem": "Se houver uma conta com este e-mail, enviaremos um link de redefinição."}


@router.post("/redefinir-senha")
def redefinir_senha(
    dados: RedefinirSenhaIn,
    db: SessaoDB,
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> dict[str, str]:
    token_hash = hashlib.sha256(dados.token.encode("utf-8")).hexdigest()
    agora = agora_utc()
    redefinicao = db.scalar(
        select(RedefinicaoSenha).where(
            RedefinicaoSenha.token_hash == token_hash,
            RedefinicaoSenha.usado_em.is_(None),
            RedefinicaoSenha.expira_em > agora,
        )
    )
    if redefinicao is None:
        raise LinkDeRedefinicaoInvalido()

    usuario = db.get(Usuario, redefinicao.usuario_id)
    if usuario is None:
        raise LinkDeRedefinicaoInvalido()

    servico.redefinir_senha(usuario, dados.nova_senha)
    redefinicao.usado_em = agora
    db.add(usuario)
    db.add(redefinicao)
    db.commit()
    return {"mensagem": "Senha redefinida com sucesso. Você já pode entrar."}
