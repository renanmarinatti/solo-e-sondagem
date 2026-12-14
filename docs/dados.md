# Dados: proveniência e inventário (E0)

**Selo:** dados públicos reais. Nada é sintético.

## Fonte
Relatórios WAMEX do Departamento de Minas da Austrália Ocidental, baixados pela API do GeoDocs
em 14/12/2026 (`uv run python -m solo.collect`). Só os arquivos digitais de geoquímica de
superfície e de sondagem; hash, tamanho e data em `data/raw/manifesto.csv`.

| Relatório | Projeto | Período | Arquivos |
|---|---|---|---|
| A90291 | Glenburgh, Gascoyne Resources (E09/1325) | 2010–2011 | geoquímica e sondagem |
| A93504 | Glenburgh | 2011–2012 | geoquímica e sondagem |
| A97099 | Glenburgh | 2012–2013 | geoquímica e sondagem |
| A97164 | Andy Well, Doray Minerals (E51/1217, M51/870) | 2012–2013 | geoquímica e sondagem |

## Escolha: Glenburgh
Conferido nos dados, não no texto dos relatórios.

**Glenburgh tem o que o case pede:**
- **Solo de 2012:** 600 amostras, vizinho mais próximo a 10 m, numa área de cerca de 1,0 × 0,5 km.
  Au por água-régia (ppb); As, Co, Cu, Ni, Pb e Zn por ICP-MS (`MAR02/MS`); Cr, Fe e Mn por
  ICP-OES (`MAR02OES`); e Ag, sem método declarado.
  No arquivo de 2012 (solo e trado juntos, 1.166 valores de Au), nenhum abaixo do limite;
  mediana de 11 ppb e máximo de 1.760 ppb.
- **Solo de 2013:** 2.899 amostras, também a 10 m, numa área de cerca de 7,5 × 3,5 km, só com
  Au (4% abaixo do limite, mediana de 11 ppb). Quase sem furo por perto: serve para o mapa de
  "onde o solo mandaria sondar".
- **Trado e vácuo:** 624 + 310 amostras em 2011 e 566 em 2012, a 25 m, com Au e um conjunto
  menor de elementos.
- **Sondagem:** 1.156 furos únicos de 2010 a 2012 (458 AC, 335 RAB, 324 RC e 39 diamantados),
  com teores de Au por intervalo, litologia e desvios. 168 furos ficam a até 50 m de uma
  amostra do arquivo de 2012 (78 RC, 36 AC, 36 RAB e 18 DD), **mas essa conta junta solo, trado
  e rocha.** Corrigido na E3: só do solo, são 73 furos a até 50 m (55 RC e 18 DD), e nenhum AC
  ou RAB; os furos rasos ficam perto do trado.

**Andy Well não serve para este case:**
- O solo são 209 pontos em 6 linhas, cada um analisado em três frações granulométricas
  (orientação de método, não malha de prospecção).
- Au abaixo do limite em 65% das amostras, máximo de 9 ppb.
- Os furos ficam a uma mediana de 607 m do solo; só 7 a até 50 m.

O que Andy Well tem de bom: 50 elementos por ICP, inclusive As, Sb, Bi, Te e W, e o teste de
frações. Fica registrado como possível nota técnica, fora deste case.

## O que já se sabe sobre Glenburgh
- **Zona UTM:** os cabeçalhos de 2011 e 2012 dizem zona 54, mas as coordenadas caem na mesma
  faixa das de 2013, que dizem zona 50, e Glenburgh fica a cerca de 116° E (zona 50). A base usa
  GDA94 / MGA zona 50 (EPSG:28350) para tudo. É inferência forte, a conferir num mapa na E1.
- **Malha girada:** as linhas não seguem o norte da MGA (quase todo x e y é único). O espaçamento
  entre linhas e a direção sai na E1, por rotação.
- **Dois métodos para o mesmo elemento:** em 2012, As, Co, Cu, Ni, Pb e Zn vêm por ICP-MS em 600
  amostras e por ICP-OES em 45. Não se misturam sem nivelar.
- **Subcomposição curta:** 11 elementos no solo de 2012, sem Sb, Bi, Te nem W. A CLR vale para
  essa subcomposição, e o texto do case precisa dizer isso.
- **Cronologia:** parte dos furos perto do solo de 2012 é de 2010 e 2011, antes ou durante a
  amostragem. A pergunta "o solo previa a sondagem" vale como teste do método, não como
  reconstrução da ordem das decisões.

## Uso e citação
Uso pessoal e não comercial, em projeto de portfólio, citando a fonte. Os termos de `wa.gov.au`
permitem uso pessoal ou não comercial com citação. O repositório não redistribui os arquivos
brutos: eles são baixados da fonte pelo script de coleta.

Fonte a citar: Gascoyne Resources Ltd, relatórios WAMEX A90291, A93504 e A97099, Departamento de
Minas da Austrália Ocidental (GeoDocs).
