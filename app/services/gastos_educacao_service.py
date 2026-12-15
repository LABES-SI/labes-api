from datetime import timezone
from decimal import Decimal

from app.core.exceptions import NotFoundError
from app.domain.gastos_educacao import ContaEducacao
from app.repositories.gastos_educacao_repository import GastosEducacaoRepository
from app.schemas.gastos_educacao import (
    ConsultaAnualGastosData,
    ConsultaAnualGastosResponse,
    FiltrosConsultaAnual,
    FiltrosGastosData,
    FiltrosGastosResponse,
    FonteGastosEducacao,
    MunicipioGastosEducacao,
)


class GastosEducacaoService:
    def __init__(self, repository: GastosEducacaoRepository):
        self._repository = repository

    async def consulta_anual(self, co_municipio: int, ano: int) -> ConsultaAnualGastosResponse:
        linhas = await self._repository.find_consulta_anual(co_municipio, ano)
        if not linhas:
            raise NotFoundError('Município inexistente ou fora do recorte do SIE.')

        valores = {
            ContaEducacao(linha['conta']): Decimal(linha['valor_centavos']).scaleb(-2)
            for linha in linhas
            if linha['valor_centavos'] is not None
        }
        ultima_carga = max(
            (linha['data_carga'] for linha in linhas if linha['data_carga'] is not None),
            default=None,
        )
        data = ConsultaAnualGastosData.de_valores(
            municipio=MunicipioGastosEducacao(
                co_municipio=co_municipio, no_municipio=linhas[0]['no_municipio'],
            ),
            filtros=FiltrosConsultaAnual(ano=ano),
            fonte=FonteGastosEducacao(
                data_carga=ultima_carga.astimezone(timezone.utc).date() if ultima_carga else None,
            ),
            estagio='liquidada',
            recorte_contabil='exceto_intraorcamentarias',
            valores=valores,
        )
        return ConsultaAnualGastosResponse(data=data)

    async def filtros(self, co_municipio: int) -> FiltrosGastosResponse:
        linhas = await self._repository.find_exercicios(co_municipio)
        if not linhas:
            raise NotFoundError('Município inexistente ou fora do recorte do SIE.')
        return FiltrosGastosResponse(data=FiltrosGastosData(
            anos=[linha['exercicio'] for linha in linhas if linha['exercicio'] is not None],
        ))
