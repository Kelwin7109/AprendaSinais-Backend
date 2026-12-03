"""Funções para trabalhar com datas conscientes de fuso horário."""

from datetime import datetime, timezone


def agora_utc() -> datetime:
    """Retorna o instante atual em UTC, sem depender do fuso do servidor."""
    return datetime.now(timezone.utc)
