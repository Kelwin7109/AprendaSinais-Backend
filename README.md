# Backend AprendaSinais

API FastAPI com cadastro de alunos e professores por código de convite, autenticação JWT e perfil protegido.

## Rodar localmente

1. Entre nesta pasta e crie um ambiente virtual com Python 3.12: `py -3.12 -m venv .venv`.
2. Ative-o no PowerShell: `.venv\Scripts\Activate.ps1`.
3. Instale as dependências: `pip install -r requirements.txt`.
4. Copie `.env.example` para `.env` e troque `JWT_SECRET` por um segredo aleatório.
5. Inicie: `uvicorn app.main:app --reload --port 8001`.
6. Abra `http://localhost:8001/docs`.

O SQLite é criado automaticamente na primeira inicialização. O cadastro aceita `nome`, `email` e `senha`; `papel` é opcional e assume `aluno`. Para criar um professor, envie `papel: "professor"` e `codigoConvite` igual ao segredo `TEACHER_SIGNUP_CODE` configurado no ambiente do backend. Sem o código correto, a API recusa o cadastro. O token é Bearer e dura o tempo definido em `JWT_EXPIRA_MINUTOS`.

## Rotas

- `GET /`: estado da API.
- `POST /usuarios`: cria conta (201).
- `POST /usuarios/login`: autentica e retorna `accessToken` (200).
- `GET /usuarios/me`: retorna o perfil do token (401 sem token válido).
- `POST /usuarios/me/foto`: atualiza a foto do usuário autenticado. Recebe uma imagem PNG, JPG ou WebP em `imagemBase64`, limitada a 5 MB.
- `GET /usuarios/{usuarioId}/foto`: entrega a foto de perfil para exibição no navegador.
- `GET /aulas`: lista as próximas aulas ativas para alunos autenticados.
- `GET /aulas?incluirInativas=true`: lista as aulas do professor autenticado, inclusive canceladas e passadas.
- `POST /aulas` e `PATCH /aulas/{aulaId}`: professores agendam, editam e cancelam aulas. O link deve ser do Google Meet.
- `POST/DELETE /aulas/{aulaId}/inscricoes`: alunos se inscrevem ou cancelam a inscrição; o link do Meet só é retornado a alunos inscritos.
- `GET /aulas/{aulaId}/inscricoes` e `PATCH /aulas/{aulaId}/inscricoes/{alunoId}`: o professor responsável consulta inscritos e registra presença.

As respostas de erro usam `{ "error": { "code", "message", "details" } }`.
