"""Operações comuns de persistência."""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from sqlalchemy.orm import Session

Entidade = TypeVar("Entidade")


class RepositorioBase(ABC, Generic[Entidade]):
    def __init__(self, sessao: Session):
        self._sessao = sessao

    @property
    @abstractmethod
    def modelo(self):
        raise NotImplementedError

    def buscar_por_id(self, entidade_id: int):
        return self._sessao.get(self.modelo, entidade_id)

    def salvar(self, entidade: Entidade) -> Entidade:
        self._sessao.add(entidade)
        self._sessao.commit()
        self._sessao.refresh(entidade)
        return entidade

    def remover(self, entidade: Entidade) -> None:
        self._sessao.delete(entidade)
        self._sessao.commit()
