"""O dicionário tirado da gramática de Ferraz Gerardi (2023), para a página do site e para a ficha das palavras.

`dicionario/verbetes.tsv` traz só o que alguém escreveu: a classe, o sentido em português e as formas do verbete. Os
exemplos, as glosas em inglês, as páginas dos exemplos e os relacionais atestados saem de
`corpus/gramatica-gerardi/examples.tsv` cada vez que o site é gerado.
"""
import re
from collections import Counter, defaultdict

import common as C

CONTENT = ['NOUN', 'VERB', 'ADJ']
WORD = ['PRON', 'DET', 'ADV', 'NUM']
# Classes do verbete e as classes da treebank em que ele pode ser a palavra analisada.
CLASSES = {
    'nome': CONTENT + ['ADV'], 'nome predicativo': CONTENT + ['ADV'], 'verbo transitivo': CONTENT, 'verbo intransitivo': CONTENT,
    'nome próprio': ['PROPN'], 'pronome': WORD, 'demonstrativo': WORD, 'quantificador': WORD + CONTENT, 'numeral': ['NUM', 'DET', 'PRON'],
    'interrogativo': WORD, 'advérbio': ['ADV', 'PART', 'SCONJ'], 'posposição': ['ADP', 'ADV', 'SCONJ'], 'partícula': ['PART', 'ADV', 'INTJ', 'SCONJ'],
    'conjunção': ['CCONJ', 'SCONJ', 'ADV', 'ADP'], 'interjeição': ['INTJ', 'PART'], 'prefixo': ['PART'], 'sufixo': ['PART', 'ADV'],
    'clítico': ['PART'], 'circunfixo': ['PART']}
STATUSES = ('proposta', 'revisado')
MAX_EXAMPLES = 12
RELATIONAL = re.compile(r'^R[1-4]?$')


def morphemes(ex):
    """[(morfema, glosa)] de um exemplo, na ordem."""
    out = []
    for s, g in zip(ex['seg'].split(), ex['gloss'].split()):
        out += zip(re.split('[-=]', s.lower()), re.split('[-=]', g))
    return out


def forms(entry):
    """{morfema: glosas aceitas, ou None para qualquer uma}"""
    if entry['formas'] == '-':
        return {}
    given = entry['formas'] or entry['verbete'].lower()
    pairs = [f.partition(':') for f in given.split()]
    return {f: set(g.split(',')) if g else None for f, _, g in pairs}


def lemmas(entry):
    return [] if entry['lema'] == '-' else (entry['lema'] or entry['verbete']).split()


def anchor(entry):
    return entry['verbete'].replace(' ', '_') + (f'.{entry["hom"]}' if entry['hom'] else '')


# Glosas dos exemplos com erro de digitação ou cortadas: não se mostram no verbete.
TYPOS = {'becasue', 'perso', 'exe', 'son VOC'}


def senses(text):
    """Os sinônimos e as palavras mais longas de um sentido, para saber se dois sentidos já se repetem."""
    pieces = {x.strip(' ?!') for x in re.split(r'[;:,()]', text.lower())} - {''}
    return pieces | {w for w in re.findall(r'\w+', text.lower()) if len(w) > 3}


def pick(found, wanted):
    """Exemplos em ordem: primeiro um de cada glosa, dos mais curtos para os mais longos."""
    found = sorted(found, key=lambda f: (abs(len(f[0]['text'].split()) - 3), len(f[0]['text'])))
    first, seen = [], set()
    for ex, gloss in found:
        if gloss not in seen:
            seen.add(gloss)
            first.append(ex['id'])
    rest = [ex['id'] for ex, _ in found]
    return list(dict.fromkeys(first + rest))[:wanted]


def build(counts):
    """(verbetes, exemplos citados, {lema: números dos verbetes}). `counts` é {lema: frases por arquivo}."""
    index, examples = defaultdict(list), {}
    for ex in C.read_tsv(C.GRAMMAR / 'examples.tsv'):
        examples[ex['id']] = ex
        ms = morphemes(ex)
        for i, (m, g) in enumerate(ms):
            before = ms[i - 1] if i else ('', '')
            index[m].append((ex, g, before[0] if RELATIONAL.match(before[1]) else ''))
    entries, by_lemma, used, ids = [], defaultdict(list), set(), set()
    for r in C.read_tsv(C.DICTIONARY):
        where = f'dicionario/verbetes.tsv, {r["verbete"]}'
        if r['classe'] not in CLASSES or r['status'] not in STATUSES or not r['glosa']:
            raise ValueError(f'{where}: classe, status ou glosa inválidos')
        if anchor(r) in ids:
            raise ValueError(f'{where}: verbete repetido; numere os homônimos em `hom`')
        ids.add(anchor(r))
        accepted, found, english, relational = forms(r), [], Counter(), Counter()
        for m, glosses in accepted.items():
            for ex, g, rel in index.get(m, ()):
                if glosses is None or g in glosses:
                    found.append((ex, g))
                    if not re.match(r'^[^a-z]*$', g) or g == 'I':
                        english[g.replace('.', ' ')] += 1
                    if rel:
                        relational[rel] += 1
        if r['formas'] not in ('', '-') and not found or not found and not r['ingles']:
            raise ValueError(f'{where}: nenhum exemplo com essas formas, e a coluna `ingles` está vazia')
        chosen = pick(found, MAX_EXAMPLES)
        used.update(chosen)
        pages = sorted({int(p) for p in r['paginas'].split(',') if p} | {int(ex['page']) for ex, _ in found})
        entry = {'id': anchor(r), 'v': r['verbete'], 'c': r['classe'], 'u': CLASSES[r['classe']], 'g': r['glosa'].split('|'), 'p': pages[:8]}
        names = list(dict.fromkeys([g for g, _ in english.most_common()] + ([r['ingles']] if r['ingles'] else [])))
        names = [n for n in names if n not in TYPOS]
        for key, val in (('h', r['hom']), ('r', r['relacional']), ('e', names), ('mp', len(pages) > 8), ('x', chosen),
                         ('nx', len({ex['id'] for ex, _ in found})), ('n', r['nota']), ('ok', int(r['status'] == 'revisado')),
                         ('a', [x for x in ('r', 's', 't', 'i', 'm') if relational[x]] if 'fixo' not in r['classe'] else ''),
                         ('m', {f: sorted(g) if g else 0 for f, g in accepted.items() if index.get(f)} if chosen else ''),
                         ('k', [[k, *counts[k]] for l in lemmas(r) if (k := l if l in counts else l.lower()) in counts])):
            if val:
                entry[key] = val
        for l in lemmas(r):
            by_lemma[l].append(len(entries))
        entries.append(entry)
    cited = {i: [int(e['page']), e['text'], e['seg'], e['gloss'], e['trans'], e['ref']] for i, e in examples.items() if i in used}
    return entries, cited, dict(by_lemma)


def other_senses(gloss, entries):
    """Sentidos do glossário que os verbetes não têm."""
    known = set().union(*(senses(g) for e in entries for g in e['g'])) if entries else set()
    return [s for s in gloss.split('|') if s and not senses(s) & known]
