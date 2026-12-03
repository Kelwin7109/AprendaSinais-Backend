"""Contracts for learning activity APIs."""

from pydantic import Field
from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida


class MinutosEstudadosIn(EsquemaDeEntrada):
    minutos_estudados: int = Field(default=0, ge=0, le=240)


class TentativaIn(EsquemaDeEntrada):
    etapa_id: int = Field(ge=1, le=10)
    acertou: bool


class ProgressoOut(EsquemaDeSaida):
    etapas_concluidas: list[int]
    etapa_atual: int
    tempo_estudo_minutos: int
    dias_seguidos: int


class AnalyticsOut(EsquemaDeSaida):
    precisao_exercicios: int
    total_tentativas: int
    tempo_estudo_minutos: int
    dias_seguidos: int
    minutos_ultima_semana: list[int]


class PresencaIn(EsquemaDeEntrada):
    titulo_aula: str = Field(min_length=1, max_length=180)
    professor: str = Field(default="", max_length=120)
    duracao_segundos: int = Field(ge=0, le=21600)


class PresencaOut(EsquemaDeSaida):
    id: int
    titulo_aula: str
    professor: str
    entrada_em: DataHoraUTC
    saida_em: DataHoraUTC
    duracao_segundos: int
