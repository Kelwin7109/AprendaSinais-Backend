"""Conexão SQLAlchemy e ciclo de sessão por requisição."""

from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import obter_configuracao


def _opcoes_do_engine(url: str) -> dict:
    if url.startswith("sqlite"):
        return {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool}
    return {"pool_pre_ping": True}


engine = create_engine(obter_configuracao().url_banco, **_opcoes_do_engine(obter_configuracao().url_banco))
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def criar_tabelas() -> None:
    import app.models  # noqa: F401 - registra os modelos no metadata

    Base.metadata.create_all(bind=engine)
    # Add user columns to existing databases without deleting user data.
    with engine.begin() as conexao:
        colunas = {coluna["name"] for coluna in inspect(conexao).get_columns("usuarios")}
        if "bio" not in colunas:
            conexao.execute(
                text("ALTER TABLE usuarios ADD COLUMN bio VARCHAR(500) NOT NULL DEFAULT ''")
            )
        if "papel" not in colunas:
            conexao.execute(
                text("ALTER TABLE usuarios ADD COLUMN papel VARCHAR(20) NOT NULL DEFAULT 'aluno'")
            )


def obter_sessao() -> Generator[Session, None, None]:
    sessao = SessionLocal()
    try:
        yield sessao
    finally:
        sessao.close()
