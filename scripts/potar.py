"""O verbo potar "querer" junto de outro verbo (10.2.3, núcleo complexo) se anota separado, por decisão do autor.

`ojkopota` é um token múltiplo de duas palavras: `ojko` (iko, xcomp) + `pota` (potar). Potar é o núcleo: fica com a
relação e com os dependentes da palavra inteira, como a treebank já fazia em `erejkopotarete`. Não há traço de
desiderativo. Os temas de `WHOLE` têm potar na origem, mas não o querer de outro verbo, e continuam inteiros.
"""
import re

import common as C

WHOLE = {'potar', 'amotar', 'motar', 'momotar', 'emimotar', 'moropotar', 'poropotar', 'memɨpotar', 'jepotar', 'jopotar'}
# O que é do primeiro verbo: índices pessoais, relacional, diátese e o modo marcado por prefixo.
FIRST = re.compile(r'(Person|Number|Clusivity|Rel=|Reflex|Voice|Mood=(Per|Imp))')


def compound(row):
    return row[2].endswith('potar') and row[2] not in WHOLE and row[3] in ('VERB', 'NOUN')


def cut(row):
    """As duas palavras de uma linha com lema `Xpotar`, ainda com o número e o núcleo da linha."""
    at = max(row[1].lower().rfind('pota'), row[1].lower().rfind('mota'))
    if at < 1:
        return None
    feats = [] if row[5] == '_' else row[5].split('|')
    mine = [f for f in feats if FIRST.match(f)]
    rest = [f for f in feats if f not in mine]
    first = [row[0], row[1][:at], row[2][:-len('potar')], 'VERB', 'v', '|'.join(mine) or '_', '', 'xcomp', '_', '_']
    second = [row[0], row[1][at:], 'potar', row[3], row[4], '|'.join(rest) or '_', row[6], row[7], '_', row[9]]
    return first, second


def split(rows):
    """Separa potar em todas as palavras de lema composto. Devolve as linhas novas e o número novo de cada palavra."""
    parts = {r[0]: cut(r) for r in rows if r[0].isdigit() and compound(r)}
    parts = {k: v for k, v in parts.items() if v}
    if not parts:
        return rows, {}
    new, n = {}, 0                                                 # número antigo → número do núcleo novo
    for r in rows:
        if r[0].isdigit():
            n += 2 if r[0] in parts else 1
            new[r[0]] = n
    inside = {str(k) for r in rows if '-' in r[0] for k in range(int(r[0].split('-')[0]), int(r[0].split('-')[1]) + 1)}
    out = []
    for r in rows:
        r = list(r)
        if '-' in r[0]:
            a, b = r[0].split('-')
            r[0] = f'{new[a] - (a in parts)}-{new[b]}'
            out.append(r)
            continue
        me = new[r[0]]
        head = str(new.get(r[6], 0)) if r[6].isdigit() else r[6]
        if r[0] not in parts:
            r[0], r[6] = str(me), head
            out.append(r)
            continue
        first, second = parts[r[0]]
        if r[0] not in inside:
            space = 'SpaceAfter=No' in second[9]
            second[9] = '|'.join(x for x in second[9].split('|') if x != 'SpaceAfter=No') or '_'
            out.append([f'{me - 1}-{me}', r[1], *['_'] * 7, 'SpaceAfter=No' if space else '_'])
        first[0], first[6] = str(me - 1), str(me)
        second[0], second[6] = str(me), head
        out += [first, second]
    return out, new


def main():
    """Separa potar na treebank principal e registra em mudancas.tsv. Só era preciso uma vez."""
    import improve_treebank as I
    bank, log = C.read_conllu(C.TREEBANK), C.read_tsv(I.LOG)
    for s in bank:
        old = {r[0]: r for r in s.rows}
        s.rows, new = split(s.rows)
        if not new:
            continue
        sid = s.get('sent_id')
        for r in log:                                              # os números do registro acompanham a sentença
            if r['sent_id'] == sid:
                r['token'] = str(new.get(r['token'], r['token']))
        for k, r in old.items():
            if k.isdigit() and compound(r):
                a, b = cut(r)
                log.append(dict(sent_id=sid, token=str(new[k]), form=r[1], field='form', before=r[1],
                                after=f'{a[1]} + {b[1]}', rule='potar separado, por decisão do autor'))
                print(sid, a[1], b[1])
    C.write_conllu(C.TREEBANK, bank)
    C.write_tsv(I.LOG, I.FIELDS, log)


if __name__ == '__main__':
    main()
