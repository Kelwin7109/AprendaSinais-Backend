"""Bases dos contratos JSON."""

from datetime import datetime, timezone
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict


def _garantir_utc(data: datetime) -> datetime:
    if data.tzinfo is None:
        return data.replace(tzinfo=timezone.utc)
    return data.astimezone(timezone.utc)


DataHoraUTC = Annotated[datetime, AfterValidator(_garantir_utc)]


def _para_camel(nome: str) -> str:
    partes = nome.split("_")
    return partes[0] + "".join(parte.capitalize() for parte in partes[1:])


class EsquemaDeEntrada(BaseModel):
    model_config = ConfigDict(alias_generator=_para_camel, populate_by_name=True)


class EsquemaDeSaida(BaseModel):
    model_config = ConfigDict(alias_generator=_para_camel, populate_by_name=True, from_attributes=True)
