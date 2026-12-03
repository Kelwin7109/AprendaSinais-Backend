"""Learning progress, exercise attempts and live-class attendance."""

from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.core.datas import agora_utc
from app.db.database import Base


class ProgressoUsuario(Base):
    __tablename__ = "progresso_usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), unique=True, index=True)
    etapas_concluidas: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    etapa_atual: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    tempo_estudo_minutos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    dias_seguidos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ultima_data_estudo: Mapped[date | None] = mapped_column(Date, nullable=True)


class TentativaExercicio(Base):
    __tablename__ = "tentativas_exercicios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), index=True)
    etapa_id: Mapped[int] = mapped_column(Integer, nullable=False)
    acertou: Mapped[bool] = mapped_column(Boolean, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora_utc, nullable=False)


class EstudoRegistrado(Base):
    __tablename__ = "estudos_registrados"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), index=True)
    minutos: Mapped[int] = mapped_column(Integer, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora_utc, nullable=False)


class PresencaAula(Base):
    __tablename__ = "presencas_aulas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), index=True)
    titulo_aula: Mapped[str] = mapped_column(String(180), nullable=False)
    professor: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    entrada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    saida_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora_utc, nullable=False)
    duracao_segundos: Mapped[int] = mapped_column(Integer, nullable=False)
