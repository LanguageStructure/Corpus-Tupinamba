# Corpus Tupinambá

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25659843.svg)](https://doi.org/10.5281/zenodo.25659843)

Corpus digital de textos em tupinambá (ISO 639-3: `tpn`) dos séculos XVI e XVII, com uma treebank em
Universal Dependencies. O modelo é o [CorBo, Corpus da Língua Bororo](https://github.com/LanguageStructure/Bororo-Corpus).

Site: https://languagestructure.github.io/Corpus-Tupinamba/

## Organização

| Pasta | Conteúdo |
|---|---|
| [`corpus/`](corpus/README.md) | Os textos, uma unidade por linha. **Arquivos canônicos: editar aqui.** |
| [`treebank/`](treebank/README.md) | A treebank em CoNLL-U, o catecismo, os poemas de Anchieta e as cartas dos Camarões pré-anotados e os exemplos da gramática. **Arquivos canônicos: editar aqui.** |
| [`orthography/`](orthography/README.md) | A ortografia do corpus e as regras de conversão. |
| [`sources/`](sources/README.md) | As fontes como foram recebidas. Não editar. |
| `dicionario/` | Dicionário tupinambá–português tirado da gramática de Ferraz Gerardi (2023). Veja [`dicionario/README.md`](dicionario/README.md). |
| `validation/` | Problemas encontrados pela validação e registro da importação. |
| `scripts/` | Importação, alinhamento, validação e geração do site. |
| `docs/` | O site. As contagens da página de estatísticas vêm de `scripts/corpus_stats.py`. `docs/data/` e `docs/downloads/` são gerados. As cores, letras e componentes ficam em `docs/site.css` e estão descritos em `docs/design.html`. |

## Princípios

1. **A fonte é preservada.** O texto recebido nunca é substituído. A versão na ortografia do livro, as
   traduções e a análise sintática são camadas separadas.
2. **O estado é explícito.** Cada unidade é `fonte` (não convertida), `automatico` ou `revisado`.
   Só passa a `revisado` o que uma pessoa conferiu.
3. **O que pode ser calculado não é gravado.** A conversão por regra acontece quando o site é gerado,
   de modo que uma mudança de regra chega a todos os textos.

## Frases anotadas e frases revistas

O site mostra os dois números na página inicial e, texto por texto, em *Andamento*. Como na camada gold do Corpus Bororo,
uma frase é **revista** quando a análise foi feita ou conferida à mão e nenhuma palavra tem `Auto=` no MISC. A regra está em
`state`, em `scripts/common.py`, e a contagem em `scripts/corpus_stats.py`: cada frase conta uma só vez, e os exemplos da
gramática ficam fora da soma. Para uma frase automática passar a revista, corrija a árvore, troque
`# annotation = automatico` por `revisado` e rode `scripts/build_site.py`.

## Uso

Os scripts só precisam do Python 3.10 ou mais recente, sem outras bibliotecas.

```sh
python scripts/validate.py          # confere os dados e atualiza validation/
python scripts/align_treebank.py    # refaz a correspondência entre treebank e catecismo
python scripts/preannotate.py       # refaz a pré-anotação do catecismo, dos poemas e das cartas, menos o que já foi revisado
python scripts/grammar_examples.py  # refaz as árvores dos exemplos da gramática
python scripts/build_site.py        # regenera docs/data e docs/downloads
python scripts/ud_release.py        # refaz o arquivo do próximo release do UD, em treebank/ud/
python -m http.server -d docs       # mostra o site em http://localhost:8000
```

Depois de editar um arquivo canônico, rode `preannotate.py`, `validate.py`, `build_site.py` e `ud_release.py` e inclua no commit o que
eles mudarem. O GitHub Actions repete as conferências: falha se o site ou a pré-anotação estiverem desatualizados ou
se alguma categoria de problema tiver crescido em relação a `validation/baseline.json`. Ao corrigir
problemas, baixe a linha de base com `python scripts/validate.py --update-baseline`.

`scripts/import_sources.py` fez a importação inicial e se recusa a rodar de novo, porque apagaria a
revisão já feita.

## Publicação do site

Em *Settings → Pages*, escolha *Deploy from a branch*, branch `main`, pasta `/docs`.

## Licença

[CC BY-SA 4.0](LICENSE), a mesma da UD_Tupinamba-TuDeT. As fontes tipográficas em `docs/fonts/` têm licença SIL Open Font License 1.1.

## Como citar

> Ferraz Gerardi, Fabrício. *Corpus Tupinambá*. Versão 0.2. Zenodo, 2026. https://doi.org/10.5281/zenodo.25659843

Esse DOI leva sempre à versão mais recente. Para citar uma versão exata, use o DOI dela:
[10.5281/zenodo.25810288](https://doi.org/10.5281/zenodo.25810288) (0.2) ou
[10.5281/zenodo.25659844](https://doi.org/10.5281/zenodo.25659844) (0.1). Os dados para programas de referências estão em [`CITATION.cff`](CITATION.cff).
