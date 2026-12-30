# Treebank

| Arquivo | Conteúdo |
|---|---|
| `tupinamba.conllu` | A treebank anotada à mão |
| `catecismo.conllu` | O catecismo inteiro, pré-anotado por regras. Veja [`regras/README.md`](regras/README.md) |
| `poemas.conllu` | Os poemas em tupi de Anchieta inteiros, pré-anotados pelas mesmas regras |
| `cartas.conllu` | As seis cartas dos Camarões inteiras, pré-anotadas pelas mesmas regras |
| `gramatica.conllu` | Os exemplos glosados da gramática de Ferraz Gerardi (2023), com árvores tiradas da glosa. Não foram conferidas pelo autor |
| `glossario.tsv` | A glosa em português de cada lema, mostrada ao clicar numa palavra no site |
| `mudancas.tsv` | Cada valor mudado na `tupinamba.conllu` depois da importação, com o anterior |
| `sugestoes.tsv` | Casos que dependem de análise, com a proposta das regras. Agora vazio |
| `ud/` | O arquivo do próximo release da UD_Tupinamba-TuDeT e a lista do que falta. Gerado por `scripts/ud_release.py` |
| `revisao/` | O arquivo com os casos em aberto entregue ao autor. `scripts/review_cases.py` o gera e lê as decisões |
| `revisao/lote-01.conllu` | O primeiro lote de 50 frases inteiras para revisão, como foi entregue. As árvores são propostas de programa. `scripts/review_batch.py` lê o arquivo devolvido. As 50 já foram revisadas e aplicadas |

## `tupinamba.conllu`

O arquivo parte da [UD_Tupinamba-TuDeT](https://github.com/UniversalDependencies/UD_Tupinamba-TuDeT)
(581 sentenças, 4.508 palavras) e é o arquivo em que a anotação continua. A importação não mudou
formas, lemas, traços nem dependências; só reorganizou os comentários.

As 244 traduções do teatro para o português que a TuDeT traz foram retiradas, porque muitas parecem vir da
edição de Navarro (2006). As das 14 frases dos poemas também saíram: são as da edição de Navarro (1997). As que não têm tradução para o
inglês ficaram sem nenhuma.

Duas frases dos poemas, `poemas-0004` e `poemas-0005`, foram retiradas por decisão do autor: a TuDeT traz a mesma passagem
duas vezes, e ficaram a `poemas-0006` e a `poemas-0007`. Os números das outras não mudaram, e `mudancas.tsv` conserva as
linhas das retiradas.

As sentenças que só tinham tradução para o inglês receberam uma em português, feita por programa a partir do
inglês e do tupinambá: são 260, com `text_por_status = automatico`. Onde o inglês não combina com o tupinambá,
`text_por_note` explica a escolha. Ao conferir uma tradução, corrija `text_por` e apague esses dois
comentários.

Depois, `scripts/improve_treebank.py` corrigiu o que se decide por regra: XPOS que faltava ou tinha dois
nomes, lemas e `PronType` de palavras conhecidas, demonstrativos como `det` e cinco predicados com dois
objetos. Para recusar uma dessas mudanças, volte o valor na treebank e escreva `recusada` na coluna
`decisao` de `mudancas.tsv`; ela não será refeita.

| Comentário | Conteúdo |
|---|---|
| `sent_id` | Identificador novo: `<fonte>-<número>` |
| `tudet_id` | O `sent_id` original |
| `text`, `text_por`, `text_eng` | Texto e traduções |
| `text_por_status`, `text_por_note` | `automatico` se a tradução para o português não foi conferida, e a observação sobre ela |
| `source`, `source_ref` | Fonte e lugar nela, que antes estavam dentro da tradução |
| `source_inferred` | `yes` se a fonte não estava indicada e foi suposta igual à da sentença anterior |
| `status` | `fonte`: formas na grafia da TuDeT. Mude para `revisado` ao passá-las à ortografia do livro |
| `note` | Notas do anotador que estavam dentro da tradução |

Enquanto `status` for `fonte`, o site e `docs/downloads/tupinamba.conllu` mostram as formas e os lemas
convertidos por regra. As outras intervenções da importação, como traduções em campo trocado, estão em
[`validation/import_log.tsv`](../validation/import_log.tsv).

## `gramatica.conllu`

São 756 exemplos do livro, 176 deles de uma palavra só. `scripts/grammar_examples.py` gera o arquivo a partir de
`corpus/gramatica-gerardi/examples.tsv`: a classe, o lema e os traços vêm da glosa, e os núcleos e as relações, das regras
da pré-anotação. Um programa leu as árvores uma a uma com a tradução e corrigiu as erradas em
`regras/gramatica-ajustes.tsv` (234 exemplos). Todas têm `annotation = automatico`.

Para corrigir uma árvore, edite as linhas dela em `gramatica.conllu` e troque `automatico` por `revisado`: ela não será
mais refeita. Um erro na segmentação ou na glosa se corrige em `examples.tsv`, seguido de `python scripts/grammar_examples.py`.

`overlap` traz as sentenças da `tupinamba.conllu` que repetem o exemplo, ou três palavras seguidas dele. São 80 exemplos.
**Deixe-os fora do treino quando essas sentenças estiverem no teste**, porque o livro cita os mesmos textos.

### Servem para treinar?

Teste com o UDPipe 1 (`ufal.udpipe`, 10 iterações), em validação cruzada de 10 partes sobre a `tupinamba.conllu`, sem contar a
pontuação e sem os 80 exemplos repetidos. Classe, lema e árvore são todos previstos:

| Treino | UPOS | Lema | UAS | LAS |
|---|---|---|---|---|
| Só os exemplos da gramática | 67,7% | 52,8% | 45,2% | 29,2% |
| Metade da treebank | 71,6% | 58,3% | 47,1% | 30,8% |
| Treebank | 76,6% | 63,0% | 53,0% | 37,6% |
| Treebank e exemplos | 78,9% | 64,6% | 55,1% | 38,7% |

O ganho em classe (+2,4 pontos, intervalo de 95% de 1,2 a 3,5) e em lema (+1,6, de 0,5 a 2,7) é seguro. O de UAS (+2,2, de −0,1 a
4,6) e o de LAS (+1,1, de −0,9 a 3,2) ainda pode ser acaso. A outra metade da treebank, com menos palavras (cerca de 1.550, contra 1.908),
acrescenta 6,8 pontos de LAS: frases inteiras de textos ensinam mais que exemplos curtos.

## `glossario.tsv`

Quando o lema tem verbete em [`dicionario/verbetes.tsv`](../dicionario/README.md), o site mostra o verbete, e daqui só os sentidos que faltam nele.

Uma linha por lema, com o lema escrito como na coluna LEMMA depois da conversão para a ortografia do livro.

| Coluna | Conteúdo |
|---|---|
| `glosa` | Glosa curta em português. `\|` separa sentidos ou homônimos; `;`, sinônimos |
| `livro`, `livro_p` | Glosa em inglês dos exemplos de Gerardi (2023) e a primeira página em que aparece, tiradas por programa |
| `navarro`, `navarro_p` | O verbete correspondente em Navarro (2013) e a página, achados por programa. As definições não são copiadas |
| `status` | `proposta` ou `revisado` |

As glosas foram redigidas por programa com apoio no livro e no dicionário, e ninguém as conferiu. Ao conferir uma, corrija-a e
mude `status` para `revisado`: o aviso some da ficha. Um lema sem linha aparece no site como “ainda sem glosa”. Se um lema mudar
na treebank, mude-o também aqui.

## Valores por conferir

`Auto=lemma`, `Auto=xpos` ou `Auto=upos` no MISC de uma palavra diz que o valor dessa coluna foi proposto por
programa e que ninguém o conferiu. Para achá-los, procure `Auto=` em `tupinamba.conllu`. Ao
conferir um, corrija a coluna, se for o caso, e apague a marca.

## A corrigir

[`validation/issues.tsv`](../validation/issues.tsv) traz uma linha por caso. Os principais grupos:

- palavras sem lema ou sem XPOS;
- XPOS incoerente com o UPOS;
- determinantes sem `PronType`, que ainda não está registrado para DET no tupinambá do UD;
- traduções que faltam em uma das línguas.
