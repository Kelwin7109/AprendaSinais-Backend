"""Entidade e regras próprias de usuário."""

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.core.datas import agora_utc
from app.core.exceptions import ValorInvalido
from app.db.database import Base
from app.core.security import HashDeSenha


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    papel: Mapped[str] = mapped_column(String(20), nullable=False, default="aluno", server_default="aluno")
    bio: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    _senha_hash: Mapped[str] = mapped_column("senha_hash", String(100), nullable=False)
    criado_em: Mapped[object] = mapped_column(DateTime(timezone=True), default=agora_utc, nullable=False)
    foto_perfil: Mapped["FotoPerfil | None"] = relationship(
        "FotoPerfil",
        back_populates="usuario",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def __init__(self, *, nome: str, email: str, papel: str = "aluno"):
        self.nome = nome
        self.email = self.normalizar_email(email)
        self.papel = papel
        self.bio = ""

    @staticmethod
    def normalizar_email(email: str) -> str:
        return email.strip().lower()

    def definir_senha(self, senha: str, hasher: HashDeSenha) -> None:
        self._senha_hash = hasher.gerar(senha)

    def senha_confere(self, senha: str, hasher: HashDeSenha) -> bool:
        return hasher.verificar(senha, self._senha_hash)

    @property
    def foto_url(self) -> str | None:
        foto = self.foto_perfil
        if foto is None:
            return None
        versao = int(foto.atualizado_em.timestamp() * 1_000_000)
        return f"/usuarios/{self.id}/foto?v={versao}"

    @validates("nome")
    def validar_nome(self, _chave: str, nome: str) -> str:
        nome = " ".join(nome.split())
        if not nome:
            raise ValorInvalido("O nome é obrigatório.")
        return nome

    def __repr__(self) -> str:
        return f"Usuario(id={self.id!r}, email={self.email!r})"
