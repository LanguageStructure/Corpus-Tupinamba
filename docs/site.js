/* Cabeçalho, rodapé e funções comuns a todas as páginas. */
const EN = document.documentElement.lang === 'en';
const MENU = EN
  ? [['textos.html', 'Texts'], ['busca.html', 'Search'], ['dicionario.html', 'Dictionary'], ['lexico.html', 'Lexicon'], ['arvores.html', 'Treebank'],
     ['estatisticas.html', 'Statistics'], ['cobertura.html', 'Progress'], ['downloads.html', 'Downloads'], ['sobre.html', 'About']]
  : [['textos.html', 'Textos'], ['busca.html', 'Busca'], ['dicionario.html', 'Dicionário'], ['lexico.html', 'Léxico'], ['arvores.html', 'Árvores'],
     ['estatisticas.html', 'Estatísticas'], ['cobertura.html', 'Andamento'], ['downloads.html', 'Downloads'], ['sobre.html', 'Sobre']];
const REPO = 'https://github.com/LanguageStructure/Corpus-Tupinamba';
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const num = n => Number(n || 0).toLocaleString(EN ? 'en' : 'pt-BR');
const load = name => fetch(`data/${name}.json`).then(r => { if (!r.ok) throw Error(`HTTP ${r.status}`); return r.json(); });
const failed = el => () => { el.textContent = 'Não foi possível carregar os dados. Recarregue a página.'; };
const STATUS = {fonte: ['', 'ainda na grafia da fonte'], automatico: ['auto', 'conversão automática'], revisado: ['ok', 'revisado']};
/* Tradução, sempre em português. As feitas por programa e não conferidas vêm avisadas. */
const translation = (text, unreviewed) => text ? `<p>${esc(text)}${unreviewed ? ' <span class="small muted">(tradução automática, não revista)</span>' : ''}</p>` : '';
/* Estado da análise de uma frase (scripts/common.py, `state`). */
const ANALISE = {revisada: ['ok', 'análise revista'], parcial: ['', 'feita à mão, com valores por conferir'], automatica: ['auto', 'análise automática']};
const estadoAnalise = es => `<span class="badge ${ANALISE[es][0]}">${ANALISE[es][1]}</span>`;
const badge = st => `<span class="badge ${STATUS[st][0]}">${STATUS[st][1]}</span>`;

/* Marcas da conversão automática: {a|b} são leituras possíveis; ⟨x⟩, palavra sem forma documentada,
   mantida na grafia da fonte. `parts` divide o texto em trechos com todas as leituras de cada um. */
const parts = text => text.split(/(\{[^}]*\}|⟨[^⟩]*⟩)/).filter(Boolean).map(x =>
  x[0] === '{' ? {read: x.slice(1, -1).split('|'), kind: 'alt'} : x[0] === '⟨' ? {read: [x.slice(1, -1)], kind: 'raw'} : {read: [x], kind: ''});
const wrap = (kind, html) => kind === 'alt' ? `<span class="alts" title="Leituras possíveis">${html}</span>`
  : kind === 'raw' ? `<span class="raw" title="Sem forma documentada: grafia da fonte">${html}</span>` : html;
const tupi = text => parts(text).map(p => wrap(p.kind, p.read.map(esc).join('<i>/</i>'))).join('');

/* Esqueleto comum às grafias de 1618 e fonológica (ver scripts/common.py): só para buscar. */
const RULES = [['ſ', 's'], ['ç', 's'], ['ʃ', 's'], ['x', 's'], ['z', 's'], ['ɲ', 'n'], ['nh', 'n'], ['ŋ', 'n'], ['ng', 'n'],
  ['β', 'b'], ['v', 'b'], ['mb', 'm'], ['nd', 'n'], ['ig', 'i'], ['ɨ', 'i'], ['y', 'i'], ['j', 'i'], ['qu', 'k'], ['gu', 'u'],
  ['go', 'u'], ['w', 'u'], ['ʷ', 'u'], ['ʲ', 'i'], ['ph', 'p']];
function skeleton(text) {
  let s = text.toLowerCase().normalize('NFD').replace(/[\u0300-\u0326\u0328-\u036f]/g, '').normalize('NFC');
  for (const [a, b] of RULES) s = s.replaceAll(a, b);
  return s.replace(/c(?=[ei])/g, 's').replace(/c/g, 'k').replace(/o/g, 'u').replace(/[^a-z]/g, '').replace(/(.)\1+/g, '$1');
}

(() => {
  const page = location.pathname.split('/').pop() || 'index.html';
  const header = document.createElement('header');
  header.className = 'top';
  const brand = `<a class="brand" href="${EN ? 'en.html' : './'}"><img src="img/marca.svg" alt="" width="38" height="38">${EN ? 'Tupinambá Corpus' : 'Corpus Tupinambá'}</a>`;
  const main = $('main');
  main.id = 'conteudo';
  header.innerHTML = `<a class="skip" href="#conteudo">${EN ? 'Skip to content' : 'Ir para o conteúdo'}</a><div class="bar">${brand}
    <button class="menu btn" type="button" aria-expanded="false">Menu</button><nav class="nav" aria-label="${EN ? 'Main' : 'Principal'}">${MENU.map(([h, t]) =>
      `<a href="${h}"${h === page ? ' aria-current="page"' : ''}>${t}</a>`).join('')}<a class="lang" href="${EN ? './' : 'en.html'}" hreflang="${EN ? 'pt-BR' : 'en'}">${EN ? 'Português' : 'English'}</a></nav></div>`;
  document.body.prepend(header);
  const btn = $('.menu', header);
  btn.onclick = () => btn.setAttribute('aria-expanded', header.classList.toggle('open'));
  const footer = document.createElement('footer');
  footer.innerHTML = `<div>${brand}<p>${EN ? 'Cite as' : 'Como citar'}: FERRAZ GERARDI, Fabrício. <i>Corpus Tupinambá</i>. ${EN ? 'Version' : 'Versão'} 0.2. Zenodo, 2026. <a href="https://doi.org/10.5281/zenodo.25659843">doi.org/10.5281/zenodo.25659843</a></p></div>
    <ul>${MENU.slice(0, 5).map(([h, t]) => `<li><a href="${h}">${t}</a></li>`).join('')}</ul>
    <ul>${MENU.slice(5).map(([h, t]) => `<li><a href="${h}">${t}</a></li>`).join('')}<li><a href="design.html">${EN ? 'Design system' : 'Sistema visual'}</a></li>
      <li><a href="${REPO}">GitHub</a></li><li><a href="https://creativecommons.org/licenses/by-sa/4.0/${EN ? '' : 'deed.pt-br'}" rel="license">${EN ? 'Data' : 'Dados'}: CC BY-SA 4.0</a></li></ul>`;
  document.body.append(footer);
})();
