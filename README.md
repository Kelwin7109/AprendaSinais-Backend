# Backend AprendaSinais

API em FastAPI, organizada seguindo os manuais: configuração, domínio, repositórios,
serviços, schemas e rotas. Inclui cadastro, login com JWT e consulta protegida do perfil.

## Rodar localmente

1. Entre nesta pasta e crie um ambiente virtual com Python 3.12: `py -3.12 -m venv .venv`.
2. Ative-o no PowerShell: `.venv\Scripts\Activate.ps1`.
3. Instale as dependências: `pip install -r requirements.txt`.
4. Copie `.env.example` para `.env` e troque `JWT_SECRET` por um segredo aleatório.
5. Inicie: `uvicorn app.main:app --reload --port 8001`.
6. Abra `http://localhost:8001/docs`.

O SQLite é criado automaticamente na primeira inicialização. A API aceita os campos
`nome`, `email` e `senha` no cadastro. Ela não inicia sessão automaticamente após o
cadastro; faça login em `POST /usuarios/login`. O token é Bearer e dura o tempo definido
em `JWT_EXPIRA_MINUTOS`.

## Rotas

- `GET /`: estado da API.
- `POST /usuarios`: cria conta (201).
- `POST /usuarios/login`: autentica e retorna `accessToken` (200).
- `GET /usuarios/me`: retorna o perfil do token (401 sem token válido).

As respostas de erro usam `{ "error": { "code", "message", "details" } }`.
