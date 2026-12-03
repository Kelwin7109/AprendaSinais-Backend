"""Consultas persistidas de usuário."""

from sqlalchemy import select

from app.models import Usuario
from app.repositories.base import RepositorioBase


class UsuarioRepositorio(RepositorioBase[Usuario]):
    @property
    def modelo(self):
        return Usuario

    def buscar_por_email(self, email: str) -> Usuario | None:
        consulta = select(Usuario).where(Usuario.email == Usuario.normalizar_email(email))
        return self._sessao.scalar(consulta)
