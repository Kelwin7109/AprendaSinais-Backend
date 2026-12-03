"""Entidades persistidas no banco."""

from app.models.usuario import Usuario
from app.models.atividade import EstudoRegistrado, PresencaAula, ProgressoUsuario, TentativaExercicio
from app.models.redefinicao_senha import RedefinicaoSenha

__all__ = [
    "Usuario",
    "EstudoRegistrado",
    "PresencaAula",
    "ProgressoUsuario",
    "TentativaExercicio",
    "RedefinicaoSenha",
]
