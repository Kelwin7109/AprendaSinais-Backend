"""Authenticated endpoints for learning progress and class attendance."""

from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.api.dependencies import UsuarioAtual
from app.core.datas import agora_utc
from app.db.database import obter_sessao
from app.models.atividade import EstudoRegistrado, PresencaAula, ProgressoUsuario, TentativaExercicio
from app.schemas.atividade import AnalyticsOut, MinutosEstudadosIn, PresencaIn, PresencaOut, ProgressoOut, TentativaIn

router = APIRouter(prefix="/usuarios/me", tags=["Aprendizado"])
SessaoDB = Annotated[Session, Depends(obter_sessao)]


def _obter_progresso(db: Session, usuario_id: int) -> ProgressoUsuario:
    progresso = db.scalar(select(ProgressoUsuario).where(ProgressoUsuario.usuario_id == usuario_id))
    if progresso is None:
        progresso = ProgressoUsuario(usuario_id=usuario_id, etapas_concluidas=[])
        db.add(progresso)
        db.commit()
        db.refresh(progresso)
    return progresso


@router.get("/progresso", response_model=ProgressoOut)
def consultar_progresso(usuario: UsuarioAtual, db: SessaoDB):
    return _obter_progresso(db, usuario.id)


@router.post("/progresso/etapas/{etapa_id}/concluir", response_model=ProgressoOut)
def concluir_etapa(etapa_id: int, dados: MinutosEstudadosIn, usuario: UsuarioAtual, db: SessaoDB):
    if not 1 <= etapa_id <= 10:
        raise HTTPException(status_code=422, detail="Etapa fora do intervalo permitido.")
    progresso = _obter_progresso(db, usuario.id)
    if etapa_id not in progresso.etapas_concluidas:
        progresso.etapas_concluidas = sorted([*progresso.etapas_concluidas, etapa_id])
        progresso.etapa_atual = min(max(progresso.etapas_concluidas) + 1, 10)
        progresso.tempo_estudo_minutos += dados.minutos_estudados
        hoje = date.today()
        if progresso.ultima_data_estudo == hoje:
            pass
        elif progresso.ultima_data_estudo == hoje - timedelta(days=1):
            progresso.dias_seguidos += 1
        else:
            progresso.dias_seguidos = 1
        progresso.ultima_data_estudo = hoje
        if dados.minutos_estudados:
            db.add(EstudoRegistrado(usuario_id=usuario.id, minutos=dados.minutos_estudados))
        db.add(progresso)
        db.commit()
        db.refresh(progresso)
    return progresso


@router.post("/tentativas", status_code=201, response_model=AnalyticsOut)
def registrar_tentativa(dados: TentativaIn, usuario: UsuarioAtual, db: SessaoDB):
    db.add(TentativaExercicio(usuario_id=usuario.id, etapa_id=dados.etapa_id, acertou=dados.acertou))
    db.commit()
    return _analytics(db, usuario.id)


def _analytics(db: Session, usuario_id: int) -> dict:
    progresso = _obter_progresso(db, usuario_id)
    total, acertos = db.execute(
        select(
            func.count(TentativaExercicio.id),
            func.coalesce(func.sum(case((TentativaExercicio.acertou.is_(True), 1), else_=0)), 0),
        ).where(TentativaExercicio.usuario_id == usuario_id)
    ).one()
    inicio = date.today() - timedelta(days=6)
    eventos = db.scalars(
        select(EstudoRegistrado).where(
            EstudoRegistrado.usuario_id == usuario_id,
            EstudoRegistrado.criado_em >= agora_utc() - timedelta(days=7),
        )
    ).all()
    minutos_por_dia = {}
    for evento in eventos:
        dia = evento.criado_em.date()
        if dia >= inicio:
            minutos_por_dia[dia] = minutos_por_dia.get(dia, 0) + evento.minutos
    return {
        "precisao_exercicios": round((int(acertos or 0) / int(total)) * 100) if total else 0,
        "total_tentativas": int(total or 0),
        "tempo_estudo_minutos": progresso.tempo_estudo_minutos,
        "dias_seguidos": progresso.dias_seguidos,
        "minutos_ultima_semana": [minutos_por_dia.get(inicio + timedelta(days=i), 0) for i in range(7)],
    }


@router.get("/analytics", response_model=AnalyticsOut)
def consultar_analytics(usuario: UsuarioAtual, db: SessaoDB):
    return _analytics(db, usuario.id)


@router.get("/presencas", response_model=list[PresencaOut])
def listar_presencas(usuario: UsuarioAtual, db: SessaoDB):
    query = (
        select(PresencaAula)
        .where(PresencaAula.usuario_id == usuario.id)
        .order_by(PresencaAula.entrada_em.desc())
        .limit(50)
    )
    return list(db.scalars(query).all())


@router.post("/presencas", response_model=PresencaOut, status_code=201)
def registrar_presenca(dados: PresencaIn, usuario: UsuarioAtual, db: SessaoDB):
    saida = agora_utc()
    presenca = PresencaAula(
        usuario_id=usuario.id,
        titulo_aula=dados.titulo_aula.strip(),
        professor=dados.professor.strip(),
        entrada_em=saida - timedelta(seconds=dados.duracao_segundos),
        saida_em=saida,
        duracao_segundos=dados.duracao_segundos,
    )
    db.add(presenca)
    db.commit()
    db.refresh(presenca)
    return presenca
