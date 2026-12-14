# O solo diz onde sondar? Geoquímica de solo contra a sondagem que veio depois

**A anomalia de solo indica onde o furo vai encontrar ouro?**

**Selo de proveniência:** dados públicos reais do WAMEX (Austrália Ocidental): Katanning South
(Ausgold, relatório A94616) e Glenburgh (Gascoyne Resources, A90291, A93504 e A97099). Nada é
sintético. Projeto pessoal. **Não é** um modelo de prospectividade completo: os atributos são só
do solo, de propósito.

## Resultado
Com 250 furos ligados à malha de solo de Katanning South (55 positivos a 4 m e 0,1 g/t nos
primeiros 60 m), AUC fora da amostra:

| Modelo | Aleatória | Blocos de 500 m | Um prospecto de fora |
|---|---|---|---|
| Logística, só Au | 0,60 | 0,53 | 0,37 |
| Logística, multielementar | 0,73 | 0,57 | 0,45 |
| Random Forest, multielementar | 0,78 | **0,63 (0,55 a 0,70)** | 0,53 |

A validação aleatória infla o resultado: o prospecto e os furos vizinhos vazam para o treino.
Nos 134 furos de aircore de primeira passada, nenhum modelo passa do acaso.

![AUC por modelo e por validação](docs/figuras/e4_auc_por_validacao.png)

O primeiro prospecto, Glenburgh, foi recusado na etapa de rótulos: os furos perto do solo eram de
recurso, com a mineralização a uma mediana de 101 m, e só 2 de 60 davam positivo.

## Leia
| Etapa | Documento |
|---|---|
| Dados de Glenburgh e escolha inicial | [docs/dados.md](docs/dados.md) |
| Glenburgh: composição, anomalia e rótulos | [docs/e1.md](docs/e1.md), [docs/e2.md](docs/e2.md), [docs/e3.md](docs/e3.md) |
| Busca de outro prospecto | [docs/busca-prospecto.md](docs/busca-prospecto.md) |
| Katanning South: dados, composição, anomalia e rótulos | [docs/katanning.md](docs/katanning.md) |
| Modelos e validação | [docs/e4.md](docs/e4.md) |
| Onde o solo apontaria | [docs/e5.md](docs/e5.md) |

O texto completo, em português e inglês, está no
[estudo de caso](https://renanmarinatti.com.br/pt/casos/solo-e-sondagem).

## Como reproduzir
Precisa de [uv](https://docs.astral.sh/uv/). Os arquivos brutos não ficam aqui: o primeiro comando
baixa da fonte e grava o manifesto com os hashes.

```bash
uv run python -m solo.collect           # baixa os relatórios do WAMEX
uv run python -m solo.soil              # Glenburgh, E1
uv run python -m solo.anomaly           # Glenburgh, E2
uv run python -m solo.maps              # Glenburgh, mapas da E2
uv run python -m solo.labels            # Glenburgh, E3
uv run python -m solo.triagem           # busca de outro prospecto
uv run python -m solo.katanning_etapas  # Katanning South, E0 a E3
uv run python -m solo.models            # E4
uv run python -m solo.targets           # E5 e capa
uv run pytest
```

## Organização
| Pasta | Conteúdo |
|---|---|
| `config/` | Fontes (relatórios e arquivos do GeoDocs) |
| `src/solo/` | Código de cada etapa |
| `tests/` | Testes, sem depender dos dados |
| `docs/` | Texto de cada etapa e figuras |

## Fonte e licença
Dados: Ausgold Exploration (relatório WAMEX A94616) e Gascoyne Resources (A90291, A93504 e
A97099), Departamento de Minas da Austrália Ocidental (GeoDocs). Uso pessoal e não comercial,
citando a fonte. O código está sob a licença MIT.
