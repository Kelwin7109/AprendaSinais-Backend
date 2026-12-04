"""Entidades de aulas ao vivo e inscrições."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.datas import agora_utc
from app.db.database import Base
from app.models.usuario import Usuario


class AulaAoVivo(Base):
    __tablename__ = "aulas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    professor_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    titulo: Mapped[str] = mapped_column(String(140), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False, default="")
    inicio_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duracao_minutos: Mapped[int] = mapped_column(Integer, nullable=False)
    capacidade: Mapped[int | None] = mapped_column(Integer, nullable=True)
    meet_url: Mapped[str] = mapped_column(String(500), nullable=False)
    ativa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora_utc, nullable=False)

    professor: Mapped[Usuario] = relationship(foreign_keys=[professor_id])
    inscricoes: Mapped[list["InscricaoAula"]] = relationship(
        back_populates="aula", cascade="all, delete-orphan"
    )


class InscricaoAula(Base):
    __tablename__ = "inscricoes_aulas"
    __table_args__ = (
        UniqueConstraint("aula_id", "aluno_id", name="uq_inscricao_aula_aluno"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    aula_id: Mapped[int] = mapped_column(
        ForeignKey("aulas.id", ondelete="CASCADE"), index=True, nullable=False
    )
    aluno_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    presente: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    inscrito_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora_utc, nullable=False)

    aula: Mapped[AulaAoVivo] = relationship(back_populates="inscricoes")
    aluno: Mapped[Usuario] = relationship(foreign_keys=[aluno_id])
