"""Entidades persistidas no banco."""

from app.models.usuario import Usuario
from app.models.foto_perfil import FotoPerfil
from app.models.atividade import EstudoRegistrado, PresencaAula, ProgressoUsuario, TentativaExercicio
from app.models.redefinicao_senha import RedefinicaoSenha

__all__ = [
    "Usuario",
    "FotoPerfil",
    "EstudoRegistrado",
    "PresencaAula",
    "ProgressoUsuario",
    "TentativaExercicio",
    "RedefinicaoSenha",
]
