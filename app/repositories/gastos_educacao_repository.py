import asyncio

from sqlalchemy import BigInteger, Column, DateTime, Integer, MetaData, String, Table, and_, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.acessibilidade import dim_municipio


gasto_educacao_dca = Table(
    'gasto_educacao_dca', MetaData(schema='silver'),
    Column('co_municipio', Integer),
    Column('exercicio', Integer),
    Column('conta', String),
    Column('valor_centavos', BigInteger),
    Column('data_carga', DateTime(timezone=True)),
)


class GastosEducacaoRepository:
    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession], semaphore: asyncio.Semaphore):
        self._sessionmaker = sessionmaker
        self._semaphore = semaphore

    async def _consultar(self, stmt):
        async with self._semaphore, self._sessionmaker() as session:
            result = await session.execute(stmt)
            return result.mappings().all()

    async def find_consulta_anual(self, co_municipio: int, ano: int):
        m, g = dim_municipio.c, gasto_educacao_dca.c
        origem = dim_municipio.outerjoin(
            gasto_educacao_dca,
            and_(g.co_municipio == m.co_municipio, g.exercicio == ano),
        )
        stmt = select(m.no_municipio, g.conta, g.valor_centavos, g.data_carga)
        return await self._consultar(stmt.select_from(origem).where(m.co_municipio == co_municipio))

    async def find_exercicios(self, co_municipio: int):
        m, g = dim_municipio.c, gasto_educacao_dca.c
        origem = dim_municipio.outerjoin(
            gasto_educacao_dca,
            and_(g.co_municipio == m.co_municipio, g.valor_centavos.is_not(None)),
        )
        stmt = select(g.exercicio).select_from(origem).where(m.co_municipio == co_municipio)
        return await self._consultar(stmt.distinct().order_by(g.exercicio))
