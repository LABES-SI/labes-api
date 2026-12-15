import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.exc import SQLAlchemyError

from app.core.dependencies import get_gastos_educacao_service
from app.core.exceptions import AppError, WarehouseUnavailableError
from app.schemas.gastos_educacao import ConsultaAnualGastosResponse, ErroGastosResponse, FiltrosGastosResponse
from app.services.gastos_educacao_service import GastosEducacaoService


logger = logging.getLogger(__name__)
router = APIRouter(prefix='/gastos-educacao', tags=['gastos-educacao'])
ERROS = {
    404: {'model': ErroGastosResponse, 'description': 'Município inexistente ou fora do recorte do SIE.'},
    500: {'model': ErroGastosResponse, 'description': 'Falha interna inesperada.'},
    503: {'model': ErroGastosResponse, 'description': 'Warehouse indisponível.'},
}


async def _responder(operacao):
    try:
        return await operacao
    except AppError:
        raise
    except (SQLAlchemyError, OSError) as exc:
        logger.exception('Warehouse indisponível na consulta de gastos com Educação')
        raise WarehouseUnavailableError('Não foi possível consultar os gastos com Educação.') from exc
    except Exception as exc:
        logger.exception('Falha interna na consulta de gastos com Educação')
        raise AppError('Não foi possível processar a consulta de gastos com Educação.') from exc


@router.get('/municipios/{co_municipio}', response_model=ConsultaAnualGastosResponse, responses=ERROS)
async def get_consulta_anual(
    co_municipio: Annotated[int, Path(ge=1_000_000, le=9_999_999)],
    ano: Annotated[int, Query(ge=1000, le=9999)],
    service: Annotated[GastosEducacaoService, Depends(get_gastos_educacao_service)],
) -> ConsultaAnualGastosResponse:
    return await _responder(service.consulta_anual(co_municipio, ano))


@router.get('/filtros', response_model=FiltrosGastosResponse, responses=ERROS)
async def get_filtros_gastos(
    co_municipio: Annotated[int, Query(ge=1_000_000, le=9_999_999)],
    service: Annotated[GastosEducacaoService, Depends(get_gastos_educacao_service)],
) -> FiltrosGastosResponse:
    return await _responder(service.filtros(co_municipio))
