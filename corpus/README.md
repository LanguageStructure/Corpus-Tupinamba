# Textos

## `catecismo-araujo/`

Antônio de Araújo, *Catecismo na língua brasílica* (1618).

### `units.tsv`

| Coluna | Conteúdo |
|---|---|
| `id` | Identificador estável: `araujo.<seção>.<número>` |
| `section`, `n` | Seção e posição dentro dela |
| `speaker` | `M` mestre, `D` discípulo, `P` pergunta, `R` resposta, `PN` e `SAC` como na transcrição |
| `text_source` | O texto da transcrição, com a marca de falante. Não alterar para converter |
| `text_book` | O texto na ortografia do livro, quando não vem de regra nem da treebank |
| `status` | Estado de `text_book`: `fonte` (vazio), `automatico` ou `revisado` |
| `text_por`, `text_eng` | Traduções |
| `ref` | Dia do mês, no calendário |
| `dup_of` | A unidade de que esta é repetição; repetições ficam fora das contagens |
| `note` | Observação editorial, mostrada no site |
| `source_id`, `source_line` | `sent_id` e linha em `sources/catecismo-araujo/araujoTest.conllu` |

O `sent_id` da transcrição não serve de identificador, porque 25 deles se repetem.

Para revisar uma unidade, preencha `text_book` e mude `status` para `revisado`. Para gravar muitas de
uma vez, use `scripts/import_conversion.py`, que não toca nas já revisadas.

### `sections.tsv`

Título, livro e capítulo de cada seção, e a grafia predominante da transcrição (`spelling`):
`fonologica` no calendário, `mista` no jejum, no domingo e no primeiro capítulo do livro 1, `impressa`
no restante. Os títulos foram tirados dos identificadores da transcrição, em grafia atual, e precisam
ser conferidos com a edição.

### `treebank-links.tsv`

A correspondência entre as sentenças da treebank e as unidades. Uma sentença pode cobrir várias
unidades (`unit_ids`, separadas por espaço). `score` é a semelhança, de 0 a 1. Para confirmar ou
recusar um par, mude `status` de `automatico` para `revisado` ou `rejeitado`: essas linhas são
mantidas quando o alinhamento roda de novo.

### O que falta na transcrição

- Livro 6, cap. 5: o texto do quarto mandamento foi trocado pela repetição do terceiro.
- Não há seções para o livro 4, cap. 6, nem para o livro 7, cap. 6.
- Do livro 1, cap. 2, faltam as últimas falas do diálogo, que a treebank tem.
- Um trecho em latim da instituição do domingo não foi transcrito.

## `poemas-anchieta/`

Os 17 poemas em tupi de José de Anchieta, 1.091 versos, a partir de *Poemas: lírica portuguesa e tupi*
(ed. Eduardo de Almeida Navarro, Martins Fontes, 1997). Estão aqui só os versos, já na ortografia do livro. A grafia da
edição, as traduções e as notas não entram no repositório.

| Arquivo | Conteúdo |
|---|---|
| `verses.tsv` | Um verso por linha, com o identificador `poemas.<poema>.v<verso>` |
| `poems.tsv` | Título, número de versos e páginas de cada poema |
| `treebank-links.tsv` | As sentenças da `tupinamba.conllu` que são trechos dos poemas |

Em `verses.tsv`, `sentence` é a sentença de `treebank/poemas.conllu` a que o verso pertence, `lang` é `por` nos cinco
versos em português do poema 17 (que não têm árvore), `page` é a página da edição e `note` traz as leituras por
conferir. `status` tem os mesmos valores do catecismo. Hoje todos os versos são `automatico`: a passagem para a
ortografia do livro foi feita por programa. Para corrigir um verso, edite `text_book`, mude `status` para `revisado` e
rode `scripts/preannotate.py`.

A coluna `note` também marca as letras que a edição restitui e a glotal acrescentada a uma palavra conhecida (`teʔõ`). No refrão
do poema 8, `ʔara` recebeu a glotal sem nota. As elisões ficaram como no verso.

## `cartas-camaroes/`

As seis cartas em tupi trocadas entre os potiguaras em 1645, inteiras e com tradução, a partir de Eduardo de Almeida Navarro,
“Transcrição e tradução integral anotada das cartas dos índios Camarões, escritas em 1645 em tupi antigo”, *Boletim do Museu
Paraense Emílio Goeldi. Ciências Humanas* 17(3), e20210034, 2022
([doi.org/10.1590/2178-2547-BGOELDI-2021-0034](https://doi.org/10.1590/2178-2547-BGOELDI-2021-0034)). O artigo tem licença
CC BY 4.0, e por isso a transcrição e as traduções dele estão aqui, com o crédito. As notas não foram copiadas.

| Arquivo | Conteúdo |
|---|---|
| `letters.tsv` | Autor, destinatário, data e páginas de cada carta |
| `sentences.tsv` | Uma frase por linha: `text_por` é a tradução livre, e `treebank_ids`, as frases da `tupinamba.conllu` que correspondem a ela |
| `lines.tsv` | Uma linha da edição por linha: `text_source` na grafia da edição, `text_book` na ortografia do livro e `text_lit`, a tradução justalinear |

A edição já é uma transcrição interpretada: marca a glotal e as semivogais, que os manuscritos não escrevem, e por isso a
passagem para a ortografia do livro foi por regra (linhas 70 a 73 de `orthography/rules.tsv`). Tudo está `automatico`. Para
corrigir uma linha, edite `text_book` e mude `status` para `revisado`. A divisão em frases e o par entre cada frase e a
tradução livre foram feitos por programa e leitura, e as duas assinaturas da carta 1 não têm tradução justalinear no artigo.

As frases da treebank (cartas 1 e 5) vêm de outra leitura e não foram mudadas: trazem, por exemplo, *peẽβe* onde a edição tem *peẽme*.
As árvores de todas as frases estão em `treebank/cartas.conllu`; as que não vêm da treebank são automáticas.

## Outros textos

O teatro de Anchieta e os exemplos das gramáticas estão, por ora,
só na [treebank](../treebank/README.md), e o site os lê de lá.

## `gramatica-gerardi/`

Os exemplos glosados de Fabrício Ferraz Gerardi, *A Role and Reference Grammar description of Tupinambá* (2023).
`examples.tsv` tem um exemplo por linha: 756, com 2.226 palavras.

| Coluna | Conteúdo |
|---|---|
| `id`, `page` | Número do exemplo e página do livro |
| `text` | O texto, na ortografia do livro, sem acento gráfico |
| `seg`, `gloss` | A segmentação e a glosa, palavra por palavra e morfema por morfema |
| `trans`, `ref` | A tradução do livro para o inglês e a fonte que ele cita |
| `also` | Outros exemplos com o mesmo texto, que não se repetem aqui |
| `fixed` | `yes` se a segmentação ou a glosa foi acertada para ter o mesmo número de morfemas e de palavras que o texto |

Ficaram de fora os exemplos de outras línguas, os agramaticais e os que o livro dá como não atestados. As árvores estão em
`treebank/gramatica.conllu`.
