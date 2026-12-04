"""Contratos JSON de usuário e sessão."""

from pydantic import EmailStr, Field, field_validator, model_validator
from typing import Literal

from app.core.security import LIMITE_BYTES_SENHA
from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida


class UsuarioCreate(EsquemaDeEntrada):
    nome: str = Field(min_length=1, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=8)
    papel: Literal["aluno", "professor"] = "aluno"
    codigo_convite: str | None = Field(default=None, max_length=128)

    @field_validator("nome")
    @classmethod
    def normalizar_nome(cls, nome: str) -> str:
        nome = " ".join(nome.split())
        if not nome:
            raise ValueError("Informe seu nome.")
        if len(nome.split()) < 2 or any(len(parte) < 2 for parte in nome.split()):
            raise ValueError("Informe nome e sobrenome.")
        return nome

    @field_validator("senha")
    @classmethod
    def limitar_senha(cls, senha: str) -> str:
        if len(senha.encode("utf-8")) > LIMITE_BYTES_SENHA:
            raise ValueError("A senha não pode exceder 72 bytes.")
        return senha


class UsuarioLogin(EsquemaDeEntrada):
    email: EmailStr
    senha: str


class FotoPerfilIn(EsquemaDeEntrada):
    imagem_base64: str = Field(min_length=30, max_length=7_000_000)


class RecuperarSenhaIn(EsquemaDeEntrada):
    email: EmailStr


class RedefinirSenhaIn(EsquemaDeEntrada):
    token: str = Field(min_length=20)
    nova_senha: str = Field(min_length=8)

    @field_validator("nova_senha")
    @classmethod
    def limitar_nova_senha(cls, senha: str) -> str:
        if len(senha.encode("utf-8")) > LIMITE_BYTES_SENHA:
            raise ValueError("A senha não pode exceder 72 bytes.")
        return senha


class UsuarioAtualizacao(EsquemaDeEntrada):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    bio: str | None = Field(default=None, max_length=500)
    senha_atual: str | None = None
    nova_senha: str | None = Field(default=None, min_length=8)

    @field_validator("nome")
    @classmethod
    def normalizar_nome(cls, nome: str | None) -> str | None:
        if nome is None:
            return nome
        nome = " ".join(nome.split())
        if not nome:
            raise ValueError("Informe seu nome.")
        if len(nome.split()) < 2 or any(len(parte) < 2 for parte in nome.split()):
            raise ValueError("Informe nome e sobrenome.")
        return nome

    @field_validator("nova_senha")
    @classmethod
    def limitar_nova_senha(cls, senha: str | None) -> str | None:
        if senha is not None and len(senha.encode("utf-8")) > LIMITE_BYTES_SENHA:
            raise ValueError("A senha nao pode exceder 72 bytes.")
        return senha

    @model_validator(mode="after")
    def validar_alteracoes(self):
        if not any(valor is not None for valor in (self.nome, self.email, self.bio, self.nova_senha)):
            raise ValueError("Informe pelo menos um dado para atualizar.")
        if self.nova_senha is not None and not self.senha_atual:
            raise ValueError("Informe a senha atual para definir uma nova senha.")
        if self.senha_atual is not None and self.nova_senha is None:
            raise ValueError("Informe a nova senha junto com a senha atual.")
        return self


class UsuarioOut(EsquemaDeSaida):
    id: int
    nome: str
    email: EmailStr
    papel: str
    bio: str
    criado_em: DataHoraUTC
    foto_url: str | None = None


class SessaoOut(EsquemaDeSaida):
    access_token: str
    token_type: str = "bearer"
    expira_em: DataHoraUTC
    usuario: UsuarioOut
