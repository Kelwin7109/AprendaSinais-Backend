"""Hash de senha e emissão/verificação de tokens JWT."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.exceptions import TokenInvalido

LIMITE_BYTES_SENHA = 72


class HashDeSenha(ABC):
    @abstractmethod
    def gerar(self, senha: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def verificar(self, senha: str, hash_armazenado: str) -> bool:
        raise NotImplementedError


class HashBcrypt(HashDeSenha):
    def gerar(self, senha: str) -> str:
        if len(senha.encode("utf-8")) > LIMITE_BYTES_SENHA:
            raise ValueError("A senha excede o limite de 72 bytes.")
        return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    def verificar(self, senha: str, hash_armazenado: str) -> bool:
        if len(senha.encode("utf-8")) > LIMITE_BYTES_SENHA:
            return False
        try:
            return bcrypt.checkpw(senha.encode("utf-8"), hash_armazenado.encode("utf-8"))
        except (ValueError, TypeError):
            return False


@dataclass(frozen=True)
class TokenEmitido:
    valor: str
    expira_em: datetime


class TokenJWT:
    ALGORITMO = "HS256"

    def __init__(self, segredo: str, expira_minutos: int):
        self._segredo = segredo
        self._validade = timedelta(minutes=expira_minutos)

    def emitir(self, usuario_id: int, agora: datetime | None = None) -> TokenEmitido:
        expira_em = (agora or datetime.now(timezone.utc)) + self._validade
        valor = jwt.encode({"sub": str(usuario_id), "exp": expira_em}, self._segredo, algorithm=self.ALGORITMO)
        return TokenEmitido(valor=valor, expira_em=expira_em)

    def ler(self, token: str) -> int:
        try:
            conteudo = jwt.decode(
                token,
                self._segredo,
                algorithms=[self.ALGORITMO],
                options={"require": ["sub", "exp"]},
            )
            return int(conteudo["sub"])
        except jwt.ExpiredSignatureError as erro:
            raise TokenInvalido("Sessão expirada. Entre novamente.") from erro
        except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as erro:
            raise TokenInvalido() from erro
