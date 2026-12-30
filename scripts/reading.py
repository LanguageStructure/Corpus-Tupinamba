"""Segunda passada na anotação automática do catecismo: a leitura das árvores, uma a uma.

`treebank/regras/catecismo-leitura.tsv` guarda o que a leitura mudou (núcleo, relação, classe) e quais sentenças foram
lidas. `preannotate.py` aplica o arquivo por cima das regras. Uma sentença `revisado` não passa por aqui.

    python scripts/reading.py --show l1 > ler.txt         as árvores das regras, uma por linha, textos iguais juntos
    python scripts/reading.py --add correcoes.txt l1      grava a leitura: `ID token[,token]:núcleo:relação[:CLASSE] …`

No arquivo de correções, uma sentença que não aparece foi lida e fica como as regras a deixaram.
"""
import sys

import common as C
import preannotate as P

FIELDS = ['sent_id', 'token', 'form', 'head', 'deprel', 'upos']


def groups(prefix):
    """Sentenças automáticas da parte `prefix`, com as de texto igual no mesmo grupo."""
    out = {}
    for sid, toks in P.automatic(adjust=False):
        if sid.split('.', 1)[1].startswith(prefix):
            out.setdefault(tuple(t.form for t in toks), []).append((sid, toks))
    return list(out.values())


def show(prefix):
    for g in groups(prefix):
        sid, toks = g[0]
        words = [t.form if t.kind == 'punct' else
                 f'{t.i + 1} {t.form} {t.an.upos}>{0 if t.head == 0 else t.head.i + 1} {t.rel}' for t in toks]
        print(f'# {sid.split(".", 1)[1]}' + (f' (+{len(g) - 1})' if len(g) > 1 else ''))
        print(' | '.join(words))


def add(path, prefix):
    edits = {}
    for line in open(path, encoding='utf-8'):
        if line.strip():
            sid, *rest = line.split()
            if sid in edits:
                sys.exit(f'{sid} aparece duas vezes')
            edits[sid] = [[n, *e] for x in rest for ns, *e in [x.split(':')] for n in ns.split(',')]
    kept = [r for r in (C.read_tsv(P.READING) if P.READING.exists() else ()) if not r['sent_id'].split('.', 1)[1].startswith(prefix)]
    rows = []
    for g in groups(prefix):
        mine = edits.pop(g[0][0].split('.', 1)[1], [])
        toks, seen = g[0][1], {int(e[0]) for e in mine}
        root = next((int(e[0]) for e in mine if e[1] == '0'), None)
        old = next(t for t in toks if t.head == 0)
        if root and toks[root - 1] is not old:                     # as orações seguintes passam para a raiz nova
            mine += [[str(t.i + 1), str(root), t.rel] for t in toks
                     if t.head is old and t.rel == 'parataxis' and t.i + 1 not in seen]
        for sid, toks in g:
            rows.append(dict(sent_id=sid, token='0', form='', head='', deprel='', upos=''))
            for token, head, rel, *upos in sorted(mine, key=lambda e: int(e[0])):
                t = toks[int(token) - 1]
                if t.kind == 'punct' or int(head) > len(toks) or (int(head) and toks[int(head) - 1].kind == 'punct'):
                    sys.exit(f'{sid} {token}: pontuação não tem correção nem dependentes')
                rows.append(dict(sent_id=sid, token=token, form=t.form, head=head, deprel=rel, upos=''.join(upos)))
    if edits:
        sys.exit(f'sentenças que não existem: {list(edits)[:5]}')
    C.write_tsv(P.READING, FIELDS, sorted(kept + rows, key=lambda r: r['sent_id']))


if __name__ == '__main__':
    P.M.load()
    if sys.argv[1:2] == ['--show']:
        show(sys.argv[2])
    elif sys.argv[1:2] == ['--add']:
        add(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
