# Registro de mudanças

## 0.2 (30/12/2026)

Versão preliminar. Todas as frases do corpus têm árvore: das 3.755, 503 estão revistas, 71 em parte e 3.181 são automáticas.
Os exemplos da gramática ficam fora dessa conta.

- Frases anotadas e frases revistas na página inicial, em Estatísticas, em cada texto e, com o detalhe, em Andamento. Em
  Árvores dá para abrir o corpus inteiro e filtrar pelo estado da revisão.
- Todas as unidades, versos e frases levam à sua árvore, e todas as palavras abrem a ficha, também nas unidades repetidas, nas
  que uma frase da treebank cobre em conjunto e nas que ainda estão na grafia de 1618. Só cinco versos em português ficam sem árvore.
- As 756 árvores dos exemplos da gramática no site, em Árvores e nos exemplos do Dicionário, e em Downloads.
- Todas as frases das cartas dos Camarões têm árvore, em `treebank/cartas.conllu`: 47 vêm da treebank e 157 são automáticas, ainda não
  revisadas. No site, todas as palavras das cartas abrem a ficha com a glosa e a análise.
- As seis cartas dos Camarões (1645) inteiras em `corpus/cartas-camaroes/`: 204 frases e 779 linhas na ortografia do livro, com a
  tradução livre e a justalinear de Navarro (2022, CC BY 4.0). A conversão é automática e não foi revisada. O site as mostra em Textos e
  na Busca, e as 64 frases que já estavam na treebank ficam ligadas a elas.
- Dicionário da gramática de Ferraz Gerardi (2023), com 851 verbetes, em `dicionario/verbetes.tsv`: página própria no
  site, com busca e os exemplos do livro, e os mesmos verbetes na ficha que abre ao clicar uma palavra. Os sentidos em
  português são propostas e não foram revisados.
- Os exemplos glosados da gramática de Ferraz Gerardi (2023) em `corpus/gramatica-gerardi/` e em CoNLL-U, em
  `treebank/gramatica.conllu`: 756 sentenças, 2.226 palavras. As árvores vêm da glosa, por programa, e não foram conferidas pelo autor.
- O lote 1 de revisão está completo: o autor conferiu as 50 frases. Da revisão das últimas vêm *maʔenwar* “lembrar-se” com *w* em
  todo o corpus, *São* como nome próprio e o lema `eko` para o nome *teko, reko, seko* na treebank inteira.
- Segunda passada na sintaxe automática dos livros 1 a 6 do catecismo: um programa releu as 2.129 árvores uma a uma e corrigiu
  núcleos, relações e classes. As mudanças estão em `treebank/regras/catecismo-leitura.tsv`, e as árvores lidas trazem
  `syntax = lida`. Continuam automáticas e não foram revisadas.
- `treebank/ud/`: o arquivo do próximo release da UD_Tupinamba-TuDeT, com a treebank na ortografia do livro e as 44 frases já
  revisadas do catecismo e dos poemas, e a lista do que falta registrar ou decidir. O catecismo lido espera a revisão em `not-to-release/`.
- Página de estatísticas no site: palavras por texto, formas e sequências mais frequentes, diversidade lexical, classes,
  relações e traços. A análise feita à mão e a automática são contadas à parte.
- Os 17 poemas em tupi de Anchieta (1.091 versos), na ortografia do livro e sem tradução, em
  `corpus/poemas-anchieta/`, com pré-anotação em `treebank/poemas.conllu` (444 sentenças, 12 delas da treebank). A
  conversão e a anotação são automáticas e não foram revisadas. O site mostra os poemas em Textos, Árvores e Busca.
- Retiradas as traduções para o português das 14 frases dos poemas que já estavam na treebank: são as da edição de
  Navarro (1997).
- Decisões do autor em 30 casos em aberto da treebank. Os outros 109 receberam a proposta das regras, ainda
  não conferida, com `Auto=` na coluna MISC da palavra.
- Retiradas `poemas-0004` e `poemas-0005`, repetições de `poemas-0006` e `poemas-0007`, por decisão do autor.
- As palavras do site abrem ao clicar uma ficha, fixa no lado direito da tela: glosa, página no livro e no dicionário, análise na frase e frases com o mesmo
  lema. As glosas de cerca de 600 lemas estão em `treebank/glossario.tsv`; são propostas e não foram revisadas.

## 0.1 (26/12/2026)

Versão preliminar. A conversão ortográfica do catecismo e quase toda a sua anotação são automáticas e não
foram revisadas.

- Importação do *Catecismo* de Araújo (1618): 2.844 unidades em 151 seções, com identificadores
  estáveis; 35 unidades repetidas na transcrição estão marcadas e fora das contagens.
- Importação da UD_Tupinamba-TuDeT: 581 sentenças, com identificadores novos e a fonte de cada uma
  separada da tradução.
- Correspondência automática entre 205 sentenças da treebank e as unidades do catecismo.
- Conversão automática para a ortografia do livro: toda a treebank e 282 unidades do catecismo.
- Site de consulta: textos, busca, léxico, árvores, andamento e downloads.
- Catecismo inteiro em CoNLL-U (`treebank/catecismo.conllu`, 2.809 sentenças), pré-anotado por regras a
  partir da gramática. É um rascunho: a origem de cada árvore e a confiança de cada palavra estão marcadas.
- Correções mecânicas na treebank, registradas uma a uma em `treebank/mudancas.tsv`, e casos por decidir
  em `treebank/sugestoes.tsv`.
- Conversão automática de mais 2.494 unidades do catecismo para a ortografia do livro, sem revisão.
  O site marca as leituras alternativas e as palavras sem forma documentada, e a busca encontra
  todas as leituras.
- Novo desenho do site, com um sistema visual descrito em `docs/design.html`. A ortografia do livro é
  sempre o texto principal, e a grafia da fonte vem depois, em segundo plano.
- Retiradas as 244 traduções do teatro de Anchieta para o português, vindas da TuDeT: muitas parecem ser da
  edição de Navarro (2006). As traduções para o inglês continuam.
- 260 frases da treebank que só tinham tradução para o inglês receberam uma em português, feita por programa
  e não revisada, com `text_por_status = automatico`. Outras 4 tinham o português no campo do inglês. O site
  mostra só o português.
