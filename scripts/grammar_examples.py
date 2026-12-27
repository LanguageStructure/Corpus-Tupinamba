#!/usr/bin/env python3
"""Converte os exemplos glosados da gramática de Ferraz Gerardi (2023) em árvores de dependência.

    python scripts/grammar_examples.py            regrava treebank/gramatica.conllu
    python scripts/grammar_examples.py --check    falha se o arquivo estiver desatualizado

`corpus/gramatica-gerardi/examples.tsv` traz o texto, a segmentação, a glosa e a tradução de cada exemplo. A classe, o
lema e os traços de cada palavra saem da glosa do autor. Os núcleos e as relações saem das regras de `preannotate.py`,
aplicadas a essa leitura única, e de `treebank/regras/gramatica-ajustes.tsv`, com as correções feitas caso a caso.
Uma árvore com `# annotation = revisado` nunca é regravada.
"""
import re
import sys

import book_text
import common as C
import morph as M
import potar
import preannotate as P

SOURCE = C.GRAMMAR / 'examples.tsv'
FIXES = M.RULES / 'gramatica-ajustes.tsv'
OUT = C.GRAMMAR_TREES

# Etiquetas que o livro escreve de mais de um modo.
SAME = {'2.IMP.SG': '2SG.IMP', '2sg.imp': '2SG.IMP', '1sg': '1SG', '1PLEXCL': '1PL.EXCL', '1PL.IN': '1PL.INCL',
        '1PL.INCL.CORF': '1PL.INCL', '2SG.PL': '2PL', '2PL.IMP': '2PL.IMP', '3corf': '3CORF', 'COREF': 'CORF',
        'CAU': 'CAUS', 'CAUS.SOC': 'SCAU', 'SC': 'SCAU', 'CC': 'SCAU', 'MID': 'RFLX', 'PSTN': 'PST', 'PASN': 'PST',
        'PAST': 'PST', 'PASTN': 'PST', 'FUTN': 'FUT', 'EMPH': 'INTS', 'INTENS': 'INTS', 'GOOD': 'INTS', 'ITER': 'RED',
        'REDM': 'RED', 'EPNT': 'EPEN', 'SUBJ': 'IRR', 'CLM': 'IRR', 'NEG.FUT': 'NEG', 'NEG.IMP': 'NEG',
        'ANTIPHUM': 'ANTIP', 'ANTIPantp': 'ANTIP', '∅': 'REF', 'DEV.PAS': 'RES', '2': '2SG'}
SETS = {'1SG': M.P(1, 'Sing'), '2SG': M.P(2, 'Sing'), '1PL.INCL': M.P(1, 'Plur', 'In'), '1PL.EXCL': M.P(1, 'Plur', 'Ex'),
        '2PL': M.P(2, 'Plur'), '3': M.P(3), '1': M.P(1, 'Sing')}
ACT = {'oro': {'Person[subj]': '1', 'Person[obj]': '2', 'Number[obj]': 'Sing'},
       'opo': {'Person[subj]': '1', 'Person[obj]': '2', 'Number[obj]': 'Plur'}}
TAG = re.compile(r'^(R[1-4]?|REF|NEG|HORT|[A-Z][A-Z.]+|[123][A-Z.]*[A-Z]|[123]|Q|1\.ACT.*|1A\.2PL|1SG\.2SG)$')
LEXICAL = {'I', 'WH', 'WHAT', 'DEM', 'PRON', 'PRO', 'POSP', 'INTJ', 'ADV', 'CONJ', 'PRCL', 'PTCL', 'MOD', 'EXCL', 'BECAUSE',
           'WITH'}                                                 # maiúsculas que são glosa de palavra, não de afixo
# Palavras que não estão em fechadas.tsv.
WORDS = {'ju': ('PART', 'ju', 'Case=Voc|Speech=Woman'), 'pako': ('PART', 'pako', '_'), 'nane': ('ADV', 'nane', '_'),
         'koβaʔe': ('PRON', 'koβaʔe', 'PronType=Dem'), 'wĩ': ('PRON', 'wĩ', 'PronType=Dem'), 'ikoβaʔe': ('PRON', 'koβaʔe', 'PronType=Dem'),
         'wɨ': ('INTJ', 'wɨ', '_'), 'ãwa': ('PRON', 'ãwa', 'PronType=Dem'), 'rea': ('PART', 'reʔa', 'Speech=Man'),
         'pʲã': ('PART', 'pʲã', '_'), 'ahẽ': ('PRON', 'ahẽ', 'PronType=Dem'), 'ahẽpe': ('PRON', 'ahẽ', 'Case=Dat|PronType=Dem'),
         'wɨrɨβo': ('ADP', 'wɨrɨβo', '_'), 'ʔaŋa': ('PRON', 'ʔaŋ', 'Case=Ref|PronType=Dem'), 'teʔijẽne': ('PART', 'teʔijẽ', '_'),
         'enete': ('PRON', 'ene', 'Foc=Yes|Number=Sing|Person=2|PronType=Prs'), 'jepi': ('ADV', 'jepi', 'AdvType=Temp'),
         'beʔĩ': ('ADV', 'βeʔĩ', '_'), 'apɨ': ('ADV', 'apɨ', '_'), 'umanĩ': ('ADV', 'umanĩ', '_'), 'mewue': ('ADV', 'mewe', '_'),
         'kɨβõ': ('ADV', 'kɨβõ', '_'), 'komã': ('ADV', 'komã', '_'), 'koromõ': ('ADV', 'koromõ', 'AdvType=Temp'),
         'koɨte': ('ADV', 'koʔɨte', 'AdvType=Temp'), 'kuwepe': ('ADV', 'kʷepe', '_'), 'jei': ('ADV', 'jei', 'AdvType=Temp'),
         'korinone': ('ADV', 'kori', 'AdvType=Temp|Tense=Fut'), 'jaβiõ': ('DET', 'jaβiʔõ', 'PronType=Tot'),
         'jabiʔõ': ('DET', 'jaβiʔõ', 'PronType=Tot'), 'tetirwã': ('DET', 'tetiruã', 'PronType=Ind'), 'tirwã': ('ADV', 'tirwã', '_'),
         'ajekatu': ('ADV', 'ajekatu', '_'), 'akʷejme': ('ADV', 'akʷejme', 'AdvType=Temp'), 'aʔu': ('ADV', 'aʔu', '_'),
         'aʔerire': ('ADV', 'aʔerire', 'AdvType=Temp'), 'ja': ('ADV', 'ja', '_'), 'jape': ('ADV', 'ja', 'Int=Yes'), 'aŋa': ('PRON', 'aŋ', 'PronType=Dem'),
         'apo': ('PRON', 'apo', 'PronType=Dem'), 'iaŋa': ('PRON', 'iaŋ', 'Case=Ref|PronType=Dem'),
         'eβokweja': ('PRON', 'eβokʷej', 'Case=Ref|PronType=Dem'), 'mojerunɨk': ('NUM', 'mojoiruɲɨk', 'NumType=Card'),
         'quatro': ('NUM', 'quatro', 'NumType=Card'), 'mokõja': ('NUM', 'mokõj', 'Case=Ref|NumType=Card'),
         'imokõja': ('NUM', 'mokõj', 'Case=Ref|NumType=Ord|Rel=NCont'), 'mosapɨra': ('NUM', 'mosapɨr', 'Case=Ref|NumType=Card'),
         'namosapɨr': ('NUM', 'mosapɨr', 'NumType=Card|Polarity=Neg'), 'momosapɨr': ('NUM', 'mosapɨr', 'NumType=Card|Voice=Cau'),
         'mokõmokõjsɨk': ('NUM', 'mokõj', 'NumType=Dist'), 'ojepeĩomβe': ('PRON', 'ojepeĩomβe', 'PronType=Ind'),
         'jõpipo': ('ADV', 'jõ', 'Int=Yes'), 'pane': ('PRON', 'opaβ', 'PronType=Tot|Tense=Fut'), 'paβ': ('PRON', 'opaβ', 'PronType=Tot'),
         'opakatumbaʔe': ('PRON', 'opaβ', 'Intens=Yes|PronType=Tot'), 'umãmepe': ('ADV', 'umã', 'Int=Yes|PronType=Int'),
         'umãpe': ('ADV', 'umã', 'Int=Yes|PronType=Int'), 'erimaʔepe': ('ADV', 'erimaʔe', 'Int=Yes|PronType=Int'), 'βerameʔi': ('VERB', 'βerameʔĩ', '_'),
         'taʔa': ('NOUN', 'taʔa', 'Case=Voc'), 'teʔikatu': ('VERB', 'eʔikatu', 'Mood=Per|Person=3'), 'nopaβi': ('VERB', 'opaβ', 'Person=3|Polarity=Neg'),
         'nase': ('PRON', 'ase', 'Polarity=Neg|PronType=Prs'), 'rete': None, 'imoʔa': None}
XPOS = {'PART': 'prcl', 'PRON': 'pron', 'ADV': 'adv', 'INTJ': 'intj', 'ADP': 'posp', 'DET': 'dem', 'NUM': 'num', 'NOUN': 'n', 'VERB': 'v'}
# Modificadores que se juntam ao verbo depois do radical, sem mudar o lema.
MODIFIER = {'jepe', 'aiβ', 'atã', 'aʔu', 'aʔuβ', 'moʔaŋ', 'marŋatu', 'pɨrɨb', 'aŋajpaβ', 'βerameʔĩ', 'eta'}


def tag(g):
    return SAME.get(g, g)


def pieces(seg, gloss):
    """[(morfema, etiqueta, separador depois)]"""
    seps = re.findall(r'[-=]', seg) + ['']
    out = [(m.strip(), tag(g.strip()), s) for m, g, s in zip(re.split(r'[-=]', seg), re.split(r'[-=]', gloss), seps)]
    affix = {'reme': 'IRR', 'eme': 'IRR', 'pe': 'LOC'}             # sufixos que a glosa chama só de POSP
    return out[:1] + [(m, affix.get(m, g) if g == 'POSP' else g, s) for m, g, s in out[1:]]


# Radicais que o livro escreve sem a consoante final, ou em outra forma.
FULL = {'apʲa': 'apʲar', 'aŋajpa': 'aŋajpaβ', 'awsu': 'awsuβ', 'eka': 'ekar', 'maraʔa': 'maraʔar', 'mena': 'menar',
        'karai': 'karaiβ', 'pota': 'potar', 'ju': 'ur', 'jur': 'ur', 'tu': 'ur', 'u': 'ur', 'su': 'suβ',
        'kuwaβ': 'kʷaβ', 'mosaŋ': 'posaŋ', 'osaŋ': 'posaŋ', 'm.osaŋ': 'posaŋ', 'wapɨk': 'apɨk', 'memɨra': 'memɨr',
        'membɨr': 'memɨr', 'okɨ': 'ok', 'roβjar': 'eroβjar', 'roβja': 'eroβjar', 'eroβiar': 'eroβjar',
        'saβeɨpo': 'saβeɨpor', 'aʔu': 'aʔuβ', 'jã': 'jan', 'jãn': 'jan', 'krusa': 'cruz', 'tup': 'juβ', 'uw': 'uβ',
        'm.ɨtar': 'ɨtar', 'etãma': 'etam', 'ejɨtɨk': 'ejtɨk', 'eja(r': 'ejar', 'po(r': 'por', 'ɨ(βa)': 'ɨβ',
        'aɨr': 'aʔɨr', 'aʔɨra': 'aʔɨr', 'mojerunɨk': 'mojoiruɲɨk', 'mokõ': 'mokõj', 'mosapɨ': 'mosapɨr',
        'apɨaβa': 'apɨaβ', 'etama': 'etam', 'jara': 'jar', 'oka': 'ok', 'ʔara': 'ʔar', 'ʔaŋa': 'ʔaŋ',
        'ajaŋa': 'ajaŋ', 'ajãŋa': 'ajaŋ', 'era': 'er', 'ɨβɨtiŋa': 'ɨβɨtiŋ', 'kup': 'kuβ', 'kʷaβe': 'kʷaβ',
        'jewasema': 'jewasem', 'moraseja': 'morasej', 'puʔama': 'puʔam', 'okɨpa': 'okɨβ', 'sẽ': 'sem', 'ʔa': 'ʔar',
        'amɨ̃j': 'amũj', 'ãŋ': 'ʔaŋ', 'ʔãŋ': 'ʔaŋ', 'kajẽm': 'kajem', 'mojãŋ': 'mojaŋ', 'meʔẽŋ': 'meʔeŋ',
        'mĩm': 'mim', 'ɨβakɨ': 'ɨβak', 'aʔiβ': 'aiβ', 'aɨβ': 'aiβ', 'aŋaipaβ': 'aŋajpaβ', 'epiak': 'epʲak',
        'eitɨk': 'ejtɨk', 'itɨkɨ': 'ejtɨk', 'e)mi': 'emi', 'arijama': 'arijam', 'arijãm': 'arijam',
        'jeβɨri': 'jeβɨr', 'apʲaβ': 'apɨaβ', 'enup': 'enuβ', 'upi': 'upir', 'upiri': 'upir', 'ʔãj': 'ãj',
        'iasoʔi': 'asoʔi', 'mbaʔe': 'maʔe', 'w': 'ʔu', 'ʃuʔu': 'suʔu', 'koriteʔĩ': 'koriteĩ', 'oβake': 'oβak',
        'moβɨ': 'moβɨr', 'wereko': 'ereko'}


def lookup(root, cats=()):
    """O radical em radicais.tsv: a forma exata, a de FULL ou a outra grafia da semivogal."""
    r = root.lower()
    for v in (FULL.get(r, r), r, r.replace('ʲ', 'j'), r.replace('ʷ', 'w'), r.replace('w', 'ʷ'), r.replace('j', 'ʲ')):
        hits = [h for h in M.ROOTS.get(v, ()) if not cats or h[0] in cats]
        if hits:
            return v, sorted(hits, key=lambda h: h[4])[0]
    return None, None


def grammatical(form, gloss, question, nominal=False):
    """Leitura de palavra gramatical (fechadas.tsv) ou de posposição, com os clíticos."""
    w = form.lower()
    cands = [a for a in M._analyse(w, question) if a.kind not in ('n', 'pred', 'nfoc', 'fin', 'ger', 'sub', 'obl', 'loc')
             or a.lemma in ('ʔi', 'eʔikatu')]
    cands = [a for a in cands if a.cost < 1.2]
    return cands[0] if cands else None


def analyse(form, seg, gloss, question):
    ps = pieces(seg, gloss)
    tags = [g for _, g, _ in ps]
    if WORDS.get(form.lower()) and not (form.lower() == 'ʔaŋa' and 'soul' in gloss):
        upos, lemma, feats = WORDS[form.lower()]
        return P.A(0., upos, XPOS[upos], lemma, M.feats_dict(feats), 'fin' if upos == 'VERB' else 'n' if upos == 'NOUN' else M.KIND[upos])
    if ps[0][0].lower() in ('maʔe', 'mbaʔe', 'maʔemaʔe') and set(tags[1:]) <= {'Q', 'FOC', 'WH'} and (len(ps) > 1 or gloss in ('what', 'WH')):
        feats = {'PronType': 'Int', **({'Int': 'Yes'} if 'Q' in tags else {}), **({'Foc': 'Yes'} if 'FOC' in tags else {})}
        return P.A(0., 'PRON', 'pron', 'maʔe', feats, M.KIND['PRON'])
    if gloss == 'OBL' and form == 'jepe' or gloss == 'PRON' and form == 'jepe':
        return P.A(0., 'PRON', 'pron', 'jepe', {'Number': 'Sing', 'Person': '2', 'PronType': 'Prs'}, M.KIND['PRON'])
    roots = [i for i, (m, g, _) in enumerate(ps) if not TAG.match(g) or g in LEXICAL]
    roots = [i for i in roots if i == roots[0] or not (ps[i][1] in ('PRCL', 'POSP', 'really', 'certainly', 'after'))]
    if not roots:                                                  # ʃe=∅-ram, n-o-i-mo-ete-i: o sufixo é o radical
        roots = [i for i, g in enumerate(tags) if g in ('INTS', 'FUT', 'PST') and ps[i][0] != 'ne'][:1]
    root_gloss = [ps[i][1] for i in roots]
    closed = None if form.lower() in WORDS else grammatical(form, gloss, question)
    inflected = any(g in SETS or g.endswith(('CORF', '.IMP')) or g in ('REF', 'NFOC', 'GER', 'TRSL', 'HORT', 'NMLZREL', 'R1', 'R2', 'R3', 'R4')
                    for g in tags)
    adposition = closed is not None and closed.upos == 'ADP'
    if closed is not None and (not inflected or adposition or closed.upos == 'PRON' and closed.kind == 'pp'
                               or closed.lemma in ('ʔi', 'eʔikatu') and 'NFOC' not in tags
                               or closed.upos == 'PRON' and not set(tags) & {'REF', 'NFOC', 'GER'} and not any(t[:1] == 'R' for t in tags)):
        if not (closed.lemma == 'aβa' and 'man' in root_gloss):
            return closed
    if len(ps) == 1 and not form.lower().startswith(('aja', 'ajã')) and (form[0].isupper() and gloss[0].isupper() or gloss in ('Jesus', 'God')) and not TAG.match(gloss):
        return P.A(0., 'PROPN', 'propn', form, {}, 'propn')
    if root_gloss and root_gloss[0] == 'God' and len(roots) == 1 and ps[roots[0]][0].lower().startswith('tup') \
            and 'CAUS' not in tags and 'TRSL' not in tags and not any(t in SETS or t == 'R2' for t in tags):
        return P.A(0., 'PROPN', 'propn', 'Tupã', {'Int': 'Yes'} if 'Q' in tags else {}, 'propn')
    if not roots:
        return None

    feats, kind, subject, possessor, derived = {}, None, None, False, False
    first, last = roots[0], roots[-1]
    final = ps[last][1]                                            # want.GER, son.VOC
    head = ps[last][0]
    names = [ps[i][0] for i in roots]
    _, hit = lookup(head)
    cat = hit[0] if hit else None
    has_object = False
    for i, (m, g, sep) in enumerate(ps):
        before = i < first
        if g == 'HORT':
            feats['Mood'] = 'Per'
        elif g == 'NEG':
            feats['Polarity'] = 'Neg'
        elif g in ('2SG.IMP', '2PL.IMP') and before:
            subject = SETS[g[:-4]]
            feats['Mood'] = 'Imp'
        elif re.match(r'1\.ACT|1A\.2PL|1SG\.2SG', g):
            feats.update(ACT[m.lower()])
            kind = 'fin'
        elif g in SETS and before and (sep == '=' or m.lower() in ('ʃe', 'ne', 'ore', 'jane') and i + 1 < len(ps)
                                       and ps[i + 1][1][:1] == 'R'):
            feats.update(M.bracket(SETS[g], 'psor'))
            possessor = True
        elif g in SETS and before:
            subject = SETS[g]
        elif g.endswith('CORF') and before:
            subject = SETS.get(g[:-4]) if 'GER' in ' '.join(tags) else None
            if subject is None:
                feats['Reflex'] = 'Yes'
                possessor = True
        elif g in ('R1', 'R') and m and m != '∅':
            if subject is not None:
                has_object = True
            else:
                feats['Rel'] = {'s': 'NCont', 'i': 'NCont', 't': 'Hum'}.get(m, 'Cont')
        elif g == 'R1':
            feats.setdefault('_contiguous', 'Yes')
        elif g in ('R2', 'R3', 'R4'):
            if m == 'o':
                feats['Reflex'] = 'Yes'
                possessor = True
            elif subject is not None or any(t.endswith('.IMP') for t in tags):
                has_object = True
            elif m not in ('m', '∅', 'p.', 'm.'):
                feats['Rel'] = 'Hum' if g != 'R2' and m == 't' else 'Cont' if m == 'r' else 'NCont'
        elif g in ('CAUS', 'FAC'):
            feats['Voice'] = 'Cau'
        elif g == 'SCAU':
            feats['Voice'] = 'SCau'
        elif g == 'RFLX' and m != 'jo':
            feats['Reflex'] = 'Yes'
        elif g in ('RECP', 'RFLX'):
            feats['Voice'] = 'Rcp'
        elif g == 'ANTIP':
            feats['Voice'] = 'Antip'
        elif g in ('RES', 'DEVPASS'):
            feats['Nomzr'] = 'DevPass'
        elif g.startswith(('NMLZ', 'NMZL', 'HAB', 'DEV')) or g == 'REL':
            derived = True
            feats['Nomzr'] = 'DevPass' if m == 'emi' else 'Rel' if 'βaʔe' in m or 'baʔe' in m else 'Circ' if re.search(r'aβ?$|kaβ', m) else \
                'Hab' if 'βor' in m else 'Pas' if 'pɨr' in m else 'CCirc' if 'war' in m else 'Ag'
        elif g in ('PST', 'FUT'):
            feats['Tense'] = 'Past' if g == 'PST' else 'Fut'
        elif g == 'PRIV':
            feats.update(Polarity='Neg', Priv='Yes')
        elif g == 'REF' and m == 'a':
            feats['Case'] = 'Ref'
        elif g == 'TRSL':
            feats['Case'] = 'Tra'
        elif g in ('LOC', 'DAT', 'PERL') or g == 'POSP' and m in ('pe', 'βo'):
            feats['Case'] = {'LOC': 'Loc', 'DAT': 'Dat', 'PERL': 'Per', 'POSP': 'Loc'}[g]
        elif g == 'NFOC':
            feats['NonFoc'] = 'Yes'
        elif g == 'IRR' and m not in ('mo',):
            feats['Mood'] = 'Sub'
        elif g in ('OPT', 'IRR'):
            feats['Mood'] = 'Cnd'
        elif g == 'Q':
            feats['Int'] = 'Yes'
        elif g == 'FOC':
            feats['Foc'] = 'Yes'
        elif g == 'DIM':
            feats['Degree'] = 'Dim'
        elif g == 'AUG':
            feats['Degree'] = 'Aug'
        elif g == 'INTS':
            feats['Intens'] = 'Yes'
        elif g == 'PL':
            feats['Number'] = 'Plur'
        elif g == 'RED':
            feats['Aspect'] = 'Iter'
            feats['Red'] = M.reduplication(''.join(p[0] for p in ps))
    # radicais que são sufixo na anotação: -wasu, -katu, -ete, -eta
    keep = []
    for i in roots:
        m = ps[i][0]
        if i != first and m in ('wasu', 'usu', 'su'):
            feats['Degree'] = 'Aug'
        elif i != first and m in ('katu', 'ŋatu', 'ete'):
            feats['Intens'] = 'Yes'
        elif i != first and m == 'eta':
            feats['Number'] = 'Plur'
        elif i != first and m in ('βe', 'βejẽ', 'jeβɨr', 'jeβɨri'):
            if 'jeβɨr' in m:
                feats['Aspect'] = 'Iter'
        elif i != first and m in ('paβ', 'pa'):
            feats['Aspect'] = 'Compl'
        elif i != first and m in MODIFIER and (subject is not None or kind == 'fin' or 'GER' in ' '.join(tags) or 'NFOC' in tags):
            pass
        else:
            keep.append(i)
    nominal = tags.count('NMLZ') and tags[-1] == 'REF' and 'NMLZREL' not in tags and feats.get('Nomzr') != 'Rel'
    gerund = ('GER' in ' '.join(tags) or final.endswith('.GER')) and not nominal
    if nominal and subject is not None:                            # ore-poro-mojaŋ-aβ-wer-a: o prefixo é o possuidor
        feats.update(M.bracket(subject, 'psor'))
        subject, possessor = None, True
    want = len(keep) > 1 and ps[keep[-1]][0] in ('potar', 'pota')
    main = keep[-2] if want else keep[-1] if subject is not None or gerund or kind == 'fin' else keep[0]
    _, hit = lookup(ps[main][0], ('vt', 'vi') if subject is not None or gerund else ())
    if hit is None:
        _, hit = lookup(ps[main][0])
    lemma = hit[2] if hit else FULL.get(ps[main][0].lower(), ps[main][0].lower())
    if feats.get('Voice') == 'Cau' and lookup('mo' + ps[main][0])[1]:
        hit = lookup('mo' + ps[main][0])[1]
        lemma = hit[2]
    if hit is None and 'REF' not in tags and len(lemma) > 3 and lemma[-1] == 'a' and not M.is_v(lemma[-2]) and lookup(lemma[:-1])[1] \
            and subject is None:                                   # r-oka, sem o -a separado na glosa
        hit = lookup(lemma[:-1])[1]
        lemma = hit[2]
        feats.setdefault('Case', 'Ref')
    if 'RES' in tags or tags.count('NMLZ') and any(m == 'emi' for m, _, _ in ps):
        for v in ('emi' + lemma, 'emi' + re.sub('^p', 'm', lemma)):    # emireko, emimotar
            if lookup(v)[1]:
                lemma = v
                feats.pop('Nomzr', None)
                break
    if ps[main][0] in ('rur', 'rure'):                             # a-rur 'trazer' é o causativo comitativo de ur; jerure 'pedir'
        lemma, hit = ('ur', ('vt', 't')) if ps[main][0] == 'rur' else ('jerure', ('vi', '0'))
        feats.update({'Voice': 'SCau'} if lemma == 'ur' else {})
        if lemma == 'jerure':
            feats.pop('Reflex', None)
    if lemma == 'epʲak' and any(m == 'ukar' for m, _, _ in ps):
        lemma = 'epʲakukar'
    cat, rel = (hit[0], hit[1]) if hit else (None, '')
    others = [ps[i][0] for i in keep if i != main and not (want and i == keep[-1])]
    verbal = subject is not None or gerund or kind == 'fin'
    if others and verbal:
        feats['Incorp'] = 'Yes'
    elif others:
        lemma = lemma + ''.join(others)
    if verbal and len(others) == 1 and ps[last][0] in ('sej', 'ok') and lemma in ('sej', 'ʔɨ̃j'):
        lemma = 'ʔusej' if lemma == 'sej' else 'ʔok'
        if lemma == 'ʔusej':
            feats.pop('Incorp', None)
    if want:
        lemma += 'potar'
    trans = has_object or cat == 'vt' or feats.get('Voice') in ('Cau', 'SCau') or kind == 'fin'
    if feats.get('Voice') in ('Rcp', 'Antip') or feats.get('Reflex') and verbal:
        trans = False
    if gerund:
        feats.pop('Case', None)
    exhort = feats.get('Mood') == 'Per' and possessor and cat == 'vt' and subject is None
    if exhort:                                                     # ta-ʃe=∅-juka 'que me mate'
        person = {k: feats.pop(k) for k in ('Number[psor]', 'Person[psor]', 'Clusivity') if k in feats}
        feats.update({k.replace('psor', 'obj'): v for k, v in person.items()})
        feats['Person[subj]'] = '3'
        feats.pop('Rel', None)
        kind, trans = 'fin', True
    if 'NMLZREL' in tags or feats.get('Nomzr') == 'Rel':
        upos, kind = 'NOUN', 'obl' if 'Case' in feats and feats['Case'] != 'Ref' else 'n'
        if subject is not None:
            feats['Person'] = '3'
    elif gerund:
        upos, kind = 'VERB', 'ger'
        feats['VerbForm'] = 'Ger'
        if subject:
            feats.update(subject)
    elif subject is not None or kind == 'fin':
        upos, kind = 'VERB', 'fin'
        feats.pop('Case', None)
        if subject:
            feats.update(M.subject(subject, trans))
    else:
        upos = 'NOUN'
        case = feats.get('Case')
        kind = 'nfoc' if 'NonFoc' in feats else 'sub' if feats.get('Mood') == 'Sub' else 'obl' if case and case != 'Ref' \
            else 'n' if 'REF' in tags or not (possessor or 'Rel' in feats) else 'pred'
    contiguous = feats.pop('_contiguous', None)
    free = not any(k in feats for k in ('Rel', 'Reflex', 'Person', 'Person[psor]'))
    a = P.A(0., upos, {'NOUN': 'n', 'VERB': 'v'}[upos], lemma, feats, kind)
    return a._replace(trans=trans, deriv=derived, rel=rel or ('0' if contiguous else ''), free=free)


TOKEN = re.compile(r"[^\W_](?:[^\W_]|[\u0300-\u036f]|-(?=\w))*|\.{2,}|[^\w\s]")


def tokens(ex):
    """Palavras e sinais do texto, com a leitura que a glosa dá a cada palavra."""
    segs, glosses, k, out = ex['seg'].split(), ex['gloss'].split(), 0, []
    raw = list(TOKEN.finditer(ex['text']))
    for i, m in enumerate(raw):
        t = m[0]
        if not t[0].isalnum():
            tok = P.Tok(t, [P.A(0., 'PUNCT', 'punct', t, {}, 'punct')])
        else:
            question = next((x[0] for x in raw[i:] if x[0] in P.END), '') == '?'
            seg, gloss = segs[k], glosses[k]
            k += 1
            cut = re.search(r'-(r?ire)(=ne)?$', seg)               # iʔarire → iʔar + ire
            if cut and cut.start() > 1 and re.search(r'-(after|POSP)(=FUT)?$', gloss) and len(pieces(seg, gloss)) > 1 and not seg.startswith('aʔe-'):
                tail = re.search(r'r?ire(ne)?$', t)[0]
                first = P.Tok(t[:-len(tail)], [analyse(t[:-len(tail)], seg[:cut.start()], re.sub(r'-(after|POSP)(=FUT)?$', '', gloss), question)])
                first.mwt, first.space = t, True
                out.append(first)
                t = tail
                an = P.A(0., 'ADP', 'posp', 'rire', {'Tense': 'Fut'} if tail.endswith('ne') else {}, 'adp')
            elif re.match(r'(1SG|2SG)=([A-Z][a-z]+$|this-)', gloss):         # ʃePedro rawsume → ʃe + Pedro
                n = len(seg.split('=')[0])
                first = P.Tok(t[:n], [P.A(0., 'PRON', 'pron', {'1': 'ise', '2': 'ene'}[gloss[0]],
                                          {'Number': 'Sing', 'Person': gloss[0], 'PronType': 'Prs'}, M.KIND['PRON'])])
                first.mwt, first.space = t, True
                out.append(first)
                t = t[n:]
                an = analyse(t, seg.split('=', 1)[1], gloss.split('=', 1)[1], question)
            else:
                an = analyse(t, seg, gloss, question)
            tok = P.Tok(t, [an or P.A(0., 'X', '_', '_', {}, 'n')])
        tok.space = m.end() >= len(ex['text']) or ex['text'][m.end()].isspace()
        out.append(tok)
    if k != len(segs):
        raise ValueError(f"{ex['id']}: {k} palavras no texto e {len(segs)} na segmentação")
    return out


def adjuster(rows):
    """Aplica as correções de gramatica-ajustes.tsv a uma sentença."""
    def apply(toks):
        for r in rows:
            t = toks[int(r['token']) - 1]
            if t.form != r['form']:
                raise ValueError(f"{r['id']} {r['token']}: esperava {r['form']}, achei {t.form}")
            if r['head']:
                t.head, t.rel = (0 if r['head'] == '0' else toks[int(r['head']) - 1]), r['deprel']
    return apply


def reread(toks, rows):
    for r in rows:
        t = toks[int(r['token']) - 1]
        a = t.cands[0]
        if r['upos']:
            a = a._replace(upos=r['upos'], xpos=r['xpos'] or a.xpos)
        if r['lemma']:
            a = a._replace(lemma=r['lemma'])
        if r['feats']:
            a = a._replace(feats=M.feats_dict(r['feats']))
        t.cands = [a]


def overlaps():
    """Função que dá as sentenças da treebank que repetem um exemplo, ou três palavras seguidas dele."""
    def words(rows):
        return [C.skeleton(r[1]).replace(' ', '') for r in rows if r[3] != 'PUNCT']
    seen = {}
    for s in C.read_conllu(C.TREEBANK):
        w = words(book_text.sentence(s).words)
        for n in (2, 3):
            for i in range(len(w) - n + 1):
                seen.setdefault(tuple(w[i:i + n]), set()).add(s.get('sent_id'))

    def find(rows):
        w = words(rows)
        n = min(len(w), 3)
        return ' '.join(sorted(set().union(*(seen.get(tuple(w[i:i + n]), ()) for i in range(len(w) - n + 1))))) if n > 1 else ''
    return find


def build():
    M.load()
    overlap = overlaps()
    fixes = {}
    for r in C.read_tsv(FIXES) if FIXES.exists() else ():
        fixes.setdefault(r['id'], []).append(r)
    done = {s.get('sent_id'): s for s in (C.read_conllu(OUT) if OUT.exists() else ()) if s.get('annotation') == 'revisado'}
    out = []
    for ex in C.read_tsv(SOURCE):
        if f"gramatica-{ex['id']}" in done:                        # árvore conferida: não se refaz
            out.append(done[f"gramatica-{ex['id']}"])
            fixes.pop(ex['id'], None)
            continue
        toks, fx = tokens(ex), fixes.pop(ex['id'], [])
        reread(toks, fx)
        P.parse(toks, adjuster(fx))
        rows = P.rows(toks)
        for r in rows:
            r[9] = '|'.join(x for x in r[9].split('|') if not x.startswith('Conf=')) or '_'
        rows, _ = potar.split(rows)
        meta = [('sent_id', f"gramatica-{ex['id']}"), ('text', P.surface(toks)), ('text_seg', ex['seg']),
                ('text_gloss', ex['gloss']), ('text_eng', ex['trans']), ('source', 'gerardi-2023'),
                ('source_ref', f"p. {ex['page']}, ex. {ex['id']}" + (f" ({ex['ref']})" if ex['ref'] else '')),
                ('overlap', overlap(rows)), ('annotation', 'automatico')]
        out.append(C.Sentence([(k, v) for k, v in meta if v], rows))
    if fixes:
        raise ValueError(f'ajustes sem exemplo: {sorted(fixes)}')
    return out


def main():
    text = '\n'.join(map(str, build())) + '\n'
    if '--check' in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding='utf-8') != text:
            sys.exit(f'{OUT.name} desatualizado: rode scripts/grammar_examples.py')
        print(f'{OUT.name} em dia.')
        return
    OUT.write_text(text, encoding='utf-8')
    print(OUT.name, len(C.read_conllu(OUT)))


if __name__ == '__main__':
    main()
