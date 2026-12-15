# #99 — Contrato preliminar da consulta anual de gastos com Educação

Contrato implementado para a [história #97](https://tree.taiga.io/project/rebecamendonca-sie-v2/us/97), [Frontend #100](https://tree.taiga.io/project/rebecamendonca-sie-v2/task/100), [QA #101](https://tree.taiga.io/project/rebecamendonca-sie-v2/task/101) e [série temporal #104](https://tree.taiga.io/project/rebecamendonca-sie-v2/task/104). O envelope, o filtro municipal por código IBGE e a separação entre ausência e falha seguem a [BE16](../distorcao-idade-serie/BE16_API_VISAO_GERAL.md). A metodologia segue a decisão provisória da Sprint 7 registrada na [#34 do Taiga](https://tree.taiga.io/project/rebecamendonca-sie-v2/us/34).

## Consulta anual

`GET /gastos-educacao/municipios/{co_municipio}?ano={ano}`

- `co_municipio` é o código IBGE de sete dígitos. O frontend reutiliza o seletor municipal.
- `ano` é o exercício obrigatório, com quatro dígitos. A cobertura depende da carga validada da [#50](https://tree.taiga.io/project/rebecamendonca-sie-v2/task/50).
- O seletor de exercícios usa `GET /gastos-educacao/filtros?co_municipio={co_municipio}`, com `descricao: "filtros_gastos_educacao"` e `data.anos` em ordem crescente. Um exercício entra no catálogo quando pelo menos uma das quatro contas tem valor declarado, inclusive zero. Para um município conhecido sem valores declarados em nenhum exercício, a lista é vazia.

### Exemplo sintético para Frontend e QA

`GET /gastos-educacao/municipios/1500107?ano=2024`

Os valores, a data de carga e o recorte abaixo são ilustrativos. O estágio `liquidada` segue a decisão provisória. A validação formal permanece na [#51](https://tree.taiga.io/project/rebecamendonca-sie-v2/task/51).

```json
{
  "descricao": "consulta_anual_gastos_educacao",
  "data": {
    "municipio": {"co_municipio": 1500107, "no_municipio": "Abaetetuba"},
    "filtros": {"ano": 2024},
    "fonte": {"nome": "DCA/Siconfi", "anexo": "I-E", "data_carga": "2026-12-07"},
    "estagio": "liquidada",
    "recorte_contabil": "recorte_sintetico",
    "unidade": "BRL",
    "total_educacao": {"conta": "12", "valor": "1000.00", "estado": "disponivel"},
    "subfuncoes": [
      {"conta": "12.361", "valor": "400.00", "estado": "disponivel", "participacao_percentual": 40},
      {"conta": "12.362", "valor": "0.00", "estado": "disponivel", "participacao_percentual": 0},
      {"conta": "12.364", "valor": null, "estado": "sem_informacao", "participacao_percentual": null}
    ]
  }
}
```

| Conta | Classificação |
| --- | --- |
| `12` | Educação, total oficial da função |
| `12.361` | Ensino Fundamental |
| `12.362` | Ensino Médio |
| `12.364` | Ensino Superior |

A resposta traz as três subfunções nessa ordem, inclusive quando houver ausência. `valor` é uma string decimal em reais nominais com duas casas, ou `null`. A string preserva os centavos no transporte. O frontend formata a moeda para exibição. `fonte.data_carga` é a data UTC registrada pela carga daquele recorte em formato `AAAA-MM-DD`, ou `null` quando esse metadado estiver indisponível.

### Participação e disponibilidade

Para cada subfunção, `participacao_percentual` é um número JSON calculado como `100 × valor / total oficial da função 12`. O cálculo usa valores decimais do mesmo município, exercício, estágio e recorte contábil. A proposta arredonda somente o percentual, a duas casas decimais, com empates arredondados para longe de zero. O saldo da função pode incluir outras subfunções, por isso os percentuais exibidos podem somar menos de 100%.

| Situação | Valor e estado da conta | Participação da subfunção |
| --- | --- | --- |
| Valor disponível e total positivo | Valor em reais e `disponivel` | Percentual calculado |
| Zero declarado e total positivo | `"0.00"` e `disponivel` | `0` |
| Subfunção sem valor | `null` e `sem_informacao` | `null` |
| Subfunção disponível e total ausente, zero ou negativo | Valor da subfunção e `disponivel` | `null` |

### Recortes vazios e erros

| HTTP | Comportamento |
| --- | --- |
| 200 | Consulta bem-sucedida. Para município conhecido e exercício válido sem dados no recorte, os quatro valores são `null` com estado `sem_informacao`. |
| 404 | Município desconhecido ou fora do recorte do SIE, com `code: "not_found"`. |
| 422 | Parâmetro obrigatório ausente ou inválido, com o `detail` padrão do FastAPI. |
| 503 | Falha de conexão ou consulta ao warehouse, com `code: "warehouse_unavailable"`. |
| 500 | Falha inesperada, com `code: "internal_error"`. |

Erros da aplicação usam o envelope `{"code": "...", "message": "..."}`. Se a consulta falhar, a interface exibe o erro e retira os valores da seleção anterior.

## Integração com a carga e validação metodológica

- O repositório consulta `silver.gasto_educacao_dca` e `gold.dim_municipio`. A conta da API precisa de permissão de leitura nesses objetos e de acesso aos esquemas. A preparação da tabela e a carga seguem o [PR de Dados #34](https://github.com/rbecamend/labes-api/pull/34).
- O serviço converte o valor em centavos diretamente para Decimal. A data retornada é o dia UTC da última gravação da carga no recorte consultado.
- A **#51** permanece pendente da confirmação formal do estágio da despesa e do tratamento das despesas intraorçamentárias. A série da #104 usará a mesma base e os exercícios auditados na [#103](https://tree.taiga.io/project/rebecamendonca-sie-v2/task/103).

## Conciliação com amostras de 2024

Os testes reproduzem a amostra de Mocajuba indicada na [#34](https://tree.taiga.io/project/rebecamendonca-sie-v2/us/34) e a ausência de Ensino Superior em Belém. Os valores foram conferidos na coluna **Despesas Liquidadas** do Anexo I-E da DCA. [Mocajuba (IBGE 1504604)](https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2024&id_ente=1504604&no_anexo=DCA-Anexo+I-E) · [Belém (IBGE 1501402)](https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio=2024&id_ente=1501402&no_anexo=DCA-Anexo+I-E)

| Conta | Mocajuba — valor e participação | Belém — valor e participação |
| --- | --- | --- |
| 12 — Educação | R$ 81.320.923,06 | R$ 862.847.902,51 |
| 12.361 — Ensino Fundamental | R$ 68.799.916,83 (84,60%) | R$ 506.757.144,27 (58,73%) |
| 12.362 — Ensino Médio | R$ 1.311.732,56 (1,61%) | R$ 1.991.762,94 (0,23%) |
| 12.364 — Ensino Superior | R$ 82.715,35 (0,10%) | Sem informação |

Em Belém, a ausência da conta `12.364` resulta em `valor: null`, `estado: "sem_informacao"` e `participacao_percentual: null`. A resposta preserva as demais contas e seus valores.

Os testes automatizados exercitam o modelo com valores fixos, os cenários sintéticos e as rotas HTTP. Execute `uv run pytest tests/schemas/test_gastos_educacao.py tests/routes/test_gastos_educacao.py -q`.

Para repetir a verificação integrada, use a carga da #50 em um PostgreSQL de teste que contenha os dois municípios em `gold.dim_municipio`. Execute `python dados/gastos_educacao/carregar.py --env-file .env --ano 2024 --municipio 1504604 --municipio 1501402` na branch de Dados. Suba o `main:app` com acesso de leitura ao mesmo banco e consulte `/gastos-educacao/municipios/1504604?ano=2024` e `/gastos-educacao/municipios/1501402?ano=2024`. Compare com a tabela acima e confira o campo `fonte.data_carga` com a data gravada pelo carregador.
