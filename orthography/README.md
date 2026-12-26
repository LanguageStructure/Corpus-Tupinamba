# Ortografia

O corpus segue a ortografia de Gerardi, *A Role and Reference Grammar Description of Tupinambá* (2023,
[doi.org/10.15496/publikation-83610](https://doi.org/10.15496/publikation-83610)).

`rules.tsv` lista cada regra de conversão com um exemplo e a página do livro. O código está em
`scripts/tupi_ortho.py`, e `scripts/book_text.py` o aplica quando o site é gerado.

## De onde vem o texto convertido

| Texto | Origem | Estado |
|---|---|---|
| Treebank | Regras 30 a 44 | `automatico` |
| Catecismo, unidade com sentença correspondente na treebank | A sentença da treebank | `automatico` |
| Catecismo, calendário | Regras 40 a 44 | `automatico` |
| Catecismo, amostra de 22 unidades | Consulta caso a caso | `automatico` |
| Catecismo, o restante | Nenhuma: grafia de 1618 | `fonte` |

O impresso de 1618 não escreve a oclusiva glotal. Por isso não há regra que o converta: cada palavra
depende de uma forma já documentada.

## Decisões em aberto

As regras adotam por enquanto a primeira opção de cada par:

- sem acento de intensidade, ou com ele nos casos em que o livro o marca;
- `oj-` ou `oi-` antes de consoante;
- `ae` 'próprio' distinto de `aʔe` 'esse', ou uma só forma;
- `jaβa` ou `ʔiaβa`.
