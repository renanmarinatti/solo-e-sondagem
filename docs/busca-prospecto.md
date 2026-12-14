# Busca de outro prospecto (depois da E3)

A E3 mostrou que, em Glenburgh, os furos perto da malha de solo são RC e diamantados de recurso:
60 furos e 2 positivos, sem campanha de AC de primeira passada sobre o solo. Antes de desistir de
um modelo, procurou-se outro prospecto com o mesmo desenho e AC em cima do solo.

## Como
1. **Busca no WAMEX** (14/12/2026): os 20.022 relatórios com a palavra-chave *Soil sampling*,
   filtrados para *Aircore drilling* e ouro, de 2009 a 2022. Ficaram 866.
2. **Arquivos digitais pela API do GeoDocs**, sem baixar: 507 têm um pacote de geoquímica de
   superfície e um de sondagem.
3. **Quatro candidatos baixados, com o ok de Renan** (25 MB, hash em `data/raw/manifesto.csv`),
   escolhidos por ter pacotes de tamanho parecido, o que sugere malha de solo e sondagem do
   mesmo porte.
4. **Triagem** (`uv run python -m solo.triagem`): furos a até 50 m de uma amostra de solo, e
   quantos dão positivo com o rótulo da E3.

## Resultado

| Prospecto | Solo | Furos a até 50 m | Positivos: 4 m a 0,1 g/t (até 60 m) | 4 m a 0,5 g/t |
|---|---|---|---|---|
| Glenburgh (A93504) | 600 a 10 m, 11 elementos | 73 (RC e DD) | 18 de 60 (a até 25 m) | 2 |
| **Katanning South** (A94616) | 5.334 a 50 m, cerca de 60 elementos | **250 (134 AC, 114 RC, 2 DD)** | **55 (17 AC, 38 RC)** | 5 |
| Hawks Nest (A118435) | 2.234 a 25 m, Au e 11 elementos (Sb, Bi, Te, W) | 194, só 94 com análise | 28 | 5 |
| Tropicana Grupo 1 (A84617) | 2.367 a 50 m | 34 | — | — |
| Pinjin North (A109700) | 32 amostras | — | — | — |

**Katanning South fica.** É o único com AC de primeira passada sobre a malha de solo, todos os
250 furos com análise, e solo multielementar. Os furos se dividem em prospectos (Lukin, Jinkas,
Fraser, Lonetree), que dão blocos naturais para a validação espacial.

## O que já se sabe de Katanning South
- **Solo:** duas populações no mesmo arquivo, `SOIL` (5.334, passo de cerca de 50 m, 2011 e
  2012) e `Soil` (5.188, passo de cerca de 97 m, 2012). Au abaixo do limite em 6% e 9%; As em
  11% e 13%; Bi, Sb, Te, Tl e Re quase todos abaixo do limite, fora da composição.
- **Cabeçalho desalinhado:** o nome do elemento vem na linha de unidade, e a unidade na de
  método. O leitor precisa de um ajuste para este arquivo.
- **Au na sondagem:** o AC vem numa coluna própria (`Au_AUEX_ppb`); o RC, por ensaio a fogo.
  Métodos diferentes por tipo de furo, a declarar no rótulo.
- **A conferir na E0 nova:** zona UTM, datas do solo contra as do AC, e se o AC foi posto sobre
  anomalias de solo (viés de seleção, como em Glenburgh).

Glenburgh fica no repositório como o primeiro prospecto, recusado na E3, e o motivo entra no
texto do case.
