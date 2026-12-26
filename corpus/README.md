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

## Outros textos

O teatro e os poemas de Anchieta, as cartas dos Camarões e os exemplos das gramáticas estão, por ora,
só na [treebank](../treebank/README.md), e o site os lê de lá.
