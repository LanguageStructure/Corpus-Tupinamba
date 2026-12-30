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
| Catecismo, 2.494 unidades na grafia de 1618 | Cada palavra trocada por uma forma documentada | `automatico` |
| Poemas de Anchieta | A grafia da edição de 1997, por regra | `automatico` |
| Cartas dos Camarões | A grafia da edição de 2022, por regra (linhas 70 a 73) | `automatico` |
| Catecismo, o que não é tupi ou não foi reconhecido | Nenhuma | `fonte` |

A edição dos poemas marca a glotal, a consoante velar e a vogal central, e por isso eles passaram à ortografia do livro
por regra, com os valores das linhas 60 a 69 de `rules.tsv`.

O impresso de 1618 não escreve a oclusiva glotal. Por isso não há regra que o converta: cada palavra
depende de uma forma já documentada. Na coluna `text_book`:

- `{aʔe|ae}`: há mais de uma leitura possível;
- `⟨poai⟩`: não se achou forma documentada, e a palavra fica na grafia da fonte;
- na coluna `note`, `conferir:` lista palavras formadas a partir de um radical documentado ou
  aproximadas por uma letra.

Em 173 frases que a treebank também tem, sem usar a treebank na conversão, 92,6% das letras e 71% das
palavras coincidiram, contada a divisão de palavras. Uma palavra sem marca também pode estar errada.
Ao revisar uma unidade, tire as marcas e mude `status` para `revisado`.

## Decisões em aberto

As regras adotam por enquanto a primeira opção de cada par:

- sem acento de intensidade, ou com ele nos casos em que o livro o marca;
- `oj-` ou `oi-` antes de consoante;
- `ae` 'próprio' distinto de `aʔe` 'esse', ou uma só forma;
- `jaβa` ou `ʔiaβa`.
