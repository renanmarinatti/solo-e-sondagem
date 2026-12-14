# Katanning South: E0 a E3

Reproduzir: `uv run python -m solo.collect` e depois `uv run python -m solo.katanning_etapas`.
Dados de Ausgold Exploration, relatório WAMEX A94616 (julho de 2011 a junho de 2012). Por que
este prospecto substituiu Glenburgh: `docs/busca-prospecto.md`.

![Lukin: Au do solo, anomalias e AC](figuras/katanning_lukin.png)

## E0 — Dados
- **Coordenadas:** GDA94, MGA zona 50 (EPSG:28350), como dizem os cabeçalhos. O centro do solo
  cai a 117,94° E e 33,58° S, a leste de Katanning. Nos furos vale `BEST_EAST`/`BEST_NORTH`;
  `AMG_E`/`AMG_N` são de uma grade local (diferença de 564 km e 6.270 km).
- **Solo em duas campanhas no mesmo arquivo**, distinguidas só pela grafia do tipo:
  - **A** (`SOIL`): 5.334 amostras, 50 m na linha e cerca de 190 m entre linhas (medido em Lukin, azimute de 64°), de junho de 2011
    a abril de 2012, numa área de 17,5 × 19 km. É a usada daqui em diante.
  - **B** (`Soil`): 5.188 amostras a cerca de 97 m, regional (67 × 89 km). Só 32 amostras ficam a
    até 50 m da A. Fica para o mapa da E5.
  - 40 amostras da A trazem data de 1900, erro de digitação.
- **O solo é lixiviação iônica** (ALS ME-MS23, "Controlled Ionic Leach with ICP-MS finish"): mede
  a fração móvel do metal, fracamente presa às superfícies dos grãos, não o teor total. Os
  valores são baixos (Au mediano de 0,22 ppb) e a soma das partes não tem sentido físico.
- **Cabeçalho fora do padrão:** o elemento vem na linha H1001, a unidade na H1003 e o limite na
  H1004. Valor negativo é abaixo do limite. Leitor próprio em `solo/katanning.py`, com teste.
- **Furos:** 1.356 (1.044 AC, 299 RC, 13 DD), em 10 prospectos. Todos com análise de Au.
  Métodos: RC e DD por ensaio a fogo; AC por um método `AUEX` que o cabeçalho só descreve como
  "LMA Code". É um método diferente por tipo de furo, e o texto do case precisa dizer.

## E1 — Composição
19 partes com até 15% abaixo do limite na campanha A: Au, Ag, As, Hg, Cu, Pb, Zn, Ni, Co, Cr, Mo,
Cd, Fe, Mn, Ca, Mg, Ba, Ce, Th. Abaixo do limite vira 0,65 × limite. Bi, Sb, Te, Tl, Re, Ta e Pt
ficaram fora (76% a 100% abaixo do limite); W, com 25%, também. 5.327 amostras têm as 19 partes.

| Par com Au | var(log(Au/x)) | Correlação, log bruto | Correlação, CLR |
|---|---|---|---|
| **Ag** | **2,35** (a menor) | 0,47 | 0,41 |
| Mg | 2,76 | 0,38 | 0,36 |
| Ca | 2,88 | 0,22 | 0,16 |
| Hg | 2,91 | 0,21 | 0,13 |
| As | 3,47 | 0,01 | −0,15 |
| Cr | 5,52 (a maior) | −0,16 | −0,34 |

- **O par do Au aqui é a Ag, não o As.** Em Glenburgh (digestão por água-régia) era o As. Na
  lixiviação iônica, Au e Ag móveis andam juntos; o As quase não acompanha.
- **Na CLR, a correlação não colapsa para negativa como em Glenburgh.** Lá, a variância do log
  do Au (1,81) era 13 a 60 vezes a das outras partes (0,03 a 0,14) e dominava a média
  geométrica. Aqui, com lixiviação iônica, todas as partes variam muito (0,32 a 1,80), e o Au
  (2,99) só 2 a 9 vezes mais. A matriz de variação continua sendo a medida coerente.
- **Mg e Ca perto do Au** sugerem controle de carbonato ou de regolito no que a lixiviação
  extrai. Hipótese, não testada.

## E2 — Fundo e anomalia
- **Limiar único.** O regolito dos furos (código do intervalo de 0 m, a até 50 m) só alcança 153
  das 5.327 amostras (3%), e os códigos (`lt`, `cy`, `nd`, `lk`, `qt`…) não foram decifrados: a
  tabela está no PDF do relatório, não baixado. Serve para descrever, não para separar limiares.
- **Au:** mediana de 0,22 ppb; limiar robusto de 6,6 ppb (mediana + 2 MAD no log) contra 8,0 ppb
  do clássico. **198 amostras anômalas** (3,7%) com o robusto, 165 com o clássico.
- **Pathfinder: balanço ILR da Ag contra as outras 17 partes, sem o Au.** 374 amostras
  anômalas; **82 são anômalas em Au e Ag ao mesmo tempo** (41% das de Au). Em Glenburgh, Au e As
  coincidiam em 1 amostra. Aqui o pathfinder acompanha o Au na escala da amostra.

## E3 — Rótulos
Mesmo método de Glenburgh (`solo/labels.py`): intervalo de 1 m vale sobre o compósito, sem
diluição interna, primeiros 60 m. **Rótulo principal: 4 m a 0,1 g/t**, a anomalia de AC, que é a
pergunta que o solo pode responder; 4 m a 0,5 g/t ao lado. Furo ligado à amostra de solo da
campanha A mais próxima, até 50 m.

- **1.353 furos com análise, 183 positivos (14%).**
- **250 furos a até 50 m do solo, 55 positivos:**

| Tipo | Prospecto | Furos | 4 m a 0,1 g/t | 4 m a 0,5 g/t |
|---|---|---|---|---|
| AC | Lukin | 128 | 16 | 0 |
| AC | Fraser | 6 | 1 | 0 |
| RC | Jinkas | 62 | 9 | 1 |
| RC | Lonetree | 24 | 14 | 1 |
| RC | Fraser | 19 | 14 | 2 |
| RC | Dingo | 9 | 1 | 1 |
| DD | Jinkas e Olympia | 2 | 0 | 0 |

- **Ordem das coisas:** em 96% dos AC, o solo foi coletado antes do furo; nos RC, em 55%.
- **Viés de seleção, menor que em Glenburgh:** o Au do solo perto dos furos tem mediana de 0,9 ppb
  contra 0,22 ppb na malha toda. Mas em Lukin o AC segue uma malha regular sobre a área do solo,
  não só os pontos anômalos (figura acima).
- **Solo anômalo contra furo positivo:**
  - Todos os 250: 13 de 36 com solo anômalo são positivos (36%), contra 42 de 214 com solo
    normal (20%).
  - Só AC: 2 de 12 (17%) contra 15 de 122 (12%). Fraco.
  - Só RC: 11 de 24 (46%) contra 27 de 90 (30%).
- **Solo contra topo do furo (0 a 4 m):** correlação de postos de 0,39, contra 0,22 em Glenburgh.

**Para a E4:** 250 furos e 55 positivos dão para ajustar e validar um modelo simples. Os
prospectos são os blocos naturais da validação espacial, mas o AC está quase todo num só
(Lukin), e o RC, em outros. Separar por prospecto mistura tipo de furo e método de Au; a E4
precisa tratar isso de frente (por exemplo, validar dentro de Lukin por blocos de linhas).
