"""Foto de perfil armazenada separadamente dos dados de usuário."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.datas import agora_utc
from app.db.database import Base
from app.models.usuario import Usuario


class FotoPerfil(Base):
    __tablename__ = "fotos_perfil"

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tipo_mime: Mapped[str] = mapped_column(String(32), nullable=False)
    conteudo: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=agora_utc,
        onupdate=agora_utc,
        nullable=False,
    )
    usuario: Mapped[Usuario] = relationship(back_populates="foto_perfil")
