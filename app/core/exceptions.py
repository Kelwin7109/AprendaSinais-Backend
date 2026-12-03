"""Erros de domínio sem dependência de HTTP."""


class ErroDeDominio(Exception):
    mensagem = "Não foi possível concluir a operação."

    def __init__(self, mensagem: str | None = None):
        self.mensagem = mensagem or self.mensagem
        super().__init__(self.mensagem)


class RegraDeNegocioViolada(ErroDeDominio):
    pass


class ValorInvalido(RegraDeNegocioViolada):
    mensagem = "O valor informado é inválido."


class EmailJaCadastrado(RegraDeNegocioViolada):
    mensagem = "Este e-mail já possui uma conta."


class NaoAutenticado(ErroDeDominio):
    mensagem = "É preciso entrar na conta para continuar."


class CredenciaisInvalidas(NaoAutenticado):
    mensagem = "E-mail ou senha incorretos."


class TokenInvalido(NaoAutenticado):
    mensagem = "Sessão inválida. Entre novamente."


class LinkDeRedefinicaoInvalido(NaoAutenticado):
    mensagem = "Este link de redefinição é inválido ou expirou."
