"""Operações de cadastro, login e identificação de usuários."""

from dataclasses import dataclass

from app.core.exceptions import CredenciaisInvalidas, EmailJaCadastrado, TokenInvalido
from app.core.security import HashDeSenha, TokenEmitido, TokenJWT
from app.models import Usuario
from app.repositories.usuario import UsuarioRepositorio


@dataclass(frozen=True)
class Sessao:
    usuario: Usuario
    token: TokenEmitido


class UsuarioServico:
    def __init__(self, repositorio: UsuarioRepositorio, hasher: HashDeSenha, tokens: TokenJWT | None = None):
        self._repositorio = repositorio
        self._hasher = hasher
        self._tokens = tokens

    def cadastrar(self, nome: str, email: str, senha: str, *, papel: str = "aluno") -> Usuario:
        if self._repositorio.buscar_por_email(email):
            raise EmailJaCadastrado()
        usuario = Usuario(nome=nome, email=email, papel=papel)
        usuario.definir_senha(senha, self._hasher)
        return self._repositorio.salvar(usuario)

    def autenticar(self, email: str, senha: str) -> Usuario:
        usuario = self._repositorio.buscar_por_email(email)
        if usuario is None or not usuario.senha_confere(senha, self._hasher):
            raise CredenciaisInvalidas()
        return usuario

    def entrar(self, email: str, senha: str) -> Sessao:
        usuario = self.autenticar(email, senha)
        return Sessao(usuario, self._exigir_tokens().emitir(usuario.id))

    def usuario_do_token(self, token: str) -> Usuario:
        usuario_id = self._exigir_tokens().ler(token)
        usuario = self._repositorio.buscar_por_id(usuario_id)
        if usuario is None:
            raise TokenInvalido()
        return usuario

    def atualizar(
        self,
        usuario: Usuario,
        *,
        nome: str | None = None,
        email: str | None = None,
        bio: str | None = None,
        senha_atual: str | None = None,
        nova_senha: str | None = None,
    ) -> Usuario:
        if email is not None:
            email_normalizado = Usuario.normalizar_email(email)
            existente = self._repositorio.buscar_por_email(email_normalizado)
            if existente is not None and existente.id != usuario.id:
                raise EmailJaCadastrado()
            usuario.email = email_normalizado

        if nome is not None:
            usuario.nome = nome
        if bio is not None:
            usuario.bio = bio
        if nova_senha is not None:
            if senha_atual is None or not usuario.senha_confere(senha_atual, self._hasher):
                raise CredenciaisInvalidas("Senha atual incorreta.")
            usuario.definir_senha(nova_senha, self._hasher)

        return self._repositorio.salvar(usuario)

    def redefinir_senha(self, usuario: Usuario, nova_senha: str) -> Usuario:
        usuario.definir_senha(nova_senha, self._hasher)
        return self._repositorio.salvar(usuario)

    def _exigir_tokens(self) -> TokenJWT:
        if self._tokens is None:
            raise RuntimeError("O serviço foi criado sem emissor de tokens.")
        return self._tokens
