# Preparação para o próximo release do UD

`tpn_tudet-ud-test.conllu` é o arquivo que substituirá o da
[UD_Tupinamba-TuDeT](https://github.com/UniversalDependencies/UD_Tupinamba-TuDeT). `scripts/ud_release.py` o gera a partir da
treebank do corpus: **não o edite aqui**. Nada foi enviado ao repositório do UD.

O v2.20 está marcado para 15 de maio de 2027, com os dados congelados em 1º de maio
([calendário](https://universaldependencies.org/download.html)).

## O que o arquivo traz

622 sentenças e 4.894 palavras, na ortografia do livro:

- as 579 sentenças da treebank anotada à mão;
- as 43 já revisadas pelo autor no catecismo (36) e nos poemas (7), que são novas no UD.

O validador oficial (`udtools` 0.2.9) aprova o arquivo. Restam 119 avisos, todos de determinantes sem `PronType`.

## O catecismo lido

O autor quer no release também as árvores automáticas dos livros 1 a 6. O UD não as aceita como estão: classe e relação
[não podem ser só automáticas](https://universaldependencies.org/contributing/repository_files.html). Conta como manual a árvore
automática que uma pessoa conferiu.

Por isso elas esperam em `not-to-release/catecismo-automatico.conllu`, já no formato do UD: 2.088 das 2.129. Ficaram fora 41 que
repetem um pedaço de uma frase da treebank. `not-to-release/` é a pasta que o UD reserva ao que não vai no release. Quando uma
sentença passa a `revisado` em `treebank/catecismo.conllu`, `python scripts/ud_release.py` a leva para o arquivo do release.

Até 20 mil palavras, o UD pede que tudo fique no arquivo `test`. Acima disso o arquivo terá de ser dividido em treino e teste.

## O que muda em relação ao que está no UD

- As formas e os lemas passam da grafia da TuDeT à ortografia do livro.
- `sent_id` continua o mesmo nas sentenças antigas; `corpus_id` traz o identificador deste corpus.
- Saem `poemas-0004` e `poemas-0005`, que repetiam outras duas sentenças.
- Saem as traduções para o português do teatro (244) e dos poemas (14), que parecem vir das edições de Navarro. As 260 feitas por
  programa trazem `text_por_status = automatico`.
- A pontuação fica junto da palavra, com `SpaceAfter=No`. As glosas soltas da coluna MISC passam a `Gloss=`.
- As correções uma a uma estão em `../mudancas.tsv`.

## O que falta registrar no UD

Os traços se registram na [página de traços do tupinambá](https://quest.ms.mff.cuni.cz/udvalidator/cgi-bin/unidep/langspec/specify_feature.pl?lcode=tpn).
Depois do registro, acrescente a linha em `../regras/tracos_ud.tsv` e rode `python scripts/ud_release.py`: o traço volta ao arquivo.

| Traço | Classe | Para quê |
|---|---|---|
| `PronType=Dem`, `Ind`, `Tot` | DET | Resolve os 119 avisos (*ko*, *aʔe*, *ajpo*, *iko*…). Hoje só está registrado para PRON. Depois do registro falta ainda escrevê-lo em cada determinante, por regra |
| `Intens=Yes` | DET | *opakatu* “todo”, 1 sentença |
| `Priv=Yes` | ADV | *eʔɨmeβe* “antes de” depois de nome, 1 sentença |
| `Typo=Yes` | todas | As palavras partidas na transcrição do catecismo: 947 nas sentenças que esperam revisão |

`Deixis` e `Voice=Antip` também não estão registrados. As regras os conhecem, mas nenhuma sentença deste arquivo os usa.

## O que falta conferir ou decidir

- As sentenças do catecismo que entram, conforme forem revisadas.
- 107 valores de lema, classe ou XPOS com `Auto=` em MISC foram propostos por programa e não foram conferidos.
- O README do repositório do UD: a ortografia nova, as fontes, a referência ao livro (ainda dada como “Forthcoming”), o
  registro de mudanças do v2.20 e o gênero, que está como `nonfiction news` embora haja
  poesia, teatro, cartas e exemplos de gramática (no UD, `poetry`, `drama`, `mail` e `grammar`).
