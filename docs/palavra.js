/* Palavras clicáveis: cada palavra tupinambá abre uma ficha com a glosa, a análise e as ocorrências.
   Palavra.ligar(elementos, {id, trees}) liga um texto à sentença `id` de data/<trees>.json.
   Vários elementos podem dividir uma sentença, como os versos de uma estrofe.
   A análise vem sempre dos arquivos da treebank; só é carregada quando alguém clica. */
const Palavra = (() => {
  const WORD = /[\p{L}\p{M}]+(?:[’'‘][\p{L}\p{M}]+)*/gu;
  const CLASSE = {NOUN: 'substantivo', VERB: 'verbo', PROPN: 'nome próprio', PRON: 'pronome', ADP: 'posposição', ADV: 'advérbio', PART: 'partícula',
    DET: 'determinante', NUM: 'numeral', CCONJ: 'conjunção coordenativa', SCONJ: 'conjunção subordinativa', INTJ: 'interjeição', ADJ: 'adjetivo', AUX: 'auxiliar', X: 'sem classe'};
  const RELACAO = {root: 'núcleo da frase', nsubj: 'sujeito', obj: 'objeto', iobj: 'objeto indireto', obl: 'oblíquo', nmod: 'modificador nominal', amod: 'modificador',
    advmod: 'modificador adverbial', advcl: 'oração adverbial', acl: 'oração que modifica um nome', ccomp: 'oração completiva', xcomp: 'complemento de predicado', csubj: 'oração sujeito',
    case: 'posposição', det: 'determinante', nummod: 'numeral', conj: 'elemento coordenado', cc: 'conjunção', mark: 'marcador de oração', discourse: 'partícula do discurso',
    parataxis: 'parataxe', appos: 'aposto', vocative: 'vocativo', compound: 'composto', flat: 'parte de um nome', dislocated: 'elemento deslocado', goeswith: 'parte de palavra separada',
    aux: 'auxiliar', cop: 'cópula', fixed: 'expressão fixa', orphan: 'órfão', list: 'item de lista', reparandum: 'correção', expl: 'expletivo', dep: 'relação por definir'};
  const TRACO = {
    Case: ['caso', {Ref: 'referencial', Loc: 'locativo', Tra: 'translativo', Dat: 'dativo', Per: 'perlativo', All: 'alativo', Voc: 'vocativo'}],
    Rel: ['relacional', {Cont: 'de contiguidade', NCont: 'de não contiguidade', Corf: 'de correferência', Hum: 'de dependente humano', Abs: 'absoluto'}],
    Mood: ['modo', {Imp: 'imperativo', Per: 'permissivo', Sub: 'subjuntivo', Cnd: 'condicional', Opt: 'optativo', Irr: 'irrealis'}],
    Tense: ['tempo', {Fut: 'futuro', Past: 'passado', Imp: 'imperfeito'}],
    Aspect: ['aspecto', {Iter: 'iterativo', Compl: 'completivo', Lus: 'lusivo', Suc: 'sucessivo'}],
    Voice: ['voz', {Cau: 'causativa', SCau: 'causativa sociativa', Rcp: 'recíproca', Mid: 'média'}],
    Nomzr: ['nominalização', {Ag: 'de agente', Circ: 'de circunstância', CCirc: 'por circunfixo', Pas: 'de paciente', DevPass: 'deverbal passiva', Rel: 'relativa', Hab: 'de agente habitual'}],
    Red: ['reduplicação', {Di: 'dissilábica', Mo: 'monossilábica'}], Degree: ['grau', {Aug: 'aumentativo', Dim: 'diminutivo'}],
    PronType: ['tipo', {Prs: 'pessoal', Dem: 'demonstrativo', Int: 'interrogativo', Ind: 'indefinido', Tot: 'totalizador', Rcp: 'recíproco'}],
    AdvType: ['advérbio', {Temp: 'de tempo', Loc: 'de lugar', Mod: 'de modo'}], Evident: ['evidencial', {Fh: 'de primeira mão', Nfh: 'de segunda mão'}],
    Speech: ['fala', {Man: 'de homem', Woman: 'de mulher'}], ConjType: ['conjunção', {Disj: 'disjuntiva'}], NumType: ['numeral', {Card: 'cardinal'}],
    Animacy: ['animacidade', {Hum: 'humano', Anim: 'animado', Inan: 'inanimado', Nhum: 'não humano'}], VerbForm: ['forma', {Ger: 'gerúndio'}]};
  const SIM = {'Reflex=Yes': 'reflexivo', 'NonFoc=Yes': 'não focal', 'Intens=Yes': 'intensivo', 'Priv=Yes': 'privativo', 'Polarity=Neg': 'negação', 'Polarity=Pos': 'afirmação', 'Int=Yes': 'interrogativo',
    'Foc=Yes': 'foco', 'Emph=Yes': 'ênfase', 'Corf=Yes': 'correferente', 'Incorp=Yes': 'incorporação', 'Recip=Yes': 'recíproco', 'Delib=Yes': 'deliberativo', 'Foreign=Yes': 'palavra estrangeira', 'Typo=Yes': 'erro de escrita na fonte'};
  const DE = {'': 'pessoa', subj: 'sujeito', obj: 'objeto', psor: 'possuidor'};

  /* Os arquivos de árvores, na ordem das contagens de data/palavras.json (scripts/build_site.py, `word_cards`). */
  const FONTES = [['', 'na treebank'], ['catecismo', 'no catecismo inteiro'], ['poemas-inteiros', 'nos poemas inteiros'], ['cartas-inteiras', 'nas cartas inteiras'], ['gramatica', 'nos exemplos da gramática']];
  const cache = {}, grupos = new WeakMap();
  const pega = nome => cache[nome] ??= load(nome).then(d => Array.isArray(d) ? new Map(d.map(s => [s.id, s])) : d).catch(e => { delete cache[nome]; throw e; });
  const chave = (lema, pos) => pos === 'PROPN' ? lema : lema.toLowerCase();

  /* ---------- O texto e a sentença ---------- */
  /* Envolve cada palavra. Uma palavra pode estar partida em vários nós (por um realce, por exemplo). */
  function envolve(el) {
    const nos = [], palavras = [], w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let texto = '';
    while (w.nextNode()) { nos.push({no: w.currentNode, de: texto.length}); texto += w.currentNode.data; }
    for (const m of texto.matchAll(WORD)) palavras.push({de: m.index, ate: m.index + m[0].length, forma: m[0]});
    for (const {no, de} of nos) {
      const dentro = palavras.filter(p => p.de < de + no.data.length && p.ate > de);
      if (!dentro.length) continue;
      const frag = document.createDocumentFragment(), s = no.data;
      let at = 0;
      for (const p of dentro) {
        const a = Math.max(0, p.de - de), b = Math.min(s.length, p.ate - de), span = document.createElement('span');
        frag.append(s.slice(at, a));
        span.className = 'w'; span.textContent = s.slice(a, b);
        if (!p.span) { p.span = span; span.setAttribute('role', 'button'); span.tabIndex = -1; span.dataset.forma = p.forma; }
        else span.setAttribute('aria-hidden', 'true');
        (p.spans ??= []).push(span);
        frag.append(span); at = b;
      }
      frag.append(s.slice(at));
      no.replaceWith(frag);
    }
    if (palavras.length) palavras[0].span.tabIndex = 0;
    return palavras;
  }
  function ligar(els, ref) {
    const palavras = [].concat(els).flatMap(envolve), g = {palavras, ref};
    for (const p of palavras) for (const s of p.spans) grupos.set(s, {g, p});
  }
  /* Palavras de superfície da sentença; as de um token múltiplo ficam juntas. */
  function superficie(s) {
    const out = [];
    let fim = 0;
    for (const r of s.rows) {
      if (r[0].includes('-')) { const [a, b] = r[0].split('-').map(Number); fim = b; out.push({forma: r[1], rows: s.rows.filter(x => +x[0] >= a && +x[0] <= b)}); }
      else if (+r[0] > fim && r[3] !== 'PUNCT') out.push({forma: r[1], rows: [r]});
    }
    return out;
  }
  /* Trecho que o texto e a árvore separam de modo diferente (`S. João`, `S.João`): cada palavra fica com os tokens que
     caem dentro dela ou com o token em que ela cai. */
  function reparte(lugares, sup) {
    const faixas = (xs, forma) => {
      const n = xs.map(x => [...skeleton(forma(x))].length || 1), total = n.reduce((a, b) => a + b, 0);
      let at = 0;
      return n.map(k => [at / total, (at += k) / total]);
    };
    const F = faixas(lugares, l => l.ps[0].forma), G = faixas(sup, t => t.forma), meio = ([a, b]) => (a + b) / 2;
    lugares.forEach((l, i) => {
      const dentro = sup.filter((_, j) => meio(G[j]) >= F[i][0] && meio(G[j]) < F[i][1]);
      const ts = dentro.length ? dentro : [sup[G.findIndex(g => meio(F[i]) < g[1])] || sup.at(-1)];
      for (const p of l.ps) p.tok = {forma: ts.map(t => t.forma).join(' '), rows: ts.flatMap(t => t.rows)};
    });
  }
  /* Casa as palavras do texto com as da sentença. As leituras de {a|b} ocupam uma só posição. */
  function alinha(g, s) {
    const lugares = [], sup = superficie(s), igual = x => x.normalize('NFC').toLowerCase();
    for (const p of g.palavras) {
      const alts = p.span.closest('.alts');
      if (alts && lugares.at(-1)?.alts === alts) lugares.at(-1).ps.push(p); else lugares.push({alts, ps: [p]});
    }
    const n = lugares.length, m = sup.length, T = Array.from({length: n + 1}, () => new Array(m + 1).fill(0));
    const nota = (i, j) => Math.max(...lugares[i].ps.map(p => igual(p.forma) === igual(sup[j].forma) ? 3 : skeleton(p.forma) === skeleton(sup[j].forma) ? 2 : 0));
    for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) { const x = nota(i, j); T[i][j] = Math.max(T[i + 1][j], T[i][j + 1], x ? x + T[i + 1][j + 1] : 0); }
    const pares = [];
    for (let i = 0, j = 0; i < n && j < m;) {
      const x = nota(i, j);
      if (x && T[i][j] === x + T[i + 1][j + 1]) pares.push([i++, j++]); else if (T[i][j] === T[i + 1][j]) i++; else j++;
    }
    // Entre dois pares certos, o mesmo número de palavras dos dois lados: correspondem uma a uma. Se não, vale a posição das letras.
    let a = 0, b = 0;
    for (const [i, j] of [...pares, [n, m]]) {
      if (i - a === j - b) for (; a < i; a++, b++) for (const p of lugares[a].ps) p.tok = sup[b];
      else if (j > b) reparte(lugares.slice(a, i), sup.slice(b, j));
      if (i < n) for (const p of lugares[i].ps) p.tok = sup[j];
      a = i + 1; b = j + 1;
    }
    g.pronto = true;
  }

  /* ---------- A ficha ---------- */
  let ficha, aberta = null, pedido = 0;
  function tracos(feats) {
    if (!feats || feats === '_') return [];
    const pares = feats.split('|').map(x => x.split('=')), v = Object.fromEntries(pares), out = [], camada = k => k.match(/\[(\w+)\]/)?.[1] || '';
    for (const c of ['', 'subj', 'obj', 'psor']) {
      const k = c ? `[${c}]` : '', p = v['Person' + k], n = {Sing: 'do singular', Plur: 'do plural'}[v['Number' + k]];
      const cl = ['1', '12', '13'].includes(p) && {In: 'inclusiva', Ex: 'exclusiva'}[v.Clusivity];
      if (p) out.push([DE[c], [`${[...p].map(x => x + 'ª').join('/')}${c ? ' pessoa' : ''}`, n, cl].filter(Boolean).join(' ')]);
      else if (n) out.push([c ? DE[c] : 'número', n.replace('do ', '')]);
    }
    for (const [k, x] of pares) {
      if (/^(Person|Number|Clusivity)(\[|$)/.test(k)) continue;
      const [nome, valores] = TRACO[k] || [];
      out.push(SIM[`${k}=${x}`] ? [SIM[`${k}=${x}`]] : nome ? [nome, x.split(',').map(y => valores[y] || y).join(' ou ')] : [`${k}=${x}`]);
    }
    return out;
  }
  /* ---------- O dicionário da gramática ---------- */
  const LIVRO = '<a href="https://doi.org/10.15496/publikation-83610">Gerardi (2023)</a>';
  const lista = (g, cls = 'glosa') => g.length === 1 ? `<p class="${cls}">${esc(g[0])}</p>` : `<ol class="${cls}">${g.map(x => `<li>${esc(x)}</li>`).join('')}</ol>`;
  const paginas = e => `p. ${e.p.join(', ')}${e.mp ? ' e outras' : ''}`;
  const ingles = e => e.e ? ` <span lang="en">“${esc(e.e.slice(0, 6).join('”, “'))}”</span>` : '';
  /* Um exemplo do livro. `completo` traz também a segmentação e a glosa, com o morfema do verbete em destaque. */
  function exemplo(e, id, x, completo) {
    const [pag, texto, seg, glosa, trad, fonte] = x, parte = s => s.split(/([-=])/);
    const gl = glosa.split(' '), col = seg.split(' ').map((w, i) => {
      const m = parte(w), g = parte(gl[i]), on = m.map((y, j) => { const a = e.m?.[y.toLowerCase()]; return j % 2 === 0 && a !== undefined && (!a || a.includes(g[j])); });
      const marca = v => v.map((y, j) => on[j] ? `<b>${esc(y)}</b>` : esc(y)).join('');
      return `<span><span lang="tpn">${marca(m)}</span><span>${marca(g)}</span></span>`;
    });
    return `<div class="ex" data-ex="${esc(id)}"><p lang="tpn">${esc(texto)}</p>${completo ? `<div class="glosada">${col.join('')}</div>` : ''}<p class="small"><span lang="en">“${esc(trad)}”</span> <span class="muted">p. ${pag}, ex. ${esc(id)}${completo && fonte ? ` (${esc(fonte)})` : ''} · <a href="arvores.html#gramatica-${encodeURIComponent(id)}">árvore</a></span></p></div>`;
  }
  function verbete(P, D, lema, pos) {
    const e = P[chave(lema, pos)] || {}, q = encodeURIComponent(lema);
    const todos = (e.v || []).map(i => D.verbetes[i]), certos = todos.filter(v => v.u.includes(pos)), vs = certos.length ? certos : todos;
    const onde = FONTES.map(([src, nome], i) => e.n?.[i] ? `<a href="arvores.html?lemma=${q}${src ? `&amp;src=${src}` : ''}">${num(e.n[i])} ${nome}</a>` : '').filter(Boolean);
    const navarro = e.d ? `<p class="small muted">Navarro (2013), p. ${esc(e.d[1].replace('-', '–'))}: <i lang="tpn">${esc(e.d[0])}</i></p>` : '';
    const livro = vs.map(v => `<div class="vb"><p class="small muted"><a href="dicionario.html#${encodeURIComponent(v.id)}" lang="tpn">${esc(v.v)}${v.h ? `<sup>${v.h}</sup>` : ''}</a>, ${v.c}</p>${lista(v.g)}
      ${v.ok ? '' : '<p class="small muted">Sentido proposto, ainda não revisto.</p>'}<p class="small muted">${LIVRO}, ${paginas(v)}${v.e ? `:${ingles(v)}` : ''}</p>${v.n ? `<p class="small">${esc(v.n)}</p>` : ''}
      ${(v.x || []).slice(0, vs.length > 1 ? 1 : 2).map(id => exemplo(v, id, D.exemplos[id])).join('')}</div>`).join('');
    const outros = e.o ? `<p class="small muted">Outros sentidos no corpus, ainda não revistos: ${e.o.map(esc).join('; ')}</p>` : '';
    const homonimos = vs.length < todos.length ? `<p class="small muted">Homônimos: ${todos.filter(v => !vs.includes(v)).map(v => `<a href="dicionario.html#${encodeURIComponent(v.id)}">${esc(v.g[0])}</a>`).join('; ')}</p>` : '';
    const glosas = (e.g || '').split('|').filter(Boolean);
    const solta = !glosas.length ? `<p class="muted">${pos === 'PROPN' ? 'Nome próprio.' : 'Ainda sem glosa.'}</p>`
      : `${lista(glosas)}${e.r ? '' : '<p class="small muted">Glosa proposta, ainda não revista.</p>'}`;
    const ref = !vs.length && e.b ? `<p class="small muted">${LIVRO}, p. ${esc(e.b[1])}: <span lang="en">“${esc(e.b[0])}”</span></p>` : '';
    const dic = `<section><h4>Dicionário</h4>${vs.length ? livro + outros + homonimos : solta + ref}${navarro}</section>`;
    const uso = onde.length ? `<section><h4>Frases com este lema</h4><p>${onde.join('<br>')}</p>${e.f?.length > 1 ? `<p class="small"><span class="muted">Formas:</span> <span lang="tpn">${e.f.map(esc).join(', ')}</span></p>` : ''}</section>` : '';
    return {dic, uso};
  }
  const dicionario = () => cache.dic ??= Promise.all([load('dicionario'), load('dicionario-exemplos')]).then(([verbetes, exemplos]) => ({verbetes, exemplos})).catch(e => { delete cache.dic; throw e; });
  const cabeca = (lema, pos) => `<p class="lema">${lema && lema !== '_' ? `<b lang="tpn">${esc(lema)}</b> · ` : ''}${CLASSE[pos] || esc(pos)}</p>`;
  function analise(s, r) {
    const nucleo = s.rows.find(x => x[0] === r[6]), t = tracos(r[5]);
    return `<section><h4>Análise nesta frase</h4><dl><div><dt>função</dt><dd>${esc(RELACAO[r[7].split(':')[0]] || r[7])}${nucleo ? ` de <i lang="tpn">${esc(nucleo[1])}</i>` : ''}</dd></div>${t.map(([a, b]) =>
      `<div>${b ? `<dt>${esc(a)}</dt><dd>${esc(b)}</dd>` : `<dt>marca</dt><dd>${esc(a)}</dd>`}</div>`).join('')}</dl></section>`;
  }
  function estado(s, rows) {
    if (s.an === 'automatico') {
      const c = rows.some(r => r[8] === 'baixa') ? 'baixa' : rows.some(r => r[8] === 'media') ? 'média' : 'alta';
      return `<span class="badge auto">análise automática, confiança ${c}</span>`;
    }
    return estadoAnalise(s.es);
  }
  function corpo(P, D, forma, s, tok) {
    if (!tok) return '<p class="muted">Esta palavra ainda não tem análise.</p>';
    const outra = tok.forma.toLowerCase().normalize('NFC') !== forma.toLowerCase().normalize('NFC');
    return `<p>${estado(s, tok.rows)}</p>${outra ? `<p class="small muted">Forma analisada: <span lang="tpn">${esc(tok.forma)}</span></p>` : ''}
      ${tok.rows.map(r => { const v = r[2] === '_' ? {dic: '', uso: ''} : verbete(P, D, r[2], r[3]); return `<div class="parte">${tok.rows.length > 1 ? `<p class="small muted" lang="tpn">${esc(r[1])}</p>` : ''}${cabeca(r[2], r[3])}${v.dic}${analise(s, r)}${v.uso}</div>`; }).join('')}
      ${document.getElementById(s.id)?.matches('.tree') ? '' : `<p><a href="arvores.html#${esc(s.id)}">Ver a árvore da frase</a></p>`}`;
  }
  const estreita = matchMedia('(max-width:760px)');
  /* Na tela larga a ficha fica presa à direita e o texto se estreita; na estreita, ocupa a parte de baixo. */
  function lugar(antes) {
    const {alvo} = aberta;
    if (estreita.matches) {
      const falta = alvo.getBoundingClientRect().bottom + 24 - (innerHeight - ficha.offsetHeight);
      if (falta > 0) scrollBy(0, falta);
      return;
    }
    // O texto muda de largura quando a ficha abre: a palavra clicada continua na mesma altura da tela.
    scrollBy(0, alvo.getBoundingClientRect().top - antes);
    alvo.scrollIntoView({block: 'nearest', inline: 'nearest'});
  }
  function solta() {
    for (const s of aberta?.spans || []) s.classList.remove('on');
    aberta = null;
  }
  function fecha(volta) {
    if (!ficha || ficha.hidden) return;
    const alvo = aberta?.alvo, vivo = alvo?.isConnected, antes = vivo && alvo.getBoundingClientRect().top;
    solta(); pedido++; ficha.hidden = true;
    document.body.classList.remove('com-ficha');
    if (!vivo) return;
    if (!estreita.matches) scrollBy(0, alvo.getBoundingClientRect().top - antes);
    if (volta) alvo.focus({preventScroll: true});
  }
  /* A página vai trocar o texto: a ficha presa à direita continua aberta, sem palavra marcada. */
  const troca = () => estreita.matches ? fecha() : solta();
  /* `conteudo` devolve (ou promete) o HTML da ficha. */
  async function abre(alvo, spans, forma, conteudo) {
    if (!ficha) {
      ficha = document.createElement('div');
      ficha.className = 'ficha'; ficha.hidden = true; ficha.tabIndex = -1; ficha.setAttribute('role', 'dialog');
      document.body.append(ficha);
    }
    solta();
    const antes = alvo.getBoundingClientRect().top;
    aberta = {alvo, spans};
    const meu = ++pedido;
    for (const s of spans) s.classList.add('on');
    const mostra = html => {
      if (meu !== pedido) return;
      ficha.innerHTML = `<div class="topo"><h3 lang="tpn">${esc(forma)}</h3><button type="button" class="fechar" aria-label="Fechar">×</button></div>${html}`;
      $('.fechar', ficha).onclick = () => fecha(true);
      ficha.scrollTop = 0;
      if (aberta && (ficha.hidden || estreita.matches)) { ficha.hidden = false; document.body.classList.add('com-ficha'); lugar(antes); }
    };
    ficha.setAttribute('aria-label', `Ficha da palavra ${forma}`);
    mostra('<p class="muted">Carregando…</p>');
    ficha.focus({preventScroll: true});
    try { mostra(await conteudo()); } catch { mostra('<p>Não foi possível carregar a análise. Tente de novo.</p>'); }
    if (meu === pedido && !ficha.contains(document.activeElement)) ficha.focus({preventScroll: true});
  }
  function aciona(alvo) {
    const x = grupos.get(alvo);
    if (!x) return;
    const {g, p} = x;
    abre(p.span, p.spans, p.forma, async () => {
      const [P, D, S] = await Promise.all([pega('palavras'), dicionario(), pega(g.ref.trees)]), s = S.get(g.ref.id);
      if (s && !g.pronto) alinha(g, s);
      return corpo(P, D, p.forma, s, p.tok);
    });
  }
  /* Uma palavra já identificada pelo número dela na sentença, como no desenho da árvore. */
  function token(alvo, s, id) {
    const r = s.rows.find(x => x[0] === id);
    abre(alvo, [alvo], r[1], async () => corpo(await pega('palavras'), await dicionario(), r[1], s, {forma: r[1], rows: [r]}));
  }
  function lema(alvo, l, pos) {
    abre(alvo, [alvo], l, async () => { const v = verbete(await pega('palavras'), await dicionario(), l, pos); return `<p class="lema">${CLASSE[pos] || esc(pos)}</p>${v.dic}${v.uso}`; });
  }

  document.addEventListener('click', e => {
    if (e.target.closest?.('.ficha')) return;
    const w = e.target.closest?.('.w');
    if (w && grupos.has(w)) { if (getSelection().isCollapsed) aciona(w); return; }
    if (estreita.matches && !e.target.closest?.('[data-ficha]')) fecha();
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') { fecha(true); return; }
    const x = document.activeElement?.classList.contains('w') && grupos.get(document.activeElement);
    if (!x) return;
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); aciona(document.activeElement); return; }
    const passo = {ArrowRight: 1, ArrowLeft: -1}[e.key], outra = passo && x.g.palavras[x.g.palavras.indexOf(x.p) + passo];
    if (!outra) return;
    e.preventDefault();
    x.p.span.tabIndex = -1; outra.span.tabIndex = 0; outra.span.focus();
  });
  return {FONTES, ligar, token, lema, troca, dicionario, exemplo, lista, paginas, ingles};
})();
