# Regras da pré-anotação

`catecismo.conllu` é um **rascunho feito por regras**, para ser corrigido, e `poemas.conllu` e `cartas.conllu` também. As regras vêm de Ferraz
Gerardi, *A Role and Reference Grammar Description of Tupinambá* (2023), e as convenções de anotação
seguem as da `tupinamba.conllu`. Os números entre parênteses, aqui e no código, são seções do livro.

## Como revisar uma sentença

1. Corrija as linhas da sentença em `treebank/catecismo.conllu`.
2. Troque `# annotation = automatico` por `# annotation = revisado`.
3. Rode `python scripts/validate.py` e `python scripts/build_site.py`.

Uma sentença `revisado` nunca é regravada. As outras são refeitas sempre que o texto ou as regras mudam,
e por isso uma correção sem o passo 2 se perde na próxima rodada. Se o texto da unidade mudar depois da
revisão, `validate.py` avisa com `texto-mudou-depois-da-revisao`.

Um erro que se repete se corrige melhor na regra: uma linha em `fechadas.tsv` ou `radicais.tsv` e
`python scripts/preannotate.py` acertam todas as ocorrências de uma vez.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `fechadas.tsv` | Palavras gramaticais, uma forma por linha, com a seção do livro que trata da classe |
| `radicais.tsv` | Radicais usados nos textos: classe (`n`, `vt`, `vi`, `vs` nominal predicativo, `x` incerta), relacional (`r`, `s`, `t` ou `0`), lema se diferente do radical, e `rare` para homônimos menos prováveis |
| `poemas-formas.tsv` | Leituras de formas que só valem para os poemas: compostos longos, licenças do verso. `sents` limita a leitura a algumas sentenças |
| `poemas-ajustes.tsv` | Núcleos e relações dos poemas corrigidos caso a caso. `form` tem de conferir com a palavra |
| `cartas-formas.tsv`, `cartas-ajustes.tsv` | O mesmo para as cartas dos Camarões |
| `catecismo-leitura.tsv` | A segunda passada no catecismo: o que a leitura mudou no núcleo, na relação e na classe. `token` 0 marca a sentença como lida |
| `tracos_ud.tsv` | Traços e valores registrados para o tupinambá no UD. O que não está aqui não é escrito |

A morfologia está em `scripts/morph.py` e a sintaxe, em `scripts/preannotate.py`.

## O que está em cada sentença

| Comentário | Conteúdo |
|---|---|
| `sent_id` | O identificador da unidade em `corpus/` |
| `text` | O texto analisado, com uma só leitura |
| `text_marked` | O texto com as marcas da conversão, `{a\|b}` e `⟨x⟩`, quando há |
| `text_orig` | A transcrição |
| `treebank_id` | A sentença da `tupinamba.conllu` ligada à unidade |
| `text_status` | Estado do texto: `fonte`, `automatico` ou `revisado` |
| `syntax` | `lida` quando a árvore das regras passou pela segunda passada. Continua `automatico` |
| `annotation` | `automatico` (regras), `treebank` (árvore copiada da `tupinamba.conllu`) ou `revisado` |

Na coluna MISC:

- `Conf=media` e `Conf=baixa` marcam as palavras duvidosas. Sem marca, a confiança é alta.
- `Alt=` traz as leituras `{a|b}` que não foram escolhidas.
- `Orth=1618` marca uma palavra que continua na grafia do impresso.
- `Join=` traz a palavra inteira quando a conversão a deixou partida. O resto dela é `goeswith`.

## A segunda passada

As regras erram mais a sintaxe do que a classe. Por isso cada árvore automática do catecismo é relida por programa, com a
gramática e as sentenças revisadas como modelo, e o que muda fica em `catecismo-leitura.tsv`. Num teste com 40 sentenças de
Araújo sorteadas (349 palavras), sem ver a anotação manual, núcleo e relação certos passaram de 41,8% para 57,6%, e o núcleo
certo, de 58,5% para 77,1%. A leitura não é revisão: ninguém a conferiu.

Estão lidos os livros 1 a 6 (2.129 sentenças). Faltam os livros 7 e 8, o calendário, a sequência do nome de Jesus e a doutrina
inicial, que continuam só com as regras.

`python scripts/reading.py --show l2` mostra as árvores das regras e `--add ARQUIVO l2` grava as correções. Se o texto de
uma sentença mudar, a leitura dela deixa de valer, e `preannotate.py` avisa.

As palavras que o texto traz partidas são `goeswith` da primeira parte, e os números que contam itens de lista, `dep` do item.

## Os exemplos da gramática

`gramatica.conllu` vem de `scripts/grammar_examples.py`, que lê a glosa do livro em vez de analisar a forma. `gramatica-ajustes.tsv`
tem uma linha por palavra corrigida: `id` do exemplo, `token` (contado antes de separar *potar*), `form`, e os valores novos
de `head`, `deprel`, `upos`, `xpos`, `lemma` e `feats`. Uma célula vazia deixa o valor das regras.

## Convenções

- Predicados inativos e possessivos são NOUN (5.5), assim como as formas não focais em *-i* e *-w*, com
  `NonFoc=Yes` (9.6), e as formas em *-reme*, com `Mood=Sub` (6.5.1.3).
- O gerúndio é VERB com `VerbForm=Ger` e depende por `advcl` (10.2.3). Numa série de gerúndios transitivos
  cujo primeiro é a raiz, os outros são `conj` (*missa raʔaŋa, sacramento meʔeŋa*).
- `Rel=Cont` é o relacional *r-*, `Rel=NCont`, *s-* ou *i-*, e `Rel=Hum`, *t-*. O reflexivo *o-* recebe
  `Reflex=Yes` (4.3).
- `Case=Ref` só aparece onde o *-a* se vê, isto é, depois de consoante.
- A fala citada é `ccomp` do verbo *ʔi* (10.2.2). As orações seguintes ligam-se por `parataxis`.
- *Potar* "querer" junto de outro verbo se separa sempre, por decisão do autor: *ojkopota* é um token múltiplo com *ojko*
  (`iko`, `xcomp`) e *pota* (`potar`), que é o núcleo e fica com os dependentes. Não há traço de desiderativo. As regras
  dão o lema composto (`ikopotar`) e `scripts/potar.py` separa.
- *βerameʔĩ* "parecer" é VERB e `xcomp` depois de verbo, e ADV e `advmod` depois de nome (*miape βerameʔĩ*), *jepʲakukar* tem o lema `epʲakukar`, *-eta* se escreve junto do
  nome, com `Number=Plur`, e *taʃe-* com verbo transitivo é VERB com objeto de 1ª pessoa. Vêm da revisão do lote 1.
- A reduplicação é traço (6.5.3.1): `Red=Mo` se a palavra repete uma sílaba e `Red=Di` se repete duas, junto de
  `Aspect=Iter`. O lema é o do radical simples.
- *rameʔĩ* "como" é ADV e `advmod` da palavra anterior. *Erojeβɨr* "voltar com" é o lema de *serojeβɨ…*, junto de
  `Voice=SCau`, e *momoʃɨ* "estragar" tem o lema `poʃɨ`, com `Voice=Cau`. O *jo-* antes de radical transitivo de uma sílaba é
  objeto de 3ª pessoa (*erejomim*, *ojotɨm*), e não recíproco. Também do lote 1.
- *eʔɨmeβe* "antes de" se escreve separado. Depois de verbo é SCONJ (`mark`) e depois de nome, ADV (`case`). *Opakatu* "todo"
  antes ou depois do nome é DET com `nmod`. *Marãpe* é ADV. Também do lote 1.
- `nsubj` e `obj` de sintagmas soltos seguem a ordem SOV e a animacidade (5.6). É a parte menos segura.

## Os poemas

`poemas.conllu` tem uma sentença por período e usa as mesmas regras, com três diferenças:

- `verses` diz os versos da sentença, `source_ref` a página, e `treebank_id` as sentenças da `tupinamba.conllu` de que
  veio a árvore. Nesse caso `text` é o da treebank e `text_verses`, o do poema.
- No verso, um nome solto depois de outro é quase sempre vocativo ou aposto, e assim é ligado.
- As palavras que as regras não resolviam têm a leitura em `poemas-formas.tsv`, sempre com `Conf=media`. Ela foi
  proposta por programa a partir da gramática e do contexto, e ninguém a conferiu.

Para revisar, siga os mesmos passos, em `treebank/poemas.conllu`.

## As cartas dos Camarões

`cartas.conllu` tem uma sentença por frase de `corpus/cartas-camaroes/sentences.tsv`, com o mesmo identificador. A frase que tem par
exato na treebank recebe a árvore feita à mão (`annotation = treebank`), e `text_letter` guarda o texto da carta. Quando a treebank
junta duas frases da carta numa só, ou divide uma em duas, a árvore é automática e `treebank_id` diz quais são as da treebank. As 157
árvores automáticas foram relidas uma a uma, por programa, com a tradução ao lado; as correções estão em `cartas-formas.tsv` e
`cartas-ajustes.tsv`. Nenhuma foi revisada pelo autor.

## Acerto

`python scripts/preannotate.py --eval` compara as regras com a `tupinamba.conllu`, sobre as mesmas
palavras e sem contar a pontuação:

| | Sentenças de Araújo | Todas |
|---|---|---|
| Palavras | 1.300 | 3.438 |
| Classe (UPOS) | 87,8% | 83,0% |
| Lema | 81,1% | 73,6% |
| Traços (F1) | 68,6% | 62,9% |
| Núcleo certo (UAS) | 63,8% | 61,3% |
| Núcleo e relação certos (LAS) | 48,1% | 45,3% |

Os números são um pouco otimistas para o resto do catecismo: parte dos radicais foi tirada dessas mesmas
sentenças, e o texto delas já está limpo. Também contam como erro as diferenças entre anotações da própria
treebank.

## Pendências

- 68 unidades continuam na grafia de 1618, e a análise delas quase não tem valor.
- O validador do UD só reclama de `Typo=Yes`, que o UD exige nas palavras partidas e que ainda não está
  registrado em tupinambá para nomes e verbos. As palavras partidas somem à medida que o texto é corrigido.
- `PronType` em DET, `Deixis` e `Voice=Antip` também não estão registrados. As regras os conhecem, e basta
  acrescentá-los a `tracos_ud.tsv`, depois do registro no UD, para que apareçam.
