"""Contratos JSON para aulas ao vivo."""

from datetime import datetime
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator

from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida


def _validar_link_meet(url: str) -> str:
    url = url.strip()
    try:
        partes = urlsplit(url)
    except ValueError as erro:
        raise ValueError("Informe um link válido do Google Meet.") from erro
    if partes.scheme != "https" or partes.hostname != "meet.google.com":
        raise ValueError("Use um link HTTPS do Google Meet.")
    return url


class AulaCreate(EsquemaDeEntrada):
    titulo: str = Field(min_length=1, max_length=140)
    descricao: str = Field(default="", max_length=1000)
    inicio_em: DataHoraUTC
    duracao_minutos: int = Field(ge=15, le=240)
    capacidade: int | None = Field(default=None, ge=1, le=500)
    meet_url: str = Field(min_length=1, max_length=500)

    @field_validator("titulo")
    @classmethod
    def normalizar_titulo(cls, valor: str) -> str:
        valor = " ".join(valor.split())
        if not valor:
            raise ValueError("Informe o nome da aula.")
        return valor

    @field_validator("descricao")
    @classmethod
    def normalizar_descricao(cls, valor: str) -> str:
        return valor.strip()

    @field_validator("meet_url")
    @classmethod
    def validar_meet_url(cls, valor: str) -> str:
        return _validar_link_meet(valor)


class AulaUpdate(EsquemaDeEntrada):
    titulo: str | None = Field(default=None, min_length=1, max_length=140)
    descricao: str | None = Field(default=None, max_length=1000)
    inicio_em: DataHoraUTC | None = None
    duracao_minutos: int | None = Field(default=None, ge=15, le=240)
    capacidade: int | None = Field(default=None, ge=1, le=500)
    meet_url: str | None = Field(default=None, min_length=1, max_length=500)
    ativa: bool | None = None

    @field_validator("titulo")
    @classmethod
    def normalizar_titulo(cls, valor: str | None) -> str | None:
        if valor is None:
            return valor
        valor = " ".join(valor.split())
        if not valor:
            raise ValueError("Informe o nome da aula.")
        return valor

    @field_validator("descricao")
    @classmethod
    def normalizar_descricao(cls, valor: str | None) -> str | None:
        return valor.strip() if valor is not None else valor

    @field_validator("meet_url")
    @classmethod
    def validar_meet_url(cls, valor: str | None) -> str | None:
        return _validar_link_meet(valor) if valor is not None else valor

    @model_validator(mode="after")
    def validar_campos_enviados(self):
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo para atualizar.")
        for campo in (
            "titulo",
            "descricao",
            "inicio_em",
            "duracao_minutos",
            "meet_url",
            "ativa",
        ):
            if campo in self.model_fields_set and getattr(self, campo) is None:
                raise ValueError(f"O campo {campo} não pode ser nulo.")
        return self


class PresencaUpdate(EsquemaDeEntrada):
    presente: bool


class AulaOut(EsquemaDeSaida):
    id: int
    titulo: str
    descricao: str
    inicio_em: DataHoraUTC
    duracao_minutos: int
    capacidade: int | None
    vagas_disponiveis: int | None
    meet_url: str | None
    ativa: bool
    inscritos_count: int
    inscrito: bool
    professor: str


class InscricaoOut(EsquemaDeSaida):
    aluno_id: int
    nome: str
    email: str
    presente: bool
