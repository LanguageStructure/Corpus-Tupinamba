# Treebank

`tupinamba.conllu` parte da [UD_Tupinamba-TuDeT](https://github.com/UniversalDependencies/UD_Tupinamba-TuDeT)
(581 sentenças, 4.508 palavras) e é o arquivo em que a anotação continua. A importação não mudou
formas, lemas, traços nem dependências; só reorganizou os comentários.

| Comentário | Conteúdo |
|---|---|
| `sent_id` | Identificador novo: `<fonte>-<número>` |
| `tudet_id` | O `sent_id` original |
| `text`, `text_por`, `text_eng` | Texto e traduções |
| `source`, `source_ref` | Fonte e lugar nela, que antes estavam dentro da tradução |
| `source_inferred` | `yes` se a fonte não estava indicada e foi suposta igual à da sentença anterior |
| `status` | `fonte`: formas na grafia da TuDeT. Mude para `revisado` ao passá-las à ortografia do livro |
| `note` | Notas do anotador que estavam dentro da tradução |

Enquanto `status` for `fonte`, o site e `docs/downloads/tupinamba.conllu` mostram as formas e os lemas
convertidos por regra. As outras intervenções da importação, como traduções em campo trocado, estão em
[`validation/import_log.tsv`](../validation/import_log.tsv).

## A corrigir

[`validation/issues.tsv`](../validation/issues.tsv) traz uma linha por caso. Os principais grupos:

- palavras sem lema ou sem XPOS;
- XPOS com dois nomes para a mesma classe (`pro` e `pron`, `pcl` e `prcl`) ou incoerente com o UPOS;
- pronomes e determinantes sem `PronType`;
- traduções que faltam em uma das línguas.
