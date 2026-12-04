"""Endpoints de agenda, inscrição e chamada de aulas ao vivo."""

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import UsuarioAtual
from app.core.datas import agora_utc
from app.db.database import obter_sessao
from app.models import AulaAoVivo, InscricaoAula, Usuario
from app.schemas.aula import AulaCreate, AulaOut, AulaUpdate, InscricaoOut, PresencaUpdate

router = APIRouter(prefix="/aulas", tags=["Aulas ao vivo"])
SessaoDB = Annotated[Session, Depends(obter_sessao)]


def _exigir_professor(usuario: Usuario) -> None:
    if usuario.papel != "professor":
        raise HTTPException(status_code=403, detail="Apenas professores podem gerenciar aulas.")


def _buscar_aula_do_professor(aula_id: int, usuario: Usuario, db: Session) -> AulaAoVivo:
    aula = db.get(AulaAoVivo, aula_id)
    if aula is None:
        raise HTTPException(status_code=404, detail="Aula não encontrada.")
    if aula.professor_id != usuario.id:
        raise HTTPException(status_code=403, detail="Esta aula pertence a outro professor.")
    return aula


def _como_utc(valor: datetime) -> datetime:
    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(timezone.utc)


def _formatar_aulas(aulas: list[AulaAoVivo], usuario: Usuario, db: Session) -> list[dict]:
    if not aulas:
        return []

    ids_aulas = [aula.id for aula in aulas]
    ids_professores = {aula.professor_id for aula in aulas}
    contagens = dict(
        db.execute(
            select(InscricaoAula.aula_id, func.count(InscricaoAula.id))
            .where(InscricaoAula.aula_id.in_(ids_aulas))
            .group_by(InscricaoAula.aula_id)
        ).all()
    )
    nomes_professores = dict(
        db.execute(
            select(Usuario.id, Usuario.nome).where(Usuario.id.in_(ids_professores))
        ).all()
    )
    aulas_inscritas = set()
    if usuario.papel == "aluno":
        aulas_inscritas = set(
            db.scalars(
                select(InscricaoAula.aula_id).where(
                    InscricaoAula.aula_id.in_(ids_aulas),
                    InscricaoAula.aluno_id == usuario.id,
                )
            ).all()
        )

    respostas = []
    for aula in aulas:
        inscritos = contagens.get(aula.id, 0)
        inscrito = aula.id in aulas_inscritas
        respostas.append(
            {
                "id": aula.id,
                "titulo": aula.titulo,
                "descricao": aula.descricao,
                "inicio_em": aula.inicio_em,
                "duracao_minutos": aula.duracao_minutos,
                "capacidade": aula.capacidade,
                "vagas_disponiveis": (
                    max(aula.capacidade - inscritos, 0) if aula.capacidade is not None else None
                ),
                "meet_url": aula.meet_url if usuario.papel == "professor" or inscrito else None,
                "ativa": aula.ativa,
                "inscritos_count": inscritos,
                "inscrito": inscrito,
                "professor": nomes_professores[aula.professor_id],
            }
        )
    return respostas


@router.get("", response_model=list[AulaOut], summary="Listar aulas disponíveis")
def listar_aulas(
    usuario: UsuarioAtual,
    db: SessaoDB,
    incluir_inativas: bool = Query(default=False, alias="incluirInativas"),
) -> list[dict]:
    if incluir_inativas:
        _exigir_professor(usuario)

    consulta = select(AulaAoVivo)
    if usuario.papel == "professor":
        consulta = consulta.where(AulaAoVivo.professor_id == usuario.id)
    elif incluir_inativas:
        raise HTTPException(status_code=403, detail="Apenas professores podem ver aulas inativas.")

    if not incluir_inativas:
        consulta = consulta.where(
            AulaAoVivo.ativa.is_(True),
            AulaAoVivo.inicio_em >= agora_utc(),
        )

    aulas = list(db.scalars(consulta.order_by(AulaAoVivo.inicio_em.asc())).all())
    return _formatar_aulas(aulas, usuario, db)


@router.post("", response_model=AulaOut, status_code=status.HTTP_201_CREATED, summary="Agendar aula")
def criar_aula(dados: AulaCreate, usuario: UsuarioAtual, db: SessaoDB) -> dict:
    _exigir_professor(usuario)
    if dados.inicio_em <= agora_utc():
        raise HTTPException(status_code=422, detail="A data da aula deve estar no futuro.")

    aula = AulaAoVivo(
        professor_id=usuario.id,
        titulo=dados.titulo,
        descricao=dados.descricao,
        inicio_em=dados.inicio_em,
        duracao_minutos=dados.duracao_minutos,
        capacidade=dados.capacidade,
        meet_url=dados.meet_url,
    )
    db.add(aula)
    db.commit()
    db.refresh(aula)
    return _formatar_aulas([aula], usuario, db)[0]


@router.patch("/{aula_id}", response_model=AulaOut, summary="Editar ou cancelar aula")
def atualizar_aula(aula_id: int, dados: AulaUpdate, usuario: UsuarioAtual, db: SessaoDB) -> dict:
    _exigir_professor(usuario)
    aula = _buscar_aula_do_professor(aula_id, usuario, db)
    alteracoes = dados.model_dump(exclude_unset=True)

    if "inicio_em" in alteracoes and alteracoes["inicio_em"] <= agora_utc():
        raise HTTPException(status_code=422, detail="A data da aula deve estar no futuro.")
    if alteracoes.get("capacidade") is not None:
        inscritos = db.scalar(
            select(func.count(InscricaoAula.id)).where(InscricaoAula.aula_id == aula.id)
        ) or 0
        if alteracoes["capacidade"] < inscritos:
            raise HTTPException(
                status_code=422,
                detail="A capacidade não pode ser menor que o número de alunos inscritos.",
            )

    for campo, valor in alteracoes.items():
        setattr(aula, campo, valor)
    db.commit()
    db.refresh(aula)
    return _formatar_aulas([aula], usuario, db)[0]


@router.post(
    "/{aula_id}/inscricoes",
    status_code=status.HTTP_201_CREATED,
    summary="Inscrever-se em uma aula",
)
def inscrever_aluno(aula_id: int, usuario: UsuarioAtual, db: SessaoDB) -> dict[str, str]:
    if usuario.papel != "aluno":
        raise HTTPException(status_code=403, detail="Somente alunos podem se inscrever em aulas.")

    aula = db.scalar(
        select(AulaAoVivo).where(AulaAoVivo.id == aula_id).with_for_update()
    )
    if aula is None:
        raise HTTPException(status_code=404, detail="Aula não encontrada.")
    if not aula.ativa or _como_utc(aula.inicio_em) <= agora_utc():
        raise HTTPException(status_code=409, detail="As inscrições para esta aula estão encerradas.")
    existente = db.scalar(
        select(InscricaoAula).where(
            InscricaoAula.aula_id == aula.id,
            InscricaoAula.aluno_id == usuario.id,
        )
    )
    if existente is not None:
        raise HTTPException(status_code=409, detail="Você já está inscrito nesta aula.")

    inscritos = db.scalar(
        select(func.count(InscricaoAula.id)).where(InscricaoAula.aula_id == aula.id)
    ) or 0
    if aula.capacidade is not None and inscritos >= aula.capacidade:
        raise HTTPException(status_code=409, detail="Não há mais vagas nesta aula.")

    db.add(InscricaoAula(aula_id=aula.id, aluno_id=usuario.id))
    try:
        db.commit()
    except IntegrityError as erro:
        db.rollback()
        raise HTTPException(status_code=409, detail="Você já está inscrito nesta aula.") from erro
    return {"mensagem": "Inscrição confirmada."}


@router.delete("/{aula_id}/inscricoes", summary="Cancelar inscrição em uma aula")
def cancelar_inscricao(aula_id: int, usuario: UsuarioAtual, db: SessaoDB) -> dict[str, str]:
    if usuario.papel != "aluno":
        raise HTTPException(status_code=403, detail="Somente alunos podem cancelar inscrições.")
    inscricao = db.scalar(
        select(InscricaoAula).where(
            InscricaoAula.aula_id == aula_id,
            InscricaoAula.aluno_id == usuario.id,
        )
    )
    if inscricao is None:
        raise HTTPException(status_code=404, detail="Inscrição não encontrada.")
    db.delete(inscricao)
    db.commit()
    return {"mensagem": "Inscrição cancelada."}


@router.get("/{aula_id}/inscricoes", response_model=list[InscricaoOut], summary="Listar inscritos")
def listar_inscricoes(aula_id: int, usuario: UsuarioAtual, db: SessaoDB) -> list[dict]:
    _exigir_professor(usuario)
    _buscar_aula_do_professor(aula_id, usuario, db)
    linhas = db.execute(
        select(InscricaoAula, Usuario)
        .join(Usuario, Usuario.id == InscricaoAula.aluno_id)
        .where(InscricaoAula.aula_id == aula_id)
        .order_by(Usuario.nome.asc())
    ).all()
    return [
        {
            "aluno_id": inscricao.aluno_id,
            "nome": aluno.nome,
            "email": aluno.email,
            "presente": inscricao.presente,
        }
        for inscricao, aluno in linhas
    ]


@router.patch(
    "/{aula_id}/inscricoes/{aluno_id}",
    response_model=InscricaoOut,
    summary="Registrar presença do aluno",
)
def atualizar_presenca(
    aula_id: int,
    aluno_id: int,
    dados: PresencaUpdate,
    usuario: UsuarioAtual,
    db: SessaoDB,
) -> dict:
    _exigir_professor(usuario)
    aula = _buscar_aula_do_professor(aula_id, usuario, db)
    inscricao = db.scalar(
        select(InscricaoAula).where(
            InscricaoAula.aula_id == aula.id,
            InscricaoAula.aluno_id == aluno_id,
        )
    )
    if inscricao is None:
        raise HTTPException(status_code=404, detail="Aluno não está inscrito nesta aula.")

    inscricao.presente = dados.presente
    db.commit()
    aluno = db.get(Usuario, aluno_id)
    return {
        "aluno_id": aluno_id,
        "nome": aluno.nome,
        "email": aluno.email,
        "presente": inscricao.presente,
    }
