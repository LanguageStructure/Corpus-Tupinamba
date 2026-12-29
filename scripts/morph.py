"""Análise morfológica do tupinambá segundo Ferraz Gerardi (2023).

Cada palavra é decomposta em prefixos, radical e sufixos. As leituras possíveis recebem um custo, e o
contexto (`preannotate.py`) escolhe entre elas. Os números entre parênteses são as seções do livro.

As palavras gramaticais estão em `treebank/regras/fechadas.tsv`, e os radicais, com a classe, em
`treebank/regras/radicais.tsv`.
"""
import re
from collections import namedtuple
from functools import lru_cache

import common as C

RULES = C.ROOT / 'treebank' / 'regras'
NT = '\u0303'                       # til combinado: só ɨ̃ não tem forma pré-composta
VOWEL = 'aeiouɨãẽĩõũ' + NT
NASAL = 'ãẽĩõũmnŋ' + NT

# kind: classe de contexto usada na sintaxe
#   fin   verbo com índice de sujeito          ger   gerúndio
#   nfoc  forma não focal em -i/-w (9.6)       sub   -reme (6.5.1.3)
#   n     nominal                              pred  nominal em função de predicado (5.5)
#   adp   posposição                           func  palavra gramatical
# trans: radical transitivo; deriv: nominalizado; rel: classe do relacional; free: sem possuidor nem relacional
A = namedtuple('A', 'cost upos xpos lemma feats kind trans deriv rel free')


def feats_text(feats):
    return '|'.join(f'{k}={v}' for k, v in sorted(feats.items(), key=lambda x: x[0].lower())) or '_'


def feats_dict(text):
    return {} if text in ('_', '') else dict(f.split('=', 1) for f in text.split('|'))


def allowed(feats, upos):
    """Só os traços registrados para o tupinambá no UD (`tracos_ud.tsv`); os outros invalidam o arquivo."""
    return {k: v for k, v in feats.items() if v in ALLOWED.get((k, upos), ())}


def syllables(s):
    return sum(c in 'aeiouɨãẽĩõũ' for c in s)


def reduplication(form):
    """`Di` ou `Mo`, pelo número de sílabas do trecho que a forma repete (6.5.3.1), ou '' se nada se repete."""
    w = form.lower().translate(str.maketrans('ãẽĩõũ', 'aeiou')).replace('\u0303', '').replace('ʷ', '')
    copy = max((m[1] for k in range(len(w)) if (m := re.match(r'(\w{2,})\1', w[k:]))), key=len, default='')
    return {0: '', 1: 'Mo'}.get(syllables(copy), 'Di')


def is_v(ch):
    return bool(ch) and ch in VOWEL


# --- léxico ---------------------------------------------------------------------------------------

ROOTS, CLOSED, ALLOWED = {}, {}, {}


def load(roots=None):
    ROOTS.clear()
    CLOSED.clear()
    analyse.cache_clear()
    for r in C.read_tsv(RULES / 'tracos_ud.tsv'):
        ALLOWED[r['feature'], r['upos']] = set(r['values'].split())
    stem.cache_clear()
    for r in C.read_tsv(RULES / 'fechadas.tsv'):
        CLOSED[r['form']] = r
    for r in roots or C.read_tsv(RULES / 'radicais.tsv'):
        ROOTS.setdefault(r['root'], []).append((r['class'], r['rel'], r['lemma'] or r['root'],
                                             feats_dict(r.get('feats') or ''), .12 if r.get('rare') else 0.))


# --- radical e derivação ---------------------------------------------------------------------------

S = namedtuple('S', 'cost cat rel lemma feats')     # cat: n, vt, vi, vs (nominal predicativo) ou x

# Sufixos derivacionais e flexionais do nome: (formas de superfície, restrição, efeito)
# restrição: V depois de vogal, C depois de consoante, '' sem restrição.
NOMINAL = [
    (('pʷer', 'pwer', 'puer'), 'V', {'Tense': 'Past'}, .3),
    (('kʷer', 'kwer', 'ŋʷer', 'gʷer', 'gwer', 'ŋwer', 'mʷer', 'mwer', 'wer', 'uer'), '', {'Tense': 'Past'}, .3),
    (('awer', 'aawer'), '', {'Tense': 'Past', 'Nomzr': 'Circ'}, .5),
    (('awam', 'awama'), '', {'Tense': 'Fut', 'Nomzr': 'Circ'}, .5),
    (('ram', 'wam', 'uam'), 'V', {'Tense': 'Fut'}, .4),
    (('ʷam', 'am'), 'C', {'Tense': 'Fut'}, .9),
    (('eʔɨm',), 'C', {'Polarity': 'Neg', 'Priv': 'Yes'}, .2),
    (('ʔɨm', 'eʔɨm'), 'V', {'Polarity': 'Neg', 'Priv': 'Yes'}, .2),
    (('eta',), '', {'Number': 'Plur'}, .5),
    (('katu', 'ŋatu'), '', {'Intens': 'Yes'}, .3),
    (('ete', 'eteʔi', 'etekatu', 'eteʔĩ'), '', {'Intens': 'Yes'}, .4),
    (('wasu',), 'V', {'Degree': 'Aug'}, .3),
    (('usu',), 'C', {'Degree': 'Aug'}, .4),
    (('ʔĩ', 'ĩ', 'ʔi'), '', {'Degree': 'Dim'}, .9),
    (('jeβɨr', 'jeβɨ'), '', {'Aspect': 'Iter'}, .4),
    (('paβ',), '', {'Aspect': 'Compl'}, .7),
]
# Nominalizadores (8.3): formas, contexto, Nomzr, categorias de base
NMLZ = [
    (('βaʔe', 'maʔe'), 'V', 'Rel', None, .2),
    (('ɨβaʔe', 'ɨmaʔe'), 'C', 'Rel', None, .2),
    (('saβ',), 'V', 'Circ', None, .3), (('aβ',), 'C', 'Circ', None, .4),
    (('sar',), 'V', 'Ag', ('vt', 'x'), .3), (('ar',), 'C', 'Ag', None, .5),
    (('pɨr',), 'V', 'Pas', ('vt', 'x'), .3), (('ɨpɨr', 'ɨmɨr'), 'C', 'Pas', ('vt', 'x'), .3),
    (('βor',), 'V', 'Hab', None, .6),
    (('penwar', 'pewar', 'nwar'), '', 'CCirc', ('n',), .5),
]
VERBAL = [(('ukar',), 'C', {'Voice': 'Cau'}, 'vt', .3), (('ukar',), 'V', {'Voice': 'Cau'}, 'vt', .3),
          (('potar', 'motar'), '', {}, None, .5)]
# Consoantes que caem ou mudam diante de sufixo iniciado por consoante.
LOST = {'s': 'rβ', 'p': 'rβ', 'k': 'r', 'n': 'r', 't': 'r', 'β': 'rβ', 'w': 'rβ', 'ŋ': 'mr', 'm': 'rm'}
VALENCY = [('je', {'Reflex': 'Yes'}, ('vt',), 'vi', .3), ('jo', {'Voice': 'Rcp'}, ('vt',), 'vi', .5),
           ('mo', {'Voice': 'Cau'}, ('vi', 'vs', 'n'), 'vt', .5), ('mu', {'Voice': 'Cau'}, ('vi', 'vs'), 'vt', .8),
           ('ero', {'Voice': 'SCau'}, ('vi',), 'vt', .5), ('eno', {'Voice': 'SCau'}, ('vi',), 'vt', .6),
           ('era', {'Voice': 'SCau'}, ('vi',), 'vt', .7), ('ro', {'Voice': 'SCau'}, ('vi',), 'vt', .9),
           ('were', {'Voice': 'SCau'}, ('vi',), 'vt', .9),
           ('poro', {'Voice': 'Antip'}, ('vt',), 'vi', .4), ('moro', {'Voice': 'Antip'}, ('vt',), 'vi', .5),
           ('maʔe', {'Voice': 'Antip'}, ('vt',), 'vi', .7),
           ('emi', {'Nomzr': 'DevPass'}, ('vt', 'x'), 'n', .3), ('emim', {'Nomzr': 'DevPass'}, ('vt',), 'n', .6),
           ('mi', {'Nomzr': 'DevPass'}, ('vt',), 'n', 1.)]


def merge(a, b):
    out = dict(a)
    for k, v in b.items():
        if k in out and out[k] != v:
            return None
        out[k] = v
    return out


@lru_cache(None)
def stem(u, depth=0):
    """Leituras de um tema já sem prefixos pessoais e sem caso."""
    out = {}

    def add(s):
        key = (s.cat, s.lemma, feats_text(s.feats))
        if key not in out or out[key].cost > s.cost:
            out[key] = s

    for v in (u, 'i' + u[1:] if len(u) > 2 and u[0] == 'j' and not is_v(u[1]) else ''):    # o- + iko → ojko
        for cat, rel, lemma, feats, rare in ROOTS.get(v, ()):
            add(S(rare if len(u) > 2 else rare + (.2 if len(u) == 2 else .6), cat, rel, lemma, dict(feats)))
    if depth >= 4 or len(u) < 3:
        return list(out.values())

    def bases(forms, ctx):
        for f in forms:
            if not u.endswith(f) or len(u) - len(f) < 2:
                continue
            b = u[:-len(f)]
            if ctx == 'V' and not is_v(b[-1]) or ctx == 'C' and is_v(b[-1]):
                continue
            yield b, 0.
            for lost in LOST.get(f[0], ''):
                if is_v(b[-1]):
                    yield b + lost, .1

    for forms, ctx, feats, cost in NOMINAL:
        for b, extra in bases(forms, ctx):
            for s in stem(b, depth + 1):
                m = merge(s.feats, feats)
                if m is not None:
                    add(S(s.cost + cost + extra, s.cat, s.rel, s.lemma, m))
    for forms, ctx, name, cats, cost in NMLZ:
        for b, extra in bases(forms, ctx):
            if name == 'Circ' and ctx == 'C' and b[-1] == 'p':     # kʷaβ + saβ → kʷapaβ
                b = b[:-1] + 'β'
            if name == 'Ag' and ctx == 'C' and b[-1] == 'p':
                b = b[:-1] + 'β'
            for s in stem(b, depth + 1):
                if cats and s.cat not in cats or 'Nomzr' in s.feats:
                    continue
                if name == 'Ag' and ctx == 'C' and s.cat not in ('vt', 'vi', 'x'):
                    continue
                add(S(s.cost + cost + extra, 'n', s.rel, s.lemma, {**s.feats, 'Nomzr': name}))
    for forms, ctx, feats, cat, cost in VERBAL:
        for b, extra in bases(forms, ctx):
            for s in stem(b, depth + 1):
                if s.cat in ('vt', 'vi', 'vs'):
                    want = 'potar' in forms                        # potar.py separa depois o lema composto
                    if want and (s.lemma.endswith('potar') or 'Nomzr' in s.feats):
                        continue
                    m = merge(s.feats, feats)
                    if m is not None:
                        add(S(s.cost + cost + extra, cat or s.cat, s.rel, s.lemma + 'potar' * want, m))
    for p, feats, cats, cat, cost in VALENCY:
        if not u.startswith(p) or len(u) - len(p) < 2:
            continue
        rest = [(u[len(p):], 0.)]
        r = u[len(p):]
        if p in ('mo', 'emi', 'mi'):                               # so → mono, potar → motar, sɨk → monɨk
            rest += [(x + r[1:], .2) for x in {'n': 's', 'm': 'p', 'ŋ': 'k'}.get(r[0], '')]
        if p == 'jo':
            rest += [('ese', .2)] if r == 'se' else []
        for b, extra in rest:
            for s in stem(b, depth + 1):
                if s.cat not in cats or 'Nomzr' in s.feats and p not in ('je', 'poro', 'moro', 'emi'):
                    continue
                m = merge(s.feats, feats)
                if m is None:
                    m = {**s.feats, **feats} if p == 'je' else None
                if m is not None:
                    keep = 'n' if 'Nomzr' in s.feats else cat
                    add(S(s.cost + cost + extra, keep, s.rel if p == 'emi' and 0 else
                          {'emi': 'r', 'ero': 'r', 'eno': 'r', 'era': 'r'}.get(p, '0'),
                          'erojeβɨr' if s.lemma == 'jeβɨr' and 'SCau' in feats.values() else s.lemma, m))
    for k in range(2, len(u) - 1):                                 # reduplicação (6.5.3.1)
        a, b = u[:k], u[k:]
        if b.startswith(a) and len(b) - len(a) <= 1 and syllables(a) == syllables(b):
            for s in stem(b, depth + 1):
                add(S(s.cost + (.2 if k > 2 else .8), s.cat, s.rel, s.lemma,
                      {**s.feats, 'Aspect': 'Iter', 'Red': 'Di' if syllables(b) > 1 else 'Mo'}))
        for i in range(1, k - 2):                                  # só o fim do radical: sapukaj → sapukapukaj
            a, b = u[i:k], u[k:]
            if u[:i] + b in ROOTS and b.startswith(a) and len(b) - len(a) <= 1 and syllables(a) == syllables(b) == 2:
                for cat, rel, lemma, *_ in ROOTS[u[:i] + b]:
                    add(S(1.2, cat, rel, lemma, {'Aspect': 'Iter', 'Red': 'Di'}))
    # composição nome + modificador (8.4): o segundo elemento modifica o primeiro
    if depth == 0:
        for k in range(3, len(u) - 2):
            head, mod = u[:k], u[k:]
            if mod not in ROOTS:
                continue
            for hs in (head, *([head + x for x in 'rβ'] if is_v(head[-1]) else ())):
                for cat, rel, lemma, *_ in ROOTS.get(hs, ()):
                    if cat == 'n':
                        for c2, _, l2, *_ in ROOTS[mod]:
                            if c2 in ('vs', 'n'):
                                add(S(.9 + (.3 if c2 == 'n' else 0), 'n', rel, hs + l2, {}))
    return sorted(out.values(), key=lambda s: s.cost)[:14]


# --- desinências -----------------------------------------------------------------------------------

def finals(w):
    """Desfaz a desinência: (tema subjacente, tipo, traços, custo)."""
    out = [(w, 'bare', {}, 0.)]
    last, prev = w[-1], w[-2] if len(w) > 1 else ''
    if is_v(last):                                                 # -β e -r finais caem: osawsu, opota
        out += [(w + 'β', 'bare', {}, .15), (w + 'r', 'bare', {}, .15)]
        if last not in NASAL:
            out.append((w + 'k', 'bare', {}, .9))
        else:
            plain = w[:-1] + {'ã': 'a', 'ẽ': 'e', 'ĩ': 'i', 'õ': 'o', 'ũ': 'u'}.get(last, '')
            out += [(plain + x, 'bare', {}, .4) for x in 'nmŋ' if last != NT]
    if last == 'a' and prev and not is_v(prev):
        out.append((w[:-1], 'a', {'Case': 'Ref'}, 0.))
        if prev == 'p':
            out.append((w[:-2] + 'β', 'ger', {'VerbForm': 'Ger'}, 0.))
        out.append((w[:-1], 'ger', {'VerbForm': 'Ger'}, .1))
    if last == 'a' and prev and is_v(prev) and prev not in 'a':
        out.append((w[:-1], 'a', {'Case': 'Ref'}, .8))
    if is_v(last):
        out.append((w, 'a', {}, .05))                             # REF é -a depois de consoante, ∅ depois de vogal
        out.append((w + 'r', 'ger', {'VerbForm': 'Ger'}, .15))     # potar → pota
    for end, cost in (('aβo', .1), ('βo', 0.), ('mo', .1), ('amo', .3), ('wo', .3)):
        if w.endswith(end) and len(w) > len(end) + 1:
            b = w[:-len(end)]
            if is_v(b[-1]) and (end not in ('mo',) or b[-1] in NASAL):
                out.append((b, 'ger', {'VerbForm': 'Ger'}, cost))
            if end == 'aβo' and b[-1] == 'w':
                out.append((b[:-1] + 'ʔu', 'ger', {'VerbForm': 'Ger'}, .3))
            if end == 'βo' and is_v(b[-1]):
                out.append((b, 'perl', {'Case': 'Per'}, .5))
    if w.endswith('ɨβo') and len(w) > 4 and not is_v(w[-4]):
        out.append((w[:-3], 'perl', {'Case': 'Per'}, .2))
    if last == 'w' and is_v(prev):
        out.append((w[:-1], 'nfoc', {'NonFoc': 'Yes'}, 0.))
    if last == 'u' and is_v(prev):                                 # -u por -w: iʔeu, sekoune
        out.append((w[:-1], 'nfoc', {'NonFoc': 'Yes'}, .3))
    if last == 'i' and prev and not is_v(prev):
        out.append((w[:-1], 'nfoc', {'NonFoc': 'Yes'}, .05))
        out.append((w[:-1], 'loci', {'Case': 'Loc'}, .9))
    if last in 'ij':
        out.append((w[:-1], 'neg', {'Polarity': 'Neg'}, 0.))
    for end in ('ɨpe', 'pe', 'me'):
        if w.endswith(end) and len(w) > len(end) + 1:
            b = w[:-len(end)]
            if end == 'ɨpe' and is_v(b[-1]):
                continue
            out.append((b, 'loc', {'Case': 'Loc'}, .1))
            if is_v(b[-1]):
                out += [(b + x, 'loc', {'Case': 'Loc'}, .15) for x in ('βr' if end == 'pe' else 'm')]
                if end == 'me' and b[-1] in 'ãẽĩõũ':
                    p = b[:-1] + 'aeiou'['ãẽĩõũ'.index(b[-1])]
                    out.append((p + 'm', 'loc', {'Case': 'Loc'}, .15))
    for end in ('ramo', 'namo', 'amo'):
        if w.endswith(end) and len(w) > len(end) + 1:
            b = w[:-len(end)]
            if end == 'amo' and is_v(b[-1]):
                continue
            out.append((b, 'trsl', {'Case': 'Tra'}, 0. if end != 'amo' else .05))
    for end in ('reme', 'neme', 'eme', 'me'):
        if w.endswith(end) and len(w) > len(end) + 1:
            b = w[:-len(end)]
            if end == 'eme' and is_v(b[-1]):
                continue
            out.append((b, 'sub', {'Mood': 'Sub'}, 0. if end != 'me' else .5))
            if end == 'me' and is_v(b[-1]):
                out += [(b + 'β', 'sub', {'Mood': 'Sub'}, .2), (b + 'm', 'sub', {'Mood': 'Sub'}, .3)]
    return out


# --- prefixos ---------------------------------------------------------------------------------------

def P(p, n=None, cl=None):
    f = {'Person': str(p)}
    if n:
        f['Number'] = n
    if cl:
        f['Clusivity'] = cl
    return f


SET1 = [('ʃe', P(1, 'Sing')), ('ne', P(2, 'Sing')), ('ore', P(1, 'Plur', 'Ex')), ('jane', P(1, 'Plur', 'In')),
        ('pe', P(2, 'Plur'))]                                       # possuidor (4.3.1, série I)
SET2 = [('a', P(1, 'Sing')), ('ere', P(2, 'Sing')), ('er', P(2, 'Sing')), ('o', P(3)), ('oro', P(1, 'Plur', 'Ex')),
        ('ja', P(1, 'Plur', 'In')), ('pe', P(2, 'Plur'))]           # sujeito (série II)
SET3 = [('wi', P(1, 'Sing')), ('wit', P(1, 'Sing')), ('e', P(2, 'Sing')), ('o', P(3)),
        ('oro', P(1, 'Plur', 'Ex')), ('ja', P(1, 'Plur', 'In')), ('peje', P(2, 'Plur')), ('pe', P(2, 'Plur'))]


def bracket(feats, role):
    return {k if k == 'Clusivity' else f'{k}[{role}]': v for k, v in feats.items()}


def subject(feats, trans):
    return {**bracket(feats, 'subj'), 'Person[obj]': '3'} if trans else dict(feats)


def core(w):
    """Todas as leituras de `w` sem os clíticos."""
    out = []

    def add(cost, upos, s, feats, kind):
        m = merge(s.feats, feats)
        if m is None:
            return
        if 'Priv' in m:
            m['Polarity'] = 'Neg'
        xpos = {'NOUN': 'n', 'VERB': 'v'}[upos]
        lemma = 'po' if s.lemma == 'por' and m.get('Case') == 'Loc' and w.endswith('pope') else s.lemma    # na mão
        out.append(A(cost + s.cost, upos, xpos, lemma, m, kind, s.cat == 'vt', 'Nomzr' in m, s.rel,
                     not any(k in m for k in ('Rel', 'Reflex', 'Person', 'Person[psor]'))))

    ends = finals(w)

    # 1. verbo com sujeito (série II), imperativo, permissivo e negação (5.1, 5.2, 6.5)
    for neg in ('', 'na', 'n'):
        if not w.startswith(neg) or len(w) - len(neg) < 3:
            continue
        for hort in ('', 'ta', 't'):
            if neg and hort or not w[len(neg):].startswith(hort):
                continue
            for u, kind, ef, ec in ends:
                if kind not in ('bare', 'neg') or (kind == 'neg') != bool(neg):
                    continue
                x = u[len(neg) + len(hort):]
                extra = {'Polarity': 'Neg'} if neg else {}
                if hort:
                    extra['Mood'] = 'Per'
                idx = [(p, f, {}) for p, f in SET2]
                if not hort and not neg:
                    idx += [('e', P(2, 'Sing'), {'Mood': 'Imp'})]
                idx += [('ogu', P(3), {}), ('ow', P(3), {})]        # antes de ero-/ereko: ogueru, oweraso
                for p, f, more in idx:
                    if not x.startswith(p) or len(x) - len(p) < 1:
                        continue
                    r = x[len(p):]
                    if p in ('ogu', 'ow') and r[:1] != 'e':
                        continue
                    base = ec + (.3 if hort == 't' and p == 'a' else .1 if hort else 0) + (.1 if neg else 0)
                    for obj in ('i', 'j', 's', 'jo', ''):
                        if obj and not r.startswith(obj):
                            continue
                        for s in stem(r[len(obj):]):
                            if s.cat == 'n' and not (s.feats.get('Voice')):
                                continue
                            if obj and s.cat != 'vt' or 'Nomzr' in s.feats:
                                continue
                            # objeto jo- só antes de radical de uma sílaba: ojomim, erejoka
                            if obj == 'jo' and (s.feats or syllables(s.lemma) > 1 or s.lemma[0] in 'ʔaeiouɨ'):
                                continue
                            c = base + (0 if s.cat in ('vi', 'vt') else .8)
                            if s.cat == 'vt' and not obj:          # objeto incorporado, je-, ou i- perdido
                                c += .25
                            if obj == 's' and s.rel not in ('s', 'r'):
                                c += .8
                            if obj in ('i', 'j') and s.rel == 's' and ('Voice' not in s.feats or s.lemma == 'epʲakukar'):
                                c += .6
                            add(c, 'VERB', s, {**subject(f, s.cat == 'vt'), **extra, **more}, 'fin')
                if not neg and not hort or hort:
                    for p, f in (('oro', {'Person[subj]': '1', 'Number[obj]': 'Sing', 'Person[obj]': '2'}),
                                 ('opo', {'Person[subj]': '1', 'Number[obj]': 'Plur', 'Person[obj]': '2'})):
                        if x.startswith(p) and len(x) > len(p) + 1:
                            for s in stem(x[len(p):]):
                                if s.cat == 'vt':
                                    add(ec + .5, 'VERB', s, {**f, **extra}, 'fin')

    # permissivo com objeto de 1ª pessoa: taʃemojekosuβ, que ele me faça gozar
    if w.startswith('taʃe') and len(w) > 6:
        obj = {'Mood': 'Per', 'Number[obj]': 'Sing', 'Person[obj]': '1', 'Person[subj]': '3'}
        for u, kind, ef, ec in ends:
            if kind == 'bare':
                for p, rels in (('taʃer', 'rst'), ('taʃe', '0')):
                    if u.startswith(p) and len(u) > len(p) + 1:
                        for s in stem(u[len(p):]):
                            if s.cat == 'vt' and s.rel in rels and 'Nomzr' not in s.feats:
                                add(ec, 'VERB', s, obj, 'fin')

    # 2. formas nominais e gerúndio: possuidor ou relacional + tema + desinência (4.3.2, 7.8, 9.6, 10.2.3)
    pre = [('', {}, '', 0.)]                                        # (prefixo, traços, relacional, custo)
    for p, f in SET1:
        poss = bracket(f, 'psor')
        pre += [(p, poss, '0', .05), (p + 'r', {**poss, 'Rel': 'Cont'}, 'r', 0.)]
    pre += [('r', {'Rel': 'Cont'}, 'r', 0.), ('s', {'Rel': 'NCont'}, 'r', 0.), ('i', {'Rel': 'NCont'}, '0', .05),
            ('j', {'Rel': 'NCont'}, '0', .5), ('ij', {'Rel': 'NCont'}, '0', .3), ('t', {'Rel': 'Hum'}, 'r', .05),
            ('o', {'Reflex': 'Yes'}, '', .1), ('w', {'Reflex': 'Yes'}, 'r', .3), ('og', {'Reflex': 'Yes'}, 'r', 0.),
            ('ow', {'Reflex': 'Yes'}, 'r', .1), ('oj', {'Reflex': 'Yes'}, '0', .6)]
    for neg in ('', 'na', 'ni', 'n', 'ta'):
        if not w.startswith(neg) or neg and len(w) - len(neg) < 4:
            continue
        x0 = w[len(neg):]
        for u, kind, ef, ec in ends:
            if neg and kind not in ('bare', 'neg', 'a') or not neg and kind == 'neg':
                continue
            x = u[len(neg):]
            for p, f, rel, pc in pre:
                if neg == 'ni':
                    if p or kind != 'neg':
                        continue
                    f, rel = {'Rel': 'NCont'}, '0'
                if not x.startswith(p) or len(x) - len(p) < (1 if p else 2):
                    continue
                for s in stem(x[len(p):]):
                    c = pc + ec
                    if rel == 'r' and s.rel not in ('r', 's', 't') or rel == '0' and p and s.rel in ('r', 's', 't'):
                        c += .9
                    if p in ('s', 't') and s.rel == 't':
                        c += -.05 if p == 't' else .5
                    if not p and s.rel in ('r', 's', 't') and s.cat != 'vi':
                        c += .7
                    feats = dict(f)
                    if p == 't' and s.rel == 't':
                        feats = {'Rel': 'NCont'}
                    if neg in ('na', 'n', 'ni'):
                        feats['Polarity'] = 'Neg'
                        c += .2
                    if neg == 'ta':
                        feats['Mood'] = 'Per'
                        c += .3
                        if p not in ('ʃe', 'ʃer'):
                            continue
                    nmlz = 'Nomzr' in s.feats
                    rel_nm = s.feats.get('Nomzr') == 'Rel'
                    if kind in ('bare', 'neg'):
                        if kind == 'neg' and nmlz:
                            continue
                        # nominal sem -a em função de predicado (5.5)
                        c += .35 if s.cat in ('n', 'x') else .1 if s.cat == 'vs' else .5 if s.cat == 'vt' else .7
                        if not p and neg != 'ni':
                            c += .3 if s.cat != 'vs' else .1
                        if u != w and kind == 'bare':
                            c += .2
                        add(c, 'NOUN', s, feats, 'pred')
                    elif kind == 'ger':
                        if s.cat == 'n' or nmlz:
                            continue
                        if s.cat == 'vt':
                            if p in ('o', 'w', 'oj', 't', 'og', 'ow'):
                                c += .8
                            add(c + .05, 'VERB', s, {**feats, 'VerbForm': 'Ger'}, 'ger')
                        elif s.cat in ('vi', 'vs') and (p == 'i' or not p):
                            add(c + (.6 if s.cat == 'vi' else .8), 'VERB', s, {**feats, 'VerbForm': 'Ger'}, 'ger')
                    elif kind == 'nfoc':
                        if nmlz or p in ('o', 'w', 'oj', 't', 'og', 'ow') and s.rel != 't':
                            continue
                        c += {'vt': 0., 'vi': 0., 'vs': .2, 'n': .7}.get(s.cat, .5)
                        add(c, 'NOUN', s, {**feats, **ef}, 'nfoc')
                    elif kind == 'sub':
                        add(c, 'NOUN', s, {**feats, **ef}, 'sub')
                    elif kind == 'a':
                        c += 0 if s.cat == 'n' else .25
                        if rel_nm and not p:
                            c += .3
                        fe = {} if rel_nm and 'Tense' not in s.feats else ef
                        add(c, 'NOUN', s, {**feats, **fe}, 'n')
                    else:
                        c += 0 if s.cat == 'n' else .3
                        add(c, 'NOUN', s, {**feats, **ef}, 'obl')

    # 3. gerúndio intransitivo com a série III (10.2.3) e oração relativa com sujeito (8.3)
    for u, kind, ef, ec in ends:
        if kind == 'ger':
            for p, f in SET3:
                if u.startswith(p) and len(u) > len(p) + 1:
                    for x, xc in ((u[len(p):], 0.), (u[len(p) + 1:] if p == 'wi' and u[2:3] == 'j' else '', .3)):
                        for s in stem(x) if x else ():
                            if s.cat in ('vi', 'vs') and 'Nomzr' not in s.feats:
                                add(ec + xc + (0 if s.cat == 'vi' else .4), 'VERB', s, {**f, 'VerbForm': 'Ger'}, 'ger')
        if kind in ('a', 'loc', 'trsl', 'bare') and u.startswith('o'):
            for o in ('', 'i', 'j', 's'):
                if u.startswith('o' + o):
                    for s in stem(u[1 + len(o):]):
                        if s.feats.get('Nomzr') == 'Rel' and (not o or s.cat):
                            fe = {k: v for k, v in ef.items() if v != 'Ref' or 'Tense' in s.feats}
                            add(ec + (.1 if o else 0), 'NOUN', s, {'Person': '3', **fe},
                                'n' if kind in ('a', 'bare') else 'obl')
    return out


# Posposições com índice pessoal ou relacional (4.3.1, 7.4)
POSTP = {'supe': '0', 'swi': '0', 'ese': 'r', 'pupe': '0', 'upi': 'r', 'ri': '0', 'pɨri': '0', 'enone': 'r',
         'oβake': 'r', 'akɨpʷeri': 'r', 'akɨpweri': 'r', 'kotɨ': '0', 'ʔari': '0', 'ʔarɨβo': '0', 'eseβe': 'r',
         'irũnamo': '0', 'sose': '0', 'jaβe': '0', 'wɨri': '0', 'pukuj': '0', 'paʔũme': '0', 'ɨpɨpe': '0',
         'janone': '0', 'rire': '0', 'joupe': 'c', 'joese': 'c', 'joswi': 'c', 'jese': 'c', 'jeswi': 'c'}


def postpositions(w):
    out = []
    pre = [(p, {**bracket(f, 'psor'), 'Rel': 'Cont'}) for p, f in SET1] + \
          [('s', {'Rel': 'NCont'}), ('i', {'Rel': 'NCont'}), ('o', {'Reflex': 'Yes'}), ('', {})]
    for post, rel in POSTP.items():
        if not w.endswith(post) or w == post:
            continue
        head = w[:-len(post)]
        for p, f in pre:
            if rel == 'c':
                ok = head == p and p in ('o', 'ʃe', 'ne', 'ore', 'jane', 'pe', '')
            elif p == 'i':
                ok = rel == '0' and head in ('i', 'ij', 'ii')
            elif p == 's':
                ok = rel == 'r' and head == 's'
            elif p == 'o':
                ok = head == ('o' if rel == '0' else 'w')
            else:
                ok = p and head == p + ('r' if rel == 'r' else '')
            if ok:
                f2 = {**f, 'Reflex': 'Yes'} if rel == 'c' else f
                out.append(A(0., 'ADP', 'posp', {'akɨpweri': 'akɨpʷeri'}.get(post, post), f2, 'pp', False, False, '', False))
    return out


# --- palavra inteira ---------------------------------------------------------------------------------

CLITICS = [('pe', {'Int': 'Yes'}, .1), ('ne', {'Tense': 'Fut'}, .1), ('te', {'Foc': 'Yes'}, .4),
           ('mo', {'Mood': 'Cnd'}, .5), ('no', {}, .6), ('βe', {}, .45), ('tepe', {'Foc': 'Yes', 'Int': 'Yes'}, .2),
           ('pene', {'Int': 'Yes', 'Tense': 'Fut'}, .3), ('βepe', {'Int': 'Yes'}, .5),
           ('we', {'Case': 'Voc'}, .6)]
KIND = {'PRON': 'pron', 'DET': 'det', 'NUM': 'num', 'ADP': 'adp', 'ADV': 'adv', 'PART': 'part', 'INTJ': 'intj',
        'CCONJ': 'cc', 'SCONJ': 'part', 'VERB': 'fin', 'NOUN': 'nfoc'}


def closed(w):
    r = CLOSED.get(w)
    if not r:
        return []
    feats = feats_dict(r['feats'])
    kind = KIND[r['upos']]
    if 'VerbForm' in feats:
        kind = 'ger'
    if w in ('jaβa', 'ʔjaβa'):
        kind = 'n'
    if w in ('βerameʔĩ', 'rameʔĩ'):                                            # parecer: xcomp do verbo anterior
        kind = 'adv'
    if w == 'eʔɨmeβe':                                             # antes de: liga-se como posposição
        kind = 'adp'
    if feats.get('Case') == 'Dat':
        kind = 'pp'
    return [A(-.4, r['upos'], r['xpos'], r['lemma'], feats, kind, False, 'Nomzr' in feats, '', False)]


@lru_cache(None)
def analyse(word, question=False):
    """Leituras de uma palavra, da mais barata para a mais cara."""
    w = word.lower()
    out = _analyse(w, question)
    if not out or out[0].cost > .8:                                # grafias variantes: karajβa, moiŋo
        for a, b in ((r'(?<=[aeou])j(?=[^aeiouɨãẽĩõũ])', 'i'), (r'i(?=[aeouɨ])', 'j'), (r'ẽ', 'e'), (r'g(?=u)', '')):
            v = re.sub(a, b, w)
            if v != w:
                out = out + [x._replace(cost=x.cost + .4) for x in _analyse(v, question)]
        out.sort(key=lambda x: x.cost)
    return out[:24]


def _analyse(w, question):
    out = closed(w) + postpositions(w) + (core(w) if len(w) > 2 or w in ROOTS else [])
    for cl, feats, cost in CLITICS:
        if not w.endswith(cl) or len(w) - len(cl) < 2:
            continue
        b = w[:-len(cl)]
        if 'Int' in feats and not question:
            cost += .7
        cands = closed(b) + postpositions(b) + (core(b) if len(b) > 2 else [])
        if cl in ('pe', 'we') and b[-1] == 'ɨ':                           # vogal de ligação: erejukɨpe
            cands += [a._replace(cost=a.cost + .1) for a in core(b[:-1])
                      if a.kind in ('fin', 'pred')]
        for a in cands:
            m = merge(a.feats, feats)
            if m is None:
                m = {**a.feats, **feats} if 'Mood' not in feats else None
            if m is not None:
                extra = .3 if a.upos == 'NOUN' and a.kind == 'n' and cl in ('ne', 'mo', 'βe') else 0
                out.append(a._replace(cost=a.cost + cost + extra, feats=m))
    best = {}
    for a in out:
        k = (a.upos, a.lemma, feats_text(a.feats), a.kind)
        if k not in best or best[k].cost > a.cost:
            best[k] = a
    return sorted(best.values(), key=lambda a: a.cost)[:24]
