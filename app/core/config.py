"""Configuração carregada do ambiente."""

from dataclasses import dataclass
from functools import lru_cache
import os

from dotenv import load_dotenv

load_dotenv()

ORIGENS_FRONTEND_PUBLICADAS = (
    "https://aprenda-sinais.vercel.app",
    "https://aprenda-sinais-ch4b.vercel.app",
)


class ConfiguracaoInvalida(RuntimeError):
    """Configuração necessária ausente ou inválida."""


@dataclass(frozen=True)
class Configuracao:
    database_url: str = ""
    jwt_secret: str = ""
    jwt_expira_minutos: int = 60
    frontend_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    teacher_signup_code: str = ""
    resend_api_key: str = ""
    email_from: str = ""
    password_reset_url: str = "http://localhost:5173/redefinir-senha"

    @classmethod
    def do_ambiente(cls) -> "Configuracao":
        try:
            minutos = int(
                os.getenv("JWT_EXPIRA_MINUTOS", os.getenv("JWT_EXPIRES_MINUTES", "120"))
            )
        except ValueError as erro:
            raise ConfiguracaoInvalida("JWT_EXPIRA_MINUTOS precisa ser um número inteiro.") from erro
        return cls(
            database_url=os.getenv("DATABASE_URL", "").strip(),
            jwt_secret=os.getenv("JWT_SECRET", "").strip(),
            jwt_expira_minutos=minutos,
            frontend_origins=os.getenv("FRONTEND_ORIGINS", cls.frontend_origins).strip(),
            teacher_signup_code=os.getenv("TEACHER_SIGNUP_CODE", "").strip(),
            resend_api_key=os.getenv("RESEND_API_KEY", "").strip(),
            email_from=os.getenv("EMAIL_FROM", "").strip(),
            password_reset_url=os.getenv(
                "PASSWORD_RESET_URL",
                cls.password_reset_url,
            ).strip(),
        )

    @property
    def url_banco(self) -> str:
        if not self.database_url:
            raise ConfiguracaoInvalida("Configure DATABASE_URL. Copie .env.example para .env.")
        return self.database_url

    def segredo_jwt(self) -> str:
        if len(self.jwt_secret) < 32 or self.jwt_secret == "gere-um-segredo-longo-e-aleatorio":
            raise ConfiguracaoInvalida(
                "Configure JWT_SECRET no .env com pelo menos 32 caracteres aleatórios."
            )
        if self.jwt_expira_minutos < 1:
            raise ConfiguracaoInvalida("JWT_EXPIRES_MINUTES deve ser maior que zero.")
        return self.jwt_secret

    @property
    def origens_frontend(self) -> list[str]:
        configuradas = [
            origem.strip() for origem in self.frontend_origins.split(",") if origem.strip()
        ]
        return list(dict.fromkeys([*configuradas, *ORIGENS_FRONTEND_PUBLICADAS]))


@lru_cache
def obter_configuracao() -> Configuracao:
    return Configuracao.do_ambiente()
