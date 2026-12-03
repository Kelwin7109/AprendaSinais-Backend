"""Camada de acesso aos dados."""

from app.repositories.base import RepositorioBase
from app.repositories.usuario import UsuarioRepositorio

__all__ = ["RepositorioBase", "UsuarioRepositorio"]
