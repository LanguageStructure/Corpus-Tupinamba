#!/usr/bin/env python3
"""Pré-anota o catecismo, os poemas e as cartas em CoNLL-U, com as regras da gramática de Ferraz Gerardi (2023).

    python scripts/preannotate.py            regrava catecismo.conllu, poemas.conllu e cartas.conllu, em treebank/
    python scripts/preannotate.py --eval     mede as regras contra a treebank anotada à mão
    python scripts/preannotate.py --check    falha se algum dos três arquivos estiver desatualizado

O texto vem de `corpus/`. Sentenças com `# annotation = revisado` nunca são regravadas. As unidades
que têm par exato na treebank recebem a árvore feita à mão (`# annotation = treebank`). O resto é
`# annotation = automatico` e serve de rascunho. As regras estão em `treebank/regras/README.md`.
"""
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher

import book_text
import common as C
import morph as M
import potar

OUT = C.CATECHISM_TREES
READING = M.RULES / 'catecismo-leitura.tsv'                      # a segunda passada: scripts/reading.py
XPOS = dict(NOUN='n', PROPN='propn', VERB='v', ADP='posp', ADV='adv', PART='prcl', PRON='pron', DET='det', NUM='num',
            CCONJ='cconj', SCONJ='sconj', INTJ='intj', X='_')
TOKEN = re.compile(r"\{[^{}]*\}|⟨[^⟨⟩]*⟩|[^\W\d_](?:[^\W_]|[\u0300-\u036f]|['’‘](?=\w))*|\d+|\.{2,}|[^\w\s]")
FOREIGN = re.compile(r'[bcdfghlqvxyzáéíóúâêôàç]|ss|rr|nh|^(santo|santos|santa|santas|são|missa|missas|padre|cristo|jesu|'
                     r'jesus|maria|judeu|judeus|pai|papa|sakramento|esp[ií]rito|cristão|cristãos|pedro|paulo|roma|'
                     r'josé|ana|ave|sam|san|igreja|cruz|rei|reis|páscoa|epístola|sete|quatro|amen|pontio|pilatos|'
                     r'sexta|dominus|pater|noster|et|in|est|non|deus|sanctus|sanctum|nostro|tuum|anjos?)$')
TITLES = {'santo', 'santa', 'são', 'sancta', 'sancto', 's', 'san', 'sam', 'paʔi', 'pater', 'rei'}
PHRASE = re.compile(r'[^\W_][\w\u0300-\u036f]*')
NUMBERS = {'sete', 'quatro', 'cinco', 'seis', 'oito', 'dez'}
POSTPARTS = ('rire', 'rojre', 'roire', 'janone', 'ire')
# Terminações que a conversão deixou soltas: memuã awera, rawsukatu aβ.
FRAGMENTS = {'awera', 'awama', 'aβ', 'aβo', 'ʔeɨma', 'ʔɨma', 'saβa', 'ukar', 'ukari', 'βaʔe'}
END = '.?!;:'
NOMINAL = {'n', 'pron', 'propn', 'num', 'det', 'obl'}
ARGUMENT = {'nsubj', 'obj', 'obl', 'nmod', 'appos', 'vocative'}
PRED = {'fin', 'nfoc', 'pred'}


class Tok:
    """Uma palavra sintática. `an` é a leitura escolhida; `alt`, as formas alternativas do texto."""

    def __init__(self, form, cands, misc=None):
        self.form, self.cands, self.misc = form, cands, misc or {}
        self.an, self.head, self.rel = None, None, '_'
        self.space, self.mwt = True, None

    kind = property(lambda s: s.an.kind)
    feats = property(lambda s: s.an.feats)


def A(cost, upos, xpos, lemma, feats, kind):
    return M.A(cost, upos, xpos, lemma, feats, kind, False, False, '-', kind == 'n')


def guess(form):
    """Palavra sem radical conhecido: só a classe, pela forma, com custo alto e sem lema."""
    w = form.lower()
    out = [A(3., 'NOUN', 'n', '_', {}, 'n')]
    if re.match(r'(aj|ere|oj|pej|oro|as|os|naj|noj|toj|taj|eres)', w):
        out.append(A(2.7, 'VERB', 'v', '_', {}, 'fin'))
    if re.search(r'(βo|pa)$', w):
        out.append(A(2.8, 'VERB', 'v', '_', {'VerbForm': 'Ger'}, 'ger'))
    if re.search(r'ramo$', w):
        out.append(A(2.7, 'NOUN', 'n', '_', {'Case': 'Tra'}, 'obl'))
    if re.search(r'[^aeiouɨ]eme$|reme$', w):
        out.append(A(2.7, 'NOUN', 'n', '_', {'Mood': 'Sub'}, 'sub'))
    if re.search(r'pe$', w):
        out.append(A(2.9, 'NOUN', 'n', '_', {'Case': 'Loc'}, 'obl'))
    if re.search(r'βaʔe$', w):
        out.append(A(2.6, 'NOUN', 'n', '_', {'Nomzr': 'Rel'}, 'n'))
    return out


def readings(form, question, initial, raw=False):
    """Leituras de uma forma, incluídas as palavras portuguesas e latinas."""
    w = form.lower()
    if form.isdigit() or w in NUMBERS:
        return [A(0., 'NUM', 'num', w, {'NumType': 'Card'}, 'num')]
    if FOREIGN.search(w):
        if form[0].isupper() and (not initial or w in TITLES or re.search('^(mari|jes|crist|ped|pau|joã)', w)):
            return [A(0., 'PROPN', 'propn', form, {}, 'propn')]
        if raw and not form[0].isupper():
            return [A(4., 'X', '_', '_', {}, 'x')]
        lemma = w[:-1] if re.search('(eus|os|as|eis)$', w) and len(w) > 3 else w
        return [A(.5, 'NOUN', 'n', lemma, {}, 'n')]
    out = list(M.analyse(w, question))
    if raw:
        out = [a._replace(cost=a.cost + 1.) for a in out if a.cost < .5]
    if w == 'aβa' or w == 'aβape':                                 # quem? na pergunta, pessoa no resto (6.2)
        noun = A(-.7 if not question or not initial else .3, 'NOUN', 'n', 'aβa', {}, 'n')
        return [noun, *out] if w == 'aβa' else out
    if w == 'pe' and question and not initial:                     # partícula interrogativa solta (6.2)
        out.append(A(-.6, 'PART', 'prcl', 'pe', {'Int': 'Yes'}, 'part'))
    if w in ('tupã', 'tupana'):
        return [A(-.4, 'PROPN', 'propn', 'Tupã', {}, 'propn')]
    if form[0].isupper() and not initial:
        out.append(A(1.2, 'PROPN', 'propn', form, {}, 'propn'))
    return out + (guess(form) if not raw else [A(4., 'X', '_', '_', {}, 'x')])


# --- segmentação em palavras ------------------------------------------------------------------------

JOINED = {'ikoʔara': 3, 'koʔara': 2, 'tupãtaʔɨra': 4, 'tupãraʔɨra': 4, 'tupãsɨ': 4, 'aʔejanerese': 3}


def split_post(form):
    """iʔarire → iʔar + ire (posposição escrita junto, 7.4); iko ʔara, Tupã taʔɨra."""
    w = form.lower()
    if w in JOINED:
        k = JOINED[w]
        return form[:k], form[k:], readings(form[:k], False, False)
    if w in M.CLOSED or len(w) < 5:
        return None
    for post in POSTPARTS:
        if w.endswith(post) and len(w) - len(post) > 1:
            b = form[:-len(post)]
            if (post == 'ire') == M.is_v(b[-1].lower()):
                continue
            cands = [a for a in M.analyse(b.lower()) if a.upos in ('NOUN', 'VERB') and a.cost < 1.2]
            if cands and not any(a.cost < .3 for a in M.analyse(w)):
                return b, post, cands
    return None


def tokenize(text):
    """Texto na ortografia do livro, com as marcas da conversão, em palavras sintáticas."""
    raw = [(m[0], m.start(), m.end()) for m in TOKEN.finditer(text)]
    toks, start = [], True
    for i, (t, a, b) in enumerate(raw):
        ahead = next((x[0] for x in raw[i:] if x[0] in END), '')
        question = ahead == '?'
        space = b >= len(text) or text[b].isspace()
        if t[0] == '{':
            forms = [x.strip() for x in t[1:-1].split('|') if x.strip()]
            best = [(f, readings(f, question, start)) for f in forms]
            best.sort(key=lambda x: min(c.cost for c in x[1]))
            tok = Tok(best[0][0], best[0][1], {'Alt': ','.join(f for f, _ in best[1:])})
        elif t[0] == '⟨':
            form = t[1:-1].strip()
            tok = Tok(form, readings(form, question, start, raw=True), {'Orth': '1618'})
        elif not t[0].isalnum():
            tok = Tok(t, [A(0., 'PUNCT', 'punct', t, {}, 'punct')])
        else:
            parts = split_post(t)
            if parts:
                x, post, cands = parts
                tok = Tok(x, cands)
                tok.mwt = t
                toks.append(tok)
                tok = Tok(post, readings(post, question, False))
            else:
                tok = Tok(t, readings(t, question, start))
        tok.space = space
        toks.append(tok)
        abbreviation = t == '.' and i and raw[i - 1][0] in ('S', 'P', 'D')
        start = t in END and not abbreviation or start and not t[0].isalnum()
        if abbreviation and len(toks) > 1:                          # S. Pedro: uma só palavra com o ponto
            toks.pop()
            toks[-1].form += '.'
            toks[-1].cands = [A(0., 'PROPN', 'propn', toks[-1].form, {}, 'propn')]
            toks[-1].space, start = space, False
    return rejoin(toks)


def rejoin(toks):
    """Palavras partidas pela conversão (`moasɨaβ o`): a segunda parte vira `goeswith` da primeira."""
    i = 0
    while i < len(toks) - 1:
        a, b = toks[i], toks[i + 1]
        if a.form[0].isalpha() and b.form[0].isalpha() and not (a.mwt or b.mwt or a.misc or b.misc) \
                and a.cands[0].kind not in ('propn', 'goes') and not FOREIGN.search((a.form + b.form).lower()):
            ca, cb = (min(c.cost for c in t.cands) for t in (a, b))
            fragment = b.form in FRAGMENTS
            if max(ca, cb) >= 2.5 or fragment:
                joined = M.analyse((a.form + b.form).lower())
                if joined and joined[0].cost < (1. if fragment else .7):
                    a.cands = [c._replace(cost=c.cost + .5) for c in joined]
                    a.misc['Join'] = a.form + b.form
                    b.cands = [A(0., 'X', '_', '_', {}, 'goes')]
                    i += 1
        i += 1
    return toks


# --- escolha da leitura pelo contexto ----------------------------------------------------------------

def pair(a, b):
    """Custo de `b` depois de `a` (None no começo ou depois de pontuação)."""
    left = a.kind if a else None
    nominal = left in NOMINAL or left in ('pred', 'nfoc') and a.upos == 'NOUN'
    c = 0.
    if b.lemma == 'eʔɨmeβe':                                       # vem depois de nome ou de verbo
        return 0.
    if b.kind == 'adp':
        return -.3 if nominal else .2 if left in ('ger', 'fin') else .8
    if b.feats.get('Rel') == 'Cont' and 'Person[psor]' not in b.feats and b.kind != 'pp':
        c += -.35 if nominal else 1.2
    if b.kind == 'ger' and b.trans and b.free:
        c += -.15 if nominal else .3 if left is None else .1
    if b.kind == 'nfoc' and b.free and not nominal:
        c += .6
    if left in ('num', 'det') and b.kind in ('n', 'obl'):
        c -= .15
    if left == 'pron' and b.kind == 'pred' and b.free:
        c -= .1
    if b.kind == 'part' and b.lemma == 'ruã' and a and a.feats.get('Polarity') == 'Neg':
        c -= .5
    if b.kind == 'n' and b.trans and b.free and not b.deriv and left is None:
        c += .1
    return c


def choose(toks):
    """Viterbi sobre as leituras; a pontuação interrompe o contexto."""
    paths = [(0., [], None)]
    for t in toks:
        if t.cands[0].kind in ('punct', 'goes'):
            new = []
            for cost, seq, last in paths:
                new.append((cost, seq + [t.cands[0]], None if t.cands[0].kind == 'punct' else last))
            paths = [min(new, key=lambda p: p[0])]
            continue
        paths = [min(((cost + c.cost + pair(last, c), seq + [c], c) for cost, seq, last in paths),
                     key=lambda p: p[0]) for c in t.cands]
    for t, a in zip(toks, min(paths, key=lambda p: p[0])[1]):
        t.an = a


# --- dependências --------------------------------------------------------------------------------------

def attach(t, head, rel):
    t.head, t.rel = head, rel


def chunk(seg):
    """Relações dentro do sintagma: posposição, genitivo, demonstrativo, quantificador (7.6, 8)."""
    words = [t for t in seg if t.kind != 'goes']
    adj = {}
    for a, b in zip(seg, seg[1:]):
        adj[id(a)] = b
    n = len(words)

    def nxt(i):
        return words[i + 1] if i + 1 < n and words[i].kind != 'punct' and words[i + 1].kind != 'punct' else None

    # nomes próprios e títulos
    for i, t in enumerate(words):
        u = nxt(i)
        if u and t.head is None and u.kind == 'propn' and t.kind in ('propn', 'n'):
            if t.form.lower().rstrip('.') in TITLES:
                attach(t, u, 'compound')
            elif t.an.lemma == 'Tupã' and u.form == 'Espírito':
                attach(u, t, 'flat')
            elif t.kind == 'propn' and t.an.lemma != 'Tupã' and u.an.lemma != 'Tupã':
                attach(u, t if t.rel != 'flat' else t.head, 'flat')
    # genitivo e argumento contíguo: o dependente precede o núcleo (4.3.2, 8.5, 9.6)
    for i, t in enumerate(words):
        u = nxt(i)
        if not u or t.head is not None and t.rel != 'flat' or t.kind not in ('n', 'pron', 'propn', 'det', 'num'):
            continue
        src = t.head if t.rel == 'flat' else t
        if src.head is not None:
            continue
        f = u.feats
        contiguous = f.get('Rel') == 'Cont' and 'Person[psor]' not in f and u.kind not in ('adp', 'pp')
        bare = u.an.free and u.an.rel not in ('-', '') and u.kind in ('n', 'obl', 'nfoc', 'sub', 'ger')
        tuba = u.an.rel == 't' and f.get('Rel') == 'NCont' and t.kind == 'propn'
        if not (contiguous or bare or tuba):
            continue
        if t.kind == 'det' and not contiguous or t.kind == 'num':
            continue
        if t.kind == 'pron' and t.an.lemma in ('amõ', 'opaβ', 'paβẽ', 'amoae', 'opaβejẽ') and not contiguous:
            continue
        if bare and not contiguous and u.kind == 'ger' and not u.an.trans:
            continue
        if u.kind in ('nfoc', 'sub', 'ger') or u.kind == 'pred' and u.an.trans:
            rel = 'obj' if u.an.trans else 'nsubj'
        else:
            rel = 'nmod'
        attach(src, u, rel)
    # determinantes, numerais e quantificadores
    for i, t in enumerate(words):
        if t.head is not None or t.kind not in ('det', 'num', 'pron'):
            continue
        quant = t.kind == 'pron' and t.feats.get('PronType') in ('Ind', 'Tot')
        if t.kind == 'pron' and not quant:
            continue
        rel = {'det': 'det', 'num': 'nummod', 'pron': 'nmod'}[t.kind]
        u, p = nxt(i), words[i - 1] if i and words[i - 1].kind != 'punct' else None
        post = t.an.lemma in ('jaβiʔõ', 'tetiruã', 'paβẽ')
        ok_u = u and u.kind in ('n', 'obl', 'propn') and u.head is not t
        ok_p = p and p.kind in ('n', 'propn') and p.head is None
        if ok_u and not post:
            attach(t, u, rel)
        elif ok_p:
            attach(t, p, rel)
        elif u and u.kind in ('pron', 'det', 'num') and u.head is None and not post:
            attach(t, u, rel)
    # oração relativa com -βaʔe depois do nome (10.3.2)
    for i, t in enumerate(words):
        p = words[i - 1] if i else None
        if t.head is None and t.feats.get('Nomzr') == 'Rel' and p and p.kind in ('n', 'propn') and p.head is None:
            attach(t, p, 'acl')
    # posposições
    for i, t in enumerate(words):
        if t.kind != 'adp' or t.head is not None:
            continue
        p = words[i - 1] if i and words[i - 1].kind != 'punct' else None
        while p is not None and p.head is not None and p.rel in ('det', 'nummod', 'nmod', 'acl', 'flat') and before(p.head, p):
            p = p.head
        if p is not None and p.kind in NOMINAL | {'ger', 'nfoc', 'pred', 'fin'} and p.head is None:
            clause = p.kind in ('ger', 'nfoc', 'fin')
            attach(t, p, 'mark' if p.an.upos == 'VERB' else 'case')
            p.pp = 'advcl' if clause else 'obl'


def before(a, b):
    return a.i < b.i


def segment(seg):
    """Constrói a árvore de um trecho entre sinais fortes de pontuação e devolve a raiz."""
    for t in seg:
        t.pp = None
    chunk(seg)
    words = [t for t in seg if t.kind not in ('punct', 'goes')]
    if not words:
        return None
    commas = [t.i for t in seg if t.kind == 'punct']

    def dist(a, b):
        lo, hi = sorted((a.i, b.i))
        return hi - lo + 4 * sum(lo < c < hi for c in commas)

    free = [t for t in words if t.head is None]
    preds = [t for t in free if t.kind in PRED and not t.pp]
    say = [t for t in free if t.an.lemma == 'ʔi' and t.an.upos == 'VERB']
    main = next((t for t in preds if t.kind == 'fin' and t.an.lemma != 'ʔi'), None) \
        or next((t for t in preds if t.kind == 'nfoc'), None) \
        or next((t for t in preds if t.kind == 'fin'), None) or next(iter(preds), None)
    # o verbo dizer rege a fala que o precede (10.2.2)
    if say and say[-1] is not main:
        s = say[-1]
        inner = [t for t in preds if t is not s and before(t, s) and t not in say]
        frame = inner and inner[0].feats.get('Person', inner[0].feats.get('Person[subj]')) == '3' and len(inner) > 1
        if any(t.feats.get('PronType') == 'Int' for t in words if before(t, s)) and s.kind == 'ger':
            pass                                                   # marã eʔipe ase ... ojaβo?
        elif s.kind == 'fin' and inner and before(inner[0], s) and s is not main:
            attach(inner[0], s, 'ccomp')
            main = s
        elif s.kind == 'ger' and frame:
            attach(inner[1], s, 'ccomp')
        elif s.kind == 'ger' and inner:
            attach(inner[0], s, 'ccomp')
            main = s
    if main is None:
        order = [t for t in free if t.kind in ('ger', 'sub') and not t.pp]
        nominal = [t for t in free if t.kind in ('n', 'propn', 'pron', 'num', 'det') and not t.pp]
        if order and order[-1].an.lemma == 'ʔi' or order and not nominal:
            main = order[0] if order[0].kind == 'ger' or len(order) == 1 else order[-1]
            if main.an.lemma != 'ʔi' and order[-1].an.lemma == 'ʔi':
                main = order[-1]
        elif nominal:
            main = nominal[0]
            chunk1 = [t for t in nominal if not any(nominal[0].i < c < t.i for c in commas)]
            if len(chunk1) > 1 and nominal[0].kind in ('pron', 'det', 'propn'):   # predicação equativa (5.5)
                main = chunk1[1]
        elif order:
            main = order[0]
        else:
            rank = {'obl': 0, 'pp': 1, 'adv': 2, 'intj': 3}
            main = min(free, key=lambda t: (0 if t.pp else rank.get(t.kind, 4), t.i)) if free else words[0]
    main.head, main.rel = 0, 'root'
    heads = [t for t in words if t.kind in PRED | {'ger', 'sub'} and (t.kind in PRED or t.an.upos in ('VERB', 'NOUN'))
             and t.rel not in ('nmod', 'nummod', 'det')]
    if main not in heads:
        heads.append(main)
    strong = [t for t in heads if t is main or t.kind in PRED]

    def nearest(t, pool, after=False):
        pool = [h for h in pool if h is not t and not below(h, t)]
        return min(pool, key=lambda h: (dist(t, h) + (0 if before(t, h) == after else .5), h.i)) if pool else main

    last_nominal = None
    for t in words:                                                # predicados dependentes primeiro
        if t.head is not None or t not in heads:
            continue
        if t.kind == 'ger':                                        # cossubordinação (10.2.3)
            left = [h for h in strong if before(h, t)]
            h = left[-1] if left and not below(left[-1], t) else nearest(t, strong)
            series = h.kind == t.kind and h.an.trans and t.an.trans and before(h, t) and 'ʔi' not in (h.an.lemma, t.an.lemma)
            attach(t, h, 'conj' if series else 'advcl')            # missa raʔaŋa, sacramento meʔeŋa: gerúndios em série
        elif t.kind == 'sub' or t.pp == 'advcl':                   # -reme, rire, janone (10.2.2)
            attach(t, nearest(t, strong, after=True), 'advcl')
        else:
            cc = any(x.kind == 'cc' and x.i == t.i - 1 for x in words)
            attach(t, main, 'conj' if cc and before(main, t) else 'parataxis')
    for t in words:
        if t.head is not None:
            continue
        k = t.kind
        if t.pp == 'obl' or k in ('obl', 'pp'):
            attach(t, nearest(t, heads), 'obl')
        elif k in ('n', 'propn', 'pron', 'det', 'num'):
            prev = next((x for x in reversed(words) if x.i < t.i), None)
            if prev is not None and prev.kind == 'cc':
                left = [x for x in words if x.i < prev.i and x.kind in ('n', 'propn', 'pron') and x is not t]
                if left:
                    attach(t, left[-1], 'conj')
                    continue
            argument(t, nearest(t, heads, after=True), words, commas, main)
        elif t.an.lemma in ('βerameʔĩ', 'rameʔĩ'):                             # oβeβeβo βerameʔĩ, como que voando
            p = next((x for x in reversed(words) if x.i < t.i and x.kind not in ('part', 'adp', 'adv')), None)
            p = p if p is not None and not below(p, t) else nearest(t, heads)
            if p.an.upos != 'VERB':                                # miape βerameʔĩ, como pão
                t.an = t.an._replace(upos='ADV', xpos='adv')
            attach(t, p, 'xcomp' if t.an.upos == 'VERB' else 'advmod')
        elif k == 'adv':
            if t.an.lemma in ('βe', 'aβe', 'jõ', 'ete') and t.i and words[0] is not t:
                p = next(x for x in reversed(words) if x.i < t.i)
                if p.kind in NOMINAL | PRED | {'ger', 'sub', 'adv', 'pp'} and not below(p, t):
                    attach(t, p, 'advmod')
                    continue
            attach(t, nearest(t, heads, after=True), 'advmod')
        elif k == 'cc':
            right = next((x for x in words if x.i > t.i and x.rel == 'conj'), None) or \
                next((x for x in words if x.i > t.i and x.kind not in ('part', 'adv')), main)
            attach(t, right if not below(right, t) else main, 'cc')
        elif k == 'part':
            rel = M.CLOSED.get(t.form.lower(), {}).get('deprel', 'discourse')
            p = next((x for x in reversed(words) if x.i < t.i), None)
            if t.an.lemma in ('e', 'jẽ', 'ae', 'ruã', 'te') and p is not None and p.i == t.i - 1 and not below(p, t) \
                    and p.kind != 'part':
                attach(t, p, rel)
            else:
                attach(t, nearest(t, strong), rel)
        elif k == 'intj':
            attach(t, main, 'discourse')
        elif k == 'adp':
            attach(t, nearest(t, heads), 'obl')
        else:
            attach(t, main, 'dep')
    return main


def below(node, top):
    """`node` está na subárvore de `top`?"""
    seen = 0
    while isinstance(node, Tok) and seen < 200:
        if node is top:
            return True
        node, seen = node.head, seen + 1
    return False


def argument(t, h, words, commas, main):
    """Função de um sintagma nominal livre. A ordem é flexível, com preferência por SOV (5.6)."""
    parted = any(min(t.i, h.i) < c < max(t.i, h.i) for c in commas)
    if h.kind not in PRED | {'ger', 'sub'}:                        # sentença sem predicado verbal
        attach(t, h, 'conj' if parted and before(h, t) else 'nsubj' if before(t, h) else 'appos')
        return
    taken = {x.rel for x in words if x.head is h}
    person = h.feats.get('Person', h.feats.get('Person[subj]', '3'))
    imperative = h.feats.get('Mood') == 'Imp'
    if t.kind == 'pron' and t.feats.get('PronType') == 'Prs' and 'nsubj' not in taken:
        attach(t, h, 'nsubj')
    elif parted and (person != '3' or imperative) and t.kind == 'propn':
        attach(t, h, 'vocative')
    elif not h.an.trans or h.kind == 'pred':
        attach(t, h, 'nsubj' if 'nsubj' not in taken and person == '3' else 'obl')
    elif h.kind in ('nfoc', 'sub', 'ger') and 'obj' in taken:
        attach(t, h, 'nsubj' if 'nsubj' not in taken else 'obl')
    elif person != '3' or imperative:
        attach(t, h, 'obj' if 'obj' not in taken else 'obl')
    else:
        others = [x for x in words if x is not t and x.head is None and x.kind in ('n', 'propn', 'pron')
                  and not getattr(x, 'pp', None) and abs(x.i - h.i) < 6]
        subject = t.an.lemma in ('Tupã', 'aβa', 'ase') or t.kind == 'propn' or bool(others) and before(t, h)
        if subject and 'nsubj' not in taken:
            attach(t, h, 'nsubj')
        else:
            attach(t, h, 'obj' if 'obj' not in taken else 'nsubj' if 'nsubj' not in taken else 'obl')


def parse(toks, rework=None):
    """Anota uma lista de palavras; os trechos depois do primeiro ligam-se à raiz por `parataxis`.

    `rework` pode corrigir os núcleos antes de a pontuação ser ligada (é o que os poemas usam)."""
    choose(toks)
    for i, t in enumerate(toks):
        t.i, t.head, t.rel = i, None, '_'
    segs, cur = [], []
    for t in toks:
        cur.append(t)
        if t.kind == 'punct' and t.form in END:
            segs.append(cur)
            cur = []
    segs.append(cur)
    root = None
    for seg in segs:
        r = segment(seg) if seg else None
        if r is None:
            continue
        if root is None:
            root = r
        else:
            attach(r, root, 'parataxis')
    if root is None:
        root = toks[0]
        root.head, root.rel = 0, 'root'
    for i, t in enumerate(toks):
        if t.kind == 'goes':
            attach(t, next(x for x in reversed(toks[:i]) if x.kind != 'goes'), 'goeswith')
    lift(toks)
    projective(toks)
    one_each(toks)
    labels(toks)
    if rework:
        rework(toks)
        root = next(t for t in toks if t.head == 0)
    reviewed(toks)
    punctuate(toks, root)
    return toks


def reviewed(toks):
    """Classes que dependem do núcleo, como o autor as anotou no lote 1."""
    for t in toks:
        if not isinstance(t.head, Tok):
            continue
        noun = t.head.an.upos in ('NOUN', 'PROPN')
        if t.an.lemma == 'opaβ' and t.an.upos == 'PRON' and t.feats.get('Intens') and t.rel == 'nmod' and noun:
            t.an = t.an._replace(upos='DET', xpos='det')           # opakatu maʔe, todas as coisas
        elif t.an.lemma == 'eʔɨmeβe' and t.rel == 'case':          # depois de nome; depois de verbo é SCONJ
            t.an = t.an._replace(upos='ADV', xpos='adv', feats={**t.feats, 'Polarity': 'Neg', 'Priv': 'Yes'})


def lift(toks):
    """Posposições, determinantes e conjunções não têm dependentes no UD: eles sobem para o núcleo."""
    for t in toks:
        while isinstance(t.head, Tok) and t.head.rel in ('case', 'mark', 'det', 'cc') and t.rel != 'goeswith':
            t.head = t.head.head
            if t.rel in ('nmod', 'nummod', 'det') and t.head.an.upos == 'VERB':
                t.rel = 'obl'


def projective(toks):
    """Um arco que cruza outros sobe até o primeiro núcleo que domina tudo o que está no meio."""
    words = [t for t in toks if t.kind != 'punct']
    for _ in range(len(words)):
        bad = [t for t in words if isinstance(t.head, Tok) and isinstance(t.head.head, Tok) and any(
            min(t.i, t.head.i) < x.i < max(t.i, t.head.i) and not below(x, t.head) for x in words)]
        if not bad:
            return
        t = min(bad, key=lambda t: abs(t.i - t.head.i))
        t.head = t.head.head


def one_each(toks):
    """No UD, cada predicado tem um só sujeito e um só objeto, e o `conj` segue o primeiro termo."""
    seen = set()
    for t in toks:
        if t.rel in ('nsubj', 'obj'):
            if (id(t.head), t.rel) in seen:
                t.rel = 'obl' if t.head.kind in PRED | {'ger', 'sub'} else 'nmod'
            seen.add((id(t.head), t.rel))
        elif t.rel == 'conj' and t.i < t.head.i:
            t.rel = 'parataxis'


def labels(toks):
    """Os números que contam os itens de uma lista (`1.`, `2.`) ligam-se por `dep` ao item que vem depois."""
    for i, t in enumerate(toks[:-2]):
        if not t.form.isdigit() or toks[i + 1].form != '.' or t.head == 0 or any(x.head is t for x in toks):
            continue
        item = next((x for x in toks[i + 2:] if x.kind != 'punct'), None)
        while item is not None and isinstance(item.head, Tok) and item.head.i > i:
            item = item.head
        if item is not None and not below(item, t):
            attach(t, item, 'dep')


def chain(t):
    out = []
    while isinstance(t, Tok) and not any(t is x for x in out):
        out.append(t)
        t = t.head
    return out


def punctuate(toks, root):
    """Liga cada sinal ao núcleo mais alto que não cruza outros arcos."""
    words = [t for t in toks if t.kind != 'punct']
    for i, t in enumerate(toks):
        if t.kind != 'punct' or t is root:
            continue
        left = next((x for x in reversed(toks[:i]) if x.kind != 'punct'), None)
        right = next((x for x in toks[i + 1:] if x.kind != 'punct'), None)
        spanning = [x.head for x in words if isinstance(x.head, Tok) and min(x.i, x.head.i) < i < max(x.i, x.head.i)]
        best, cost = root, None
        for h in chain(left)[::-1] + chain(right)[::-1]:
            up = chain(h)
            crossed = sum(not any(d is x for x in up) for d in spanning)
            crossed += sum(min(i, h.i) < x.i < max(i, h.i) and not below(x, h) for x in words)
            if cost is None or crossed < cost:
                best, cost = h, crossed
        attach(t, best, 'punct')


def confidence(t):
    if t.kind in ('punct', 'goes'):
        return ''
    if t.an.cost >= 2 or t.an.upos == 'X' or 'Orth' in t.misc:
        return 'baixa'
    others = [c for c in t.cands if c.upos != t.an.upos or c.lemma != t.an.lemma]
    margin = min((c.cost for c in others), default=9) - t.an.cost
    return 'media' if t.an.cost > .6 or margin < .15 or t.misc else 'alta'


def rows(toks):
    out = []
    for i, t in enumerate(toks):
        a = t.an
        feats = M.allowed(a.feats, a.upos)
        if i + 1 < len(toks) and toks[i + 1].rel == 'goeswith' and t.rel != 'goeswith':
            feats['Typo'] = 'Yes'
        misc = dict(t.misc)
        conf = confidence(t)
        if conf in ('baixa', 'media'):
            misc['Conf'] = conf
        if not t.space and i < len(toks) - 1 and not t.mwt and not (i and toks[i - 1].mwt):
            misc['SpaceAfter'] = 'No'
        if t.mwt:
            nospace = '' if toks[i + 1].space or i + 2 >= len(toks) else 'SpaceAfter=No'
            out.append([f'{i + 1}-{i + 2}', t.mwt] + ['_'] * 7 + [nospace or '_'])
        head = 0 if t.head == 0 else t.head.i + 1
        text = '|'.join(f'{k}={v}' for k, v in sorted(misc.items())) or '_'
        out.append([str(i + 1), t.form, a.lemma, a.upos, a.xpos, M.feats_text(feats), str(head), t.rel, '_', text])
    return out


def surface(toks):
    out = ''
    for i, t in enumerate(toks):
        if i and toks[i - 1].mwt:
            out += ' ' if t.space else ''
            continue
        out += (t.mwt or t.form) + (' ' if t.space and not t.mwt else '')
    return ' '.join(out.split())


# --- arquivo ---------------------------------------------------------------------------------------------

def reader(sid, table, done):
    """Aplica a leitura de `catecismo-leitura.tsv`. Se o texto mudou depois dela, ficam só as regras."""
    def rework(toks):
        before_it = [(t.head, t.rel, t.an) for t in toks]
        try:
            for a in table[sid]:
                if a['token'] == '0':
                    continue
                t = toks[int(a['token']) - 1]
                if t.form != a['form']:
                    raise ValueError(f'{a["token"]} é {t.form}, não {a["form"]}')
                attach(t, toks[int(a['head']) - 1] if a['head'] != '0' else 0, a['deprel'])
                if a['deprel'] == 'goeswith':                      # o resto de uma palavra partida
                    t.an = A(0., 'X', '_', '_', {}, 'goes')
                elif a['upos']:
                    t.an = t.an._replace(upos=a['upos'], xpos=XPOS[a['upos']])
            for t in toks:                                         # goeswith não tem dependentes
                while isinstance(t.head, Tok) and t.head.rel == 'goeswith' and t.kind != 'punct':
                    t.head = t.head.head
            if sum(t.head == 0 for t in toks) != 1 or any(chain(t)[-1].head != 0 for t in toks if t.kind != 'punct'):
                raise ValueError('a árvore ficou sem raiz única ou com um ciclo')
            for t in toks:                                         # quem depende de um nome é nmod
                if t.rel == 'obl' and t.head.an.upos in ('NOUN', 'PROPN', 'PRON') and t.head.rel in ARGUMENT:
                    t.rel = 'nmod'
            done.add(sid)
        except (ValueError, IndexError) as e:
            print(f'catecismo-leitura.tsv: {sid} precisa de nova leitura: {e}', file=sys.stderr)
            for t, (t.head, t.rel, t.an) in zip(toks, before_it):
                pass
    return rework


def automatic(adjust=False):
    """As sentenças automáticas do catecismo, como listas de palavras."""
    found = []
    build(found, adjust)
    return found


def build(found=None, adjust=True):
    table, done = defaultdict(list), set()
    for a in C.read_tsv(READING) if adjust and READING.exists() else ():
        table[a['sent_id']].append(a)
    units = [u for u in C.read_tsv(C.UNITS) if not u['dup_of']]
    spelling = {s['section']: s['spelling'] for s in C.read_tsv(C.SECTIONS)}
    links = [r for r in C.read_tsv(C.CATECHISM / 'treebank-links.tsv') if r['status'] != 'rejeitado']
    gold = {s.get('sent_id'): book_text.sentence(s) for s in C.read_conllu(C.TREEBANK)}
    covering = defaultdict(list)
    for r in links:
        for x in r['unit_ids'].split():
            covering[x].append((gold[r['sent_id']], len(r['unit_ids'].split())))
    kept = {s.get('sent_id'): s for s in C.read_conllu(OUT) if s.get('annotation') == 'revisado'} if OUT.exists() else {}
    out = []
    for u in units:
        if u['id'] in kept:
            out.append(kept[u['id']])
            continue
        cover = covering[u['id']]
        text, status, origin = book_text.unit(u, spelling[u['section']], [s for s, _ in cover], [n for _, n in cover])
        text = C.strip_speaker(text)
        meta = [('sent_id', u['id'])]
        extra = [('speaker', u['speaker'])] if u['speaker'] else []
        extra += [('text_orig', C.strip_speaker(u['text_source']))]
        extra += [(k, u[k]) for k in ('text_por', 'text_eng') if u[k]]
        if cover:
            extra.append(('treebank_id', ' '.join(s.get('sent_id') for s, _ in cover)))
        if origin == 'treebank':
            s = cover[0][0]
            extra += [(k, s.get(k)) for k in ('text_por', 'text_eng') if s.get(k) and not u[k]]
            if s.get('text_por_status') and not u['text_por']:
                extra.append(('text_por_status', s.get('text_por_status')))
            meta += [('text', s.get('text')), *extra, ('text_status', status), ('annotation', 'treebank')]
            out.append(C.Sentence(meta, s.rows))
            continue
        if not text:                                               # ainda na grafia de 1618
            text, status = C.strip_speaker(u['text_source']), 'fonte'
        toks = parse(tokenize(text), reader(u['id'], table, done) if u['id'] in table else None)
        if found is not None:
            found.append((u['id'], toks))
        if status == 'fonte':
            for t in toks:
                if t.kind != 'punct':
                    t.misc['Orth'] = '1618'
        if re.search('[{⟨]', text):
            extra.insert(0, ('text_marked', text))
        for t in toks:
            t.form = unicodedata.normalize('NFC', t.form)
        extra = [(k, unicodedata.normalize('NFC', v)) for k, v in extra]
        meta += [('text', surface(toks)), *extra, ('text_status', status), ('annotation', 'automatico')]
        if u['id'] in done:
            meta.append(('syntax', 'lida'))
        out.append(C.Sentence(meta, potar.split(rows(toks))[0]))
    return out


def known_forms(text):
    """`poemas-formas.tsv` e `cartas-formas.tsv`: leituras dadas caso a caso, que não valem para os outros textos."""
    table = defaultdict(dict)
    for r in C.read_tsv(M.RULES / f'{text}-formas.tsv'):
        reading = M.A(.7, r['upos'], r['xpos'], r['lemma'], M.feats_dict(r['feats']), r['kind'], r['trans'] == 'vt',
                      'Nomzr' in r['feats'], '-', False)
        for sid in r['sents'].split() or ['']:
            table[r['form']][sid] = reading
    return table


def with_forms(sid, toks, table):
    """Troca as leituras das palavras que estão na tabela; a forma exata vale mais que a minúscula."""
    for t in toks:
        for form in (t.form, t.form.lower()):
            reading = table[form].get(sid) or table[form].get('') if form in table else None
            if reading:
                t.cands = [reading]
                t.misc.pop('Join', None)
                break
    return toks


def apposition(toks):
    """No verso, os nomes que se seguem sem posposição são quase sempre vocativos ou apostos do anterior."""
    names, last = [t for t in toks if t.an.kind in ('n', 'propn')], {}
    for t in names:
        h = t.head
        if not isinstance(h, Tok) or getattr(t, 'pp', None):
            continue
        if t.rel == 'nsubj' and h.feats.get('Mood') == 'Imp':
            t.rel = 'vocative'
        elif t.rel in ('obl', 'conj', 'vocative') and not (t.rel == 'conj' and any(x.kind == 'cc' for x in toks)):
            before_it = last.get(id(h)) or (h if h.an.kind in ('n', 'propn') and h.i < t.i else None)
            if before_it is not None:
                attach(t, before_it, 'appos')
                continue
        last[id(h)] = t


def adjuster(sid, table, used, name='poemas'):
    """Aplica as correções de `poemas-ajustes.tsv` ou `cartas-ajustes.tsv`; a forma tem de conferir com a palavra."""
    def rework(toks):
        if name == 'poemas':
            apposition(toks)
        for t in toks:
            for a in table.get((sid, str(t.i + 1)), ()):
                if a['form'] != t.form:
                    sys.exit(f'{name}-ajustes.tsv: {sid} {t.i + 1} é {t.form}, não {a["form"]}')
                attach(t, toks[int(a['head']) - 1] if a['head'] != '0' else 0, a['deprel'])
                used.add((sid, a['token']))
        if sum(t.head == 0 for t in toks) != 1 or any(chain(t)[-1].head != 0 for t in toks if t.kind != 'punct'):
            sys.exit(f'{name}-ajustes.tsv: a árvore de {sid} ficou sem raiz única ou com um ciclo')
    return rework


def build_poems():
    """Uma sentença por período. As que a treebank já tem recebem a árvore feita à mão."""
    links = {r['sentence']: r['treebank_ids'].split() for r in C.read_tsv(C.POEM_LINKS)}
    gold = {s.get('sent_id'): book_text.sentence(s) for s in C.read_conllu(C.TREEBANK)}
    old = C.read_conllu(C.POEM_TREES) if C.POEM_TREES.exists() else []
    kept = {s.get('sent_id'): s for s in old if s.get('annotation') == 'revisado'}
    table, used, periods, out = defaultdict(list), set(), defaultdict(list), []
    forms = known_forms('poemas')
    for a in C.read_tsv(M.RULES / 'poemas-ajustes.tsv'):
        table[a['sent_id'], a['token']].append(a)
    for v in C.read_tsv(C.VERSES):
        if v['sentence']:
            periods[v['sentence']].append(v)
    for sid, verses in periods.items():
        if sid in kept:
            out.append(kept[sid])
            continue
        text = ' '.join(v['text_book'] for v in verses)
        first, last = verses[0]['verse'], verses[-1]['verse']
        meta = [('sent_id', sid)]
        extra = [('verses', first if first == last else f'{first}-{last}'), ('source_ref', f'p. {verses[0]["page"]}')]
        status = 'revisado' if all(v['status'] == 'revisado' for v in verses) else 'automatico'
        if sid in links:
            s = gold[links[sid][0]]
            meta += [('text', s.get('text')), *extra, ('text_verses', text), ('treebank_id', ' '.join(links[sid])),
                     ('text_status', status), ('annotation', 'treebank')]
            out.append(C.Sentence(meta, s.rows))
            continue
        toks = parse(with_forms(sid, tokenize(text), forms), adjuster(sid, table, used))
        for t in toks:
            t.form = unicodedata.normalize('NFC', t.form)
        meta += [('text', surface(toks)), *extra, ('text_status', status), ('annotation', 'automatico')]
        out.append(C.Sentence(meta, potar.split(rows(toks))[0]))
    stale = [k for k in table if k not in used and k[0] not in kept]
    if stale:
        sys.exit(f'poemas-ajustes.tsv: palavras que não existem: {stale[:5]}')
    return out


def build_letters():
    """Uma sentença por frase das cartas. A que tem par exato na treebank recebe a árvore feita à mão."""
    gold = {s.get('sent_id'): book_text.sentence(s) for s in C.read_conllu(C.TREEBANK)}
    kept = {s.get('sent_id'): s for s in C.read_conllu(C.LETTER_TREES) if s.get('annotation') == 'revisado'} if C.LETTER_TREES.exists() else {}
    table, used, lines, out = defaultdict(list), set(), defaultdict(list), []
    forms = known_forms('cartas')
    for a in C.read_tsv(M.RULES / 'cartas-ajustes.tsv'):
        table[a['sent_id'], a['token']].append(a)
    for r in C.read_tsv(C.LETTER_LINES):
        lines[r['sentence']].append(r)
    sentences = C.read_tsv(C.LETTER_SENTENCES)
    covers = Counter(x for s in sentences for x in s['treebank_ids'].split())
    for s in sentences:
        sid, rs, ids = s['id'], lines[s['id']], s['treebank_ids'].split()
        if sid in kept:
            out.append(kept[sid])
            continue
        text = ' '.join(r['text_book'] for r in rs)
        extra = [('text_orig', ' '.join(r['text_source'] for r in rs)), ('text_por', s['text_por']), ('source_ref', f'p. {rs[0]["page"]}')]
        if ids:
            extra.append(('treebank_id', ' '.join(ids)))
        status = 'revisado' if all(r['status'] == 'revisado' for r in rs) else 'automatico'
        if len(ids) == 1 and covers[ids[0]] == 1:
            g = gold[ids[0]]
            same = len(PHRASE.findall(g.get('text'))) == len(PHRASE.findall(text))     # cada palavra da carta tem a sua na árvore
            if same and SequenceMatcher(None, C.skeleton(g.get('text')), C.skeleton(text), autojunk=False).ratio() >= book_text.MIN_WHOLE:
                meta = [('sent_id', sid), ('text', g.get('text')), *extra, ('text_letter', text), ('text_status', status), ('annotation', 'treebank')]
                out.append(C.Sentence(meta, g.rows))
                continue
        toks = parse(with_forms(sid, tokenize(text), forms), adjuster(sid, table, used, 'cartas'))
        for t in toks:
            t.form = unicodedata.normalize('NFC', t.form)
        meta = [('sent_id', sid), ('text', surface(toks)), *extra, ('text_status', status), ('annotation', 'automatico')]
        out.append(C.Sentence(meta, potar.split(rows(toks))[0]))
    stale = [k for k in table if k not in used and k[0] not in kept]
    if stale:
        sys.exit(f'cartas-ajustes.tsv: palavras que não existem ou têm árvore da treebank: {stale[:5]}')
    return out


# --- avaliação ----------------------------------------------------------------------------------------------

def evaluate(source=None, show=0):
    """Compara as regras com a anotação feita à mão, sobre as mesmas palavras."""
    c, errs, conf = Counter(), Counter(), Counter()
    for s in C.read_conllu(C.TREEBANK):
        if source and s.get('source') != source:
            continue
        g = book_text.sentence(s).words
        question = {i: next((r[1] for r in g[i:] if r[1] in END), '') == '?' for i in range(len(g))}
        toks, start = [], True
        for i, r in enumerate(g):
            if r[3] == 'PUNCT':
                toks.append(Tok(r[1], [A(0., 'PUNCT', 'punct', r[1], {}, 'punct')]))
            else:
                toks.append(Tok(r[1], readings(r[1], question[i], start)))
            start = r[1] in END
        parse(toks)
        for t, r in zip(toks, g):
            if r[3] == 'PUNCT':
                continue
            head = 0 if t.head == 0 else t.head.i + 1
            c['n'] += 1
            c['upos'] += t.an.upos == r[3]
            if r[2] != '_' and 'lemma' not in dict(x.split('=', 1) for x in r[9].split('|') if '=' in x).get('Auto', ''):
                c['lemma_n'] += 1
                c['lemma'] += t.an.lemma.lower() == r[2].lower()
            gf = {f for f in r[5].split('|') if f != '_'}
            pf = {f'{k}={v}' for k, v in M.allowed(t.feats, t.an.upos).items()}
            c['ftp'] += len(gf & pf)
            c['fg'] += len(gf)
            c['fp'] += len(pf)
            c['uas'] += str(head) == r[6]
            c['las'] += str(head) == r[6] and t.rel == r[7]
            cf = confidence(t)
            conf[cf, 'n'] += 1
            conf[cf, 'upos'] += t.an.upos == r[3]
            if t.an.upos != r[3]:
                errs[f'{r[1]} {r[3]}→{t.an.upos}'] += 1
    f1 = 2 * c['ftp'] / (c['fg'] + c['fp'])
    res = {'palavras': c['n'], 'UPOS': c['upos'] / c['n'], 'lema': c['lemma'] / c['lemma_n'], 'traços F1': f1,
           'UAS': c['uas'] / c['n'], 'LAS': c['las'] / c['n']}
    return res, errs, conf


def main():
    M.load()
    if '--eval' in sys.argv:
        for source in ('araujo', None):
            res, _, _ = evaluate(source)
            print(source or 'todas', ' '.join(f'{k} {v:.1%}' if isinstance(v, float) else f'{k} {v}' for k, v in res.items()))
        return
    for path, builder in ((OUT, build), (C.POEM_TREES, build_poems), (C.LETTER_TREES, build_letters)):
        text, name = '\n'.join(map(str, builder())) + '\n', path.relative_to(C.ROOT)
        if '--check' in sys.argv:
            if not path.exists() or path.read_text(encoding='utf-8') != text:
                sys.exit(f'{name} desatualizado: rode scripts/preannotate.py')
            print(f'{name} em dia.')
            continue
        path.write_text(text, encoding='utf-8')
        print(name, Counter(s.get('annotation') for s in C.read_conllu(path)))


if __name__ == '__main__':
    main()
