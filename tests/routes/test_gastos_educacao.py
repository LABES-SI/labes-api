from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import OperationalError

from app.core.dependencies import get_gastos_educacao_service
from app.repositories.gastos_educacao_repository import GastosEducacaoRepository
from app.services.gastos_educacao_service import GastosEducacaoService
from main import app


@pytest.fixture
async def api_gastos(monkeypatch):
    repository = AsyncMock(spec=GastosEducacaoRepository)
    monkeypatch.setitem(app.dependency_overrides, get_gastos_educacao_service,
                        lambda: GastosEducacaoService(repository))
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://testserver') as client:
        yield client, repository


async def test_consulta_converte_centavos_e_preserva_zero_e_data_carga(api_gastos):
    client, repository = api_gastos
    carga = datetime(2026, 12, 15, 1, tzinfo=timezone.utc)
    repository.find_consulta_anual.return_value = [
        dict(no_municipio='Belém', conta='12', valor_centavos=100000, data_carga=carga),
        dict(no_municipio='Belém', conta='12.362', valor_centavos=0, data_carga=carga),
    ]
    response = await client.get('/gastos-educacao/municipios/1501402', params={'ano': 2024})

    assert response.status_code == 200
    repository.find_consulta_anual.assert_awaited_once_with(1501402, 2024)
    data = response.json()['data']
    assert data['total_educacao']['valor'] == '1000.00'
    assert data['fonte']['data_carga'] == '2026-12-15'
    assert data['subfuncoes'][1]['valor'] == '0.00'
    assert data['subfuncoes'][1]['participacao_percentual'] == 0
    assert data['subfuncoes'][2]['estado'] == 'sem_informacao'


async def test_consulta_diferencia_recorte_vazio_municipio_desconhecido_e_falha(api_gastos):
    client, repository = api_gastos
    path = '/gastos-educacao/municipios/1501402?ano=2024'
    repository.find_consulta_anual.return_value = [
        dict(no_municipio='Belém', conta=None, valor_centavos=None, data_carga=None),
    ]
    response = await client.get(path)
    assert response.status_code == 200
    data = response.json()['data']
    assert data['total_educacao']['estado'] == 'sem_informacao'
    assert all(sub['estado'] == 'sem_informacao' for sub in data['subfuncoes'])
    assert data['fonte']['data_carga'] is None

    repository.find_consulta_anual.return_value = []
    response = await client.get(path)
    assert response.status_code == 404
    assert response.json()['code'] == 'not_found'

    repository.find_consulta_anual.side_effect = OperationalError(None, None, OSError())
    response = await client.get(path)
    assert response.status_code == 503
    assert response.json()['code'] == 'warehouse_unavailable'


async def test_consulta_exige_exercicio(api_gastos):
    client, repository = api_gastos
    response = await client.get('/gastos-educacao/municipios/1501402')
    assert response.status_code == 422
    repository.find_consulta_anual.assert_not_awaited()


@pytest.mark.parametrize('linhas,anos', [
    ([{'exercicio': 2022}, {'exercicio': 2024}], [2022, 2024]),
    ([{'exercicio': None}], []),
])
async def test_filtros_de_exercicios(api_gastos, linhas, anos):
    client, repository = api_gastos
    repository.find_exercicios.return_value = linhas
    response = await client.get('/gastos-educacao/filtros', params={'co_municipio': 1501402})

    assert response.status_code == 200
    assert response.json() == {'descricao': 'filtros_gastos_educacao', 'data': {'anos': anos}}
    repository.find_exercicios.assert_awaited_once_with(1501402)
