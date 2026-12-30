# Dicionário da gramática

`verbetes.tsv` traz as palavras e os morfemas de Ferraz Gerardi (2023), *A Role and Reference Grammar Description of
Tupinambá*, com sentido em português. Os sentidos foram redigidos por programa a partir das glosas em inglês do livro e
**não foram revistos pelo autor**. Ficaram de fora os nomes próprios cristãos e as palavras portuguesas e latinas dos exemplos.

| Coluna | Conteúdo |
|---|---|
| `verbete` | A palavra ou o morfema, na grafia do livro |
| `hom` | Número do homônimo, se houver |
| `classe` | nome, verbo transitivo, posposição, sufixo etc. |
| `relacional` | Classe da tabela 4.5 do livro (Ia a III) |
| `glosa` | Sentido em português. `\|` separa sentidos; `;`, sinônimos |
| `formas` | Morfemas dos exemplos que pertencem ao verbete, se não forem só ele. `forma:glosa1,glosa2` limita às glosas dadas; `-` indica que não há exemplo |
| `lema` | Lema correspondente no corpus, se diferente do verbete; `-` se não houver |
| `ingles`, `paginas` | Glosa e páginas tiradas do texto e das tabelas do livro, para o que os exemplos não mostram |
| `nota` | Observação mostrada com o verbete |
| `status` | `proposta` ou `revisado` |

Para corrigir um verbete, mude a linha e ponha `revisado` em `status`; o aviso de proposta some da ficha.
Depois rode `python3 scripts/build_site.py`. Exemplos, glosas em inglês, páginas dos exemplos e relacionais atestados
são calculados por `scripts/dictionary.py` a partir de `corpus/gramatica-gerardi/examples.tsv`.
