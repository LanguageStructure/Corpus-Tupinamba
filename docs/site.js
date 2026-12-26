/* Cabeçalho, rodapé e funções comuns a todas as páginas. */
const EN = document.documentElement.lang === 'en';
const MENU = EN
  ? [['textos.html', 'Texts'], ['busca.html', 'Search'], ['lexico.html', 'Lexicon'], ['arvores.html', 'Treebank'],
     ['cobertura.html', 'Progress'], ['downloads.html', 'Downloads'], ['sobre.html', 'About']]
  : [['textos.html', 'Textos'], ['busca.html', 'Busca'], ['lexico.html', 'Léxico'], ['arvores.html', 'Árvores'],
     ['cobertura.html', 'Andamento'], ['downloads.html', 'Downloads'], ['sobre.html', 'Sobre']];
const REPO = 'https://github.com/LanguageStructure/Corpus-Tupinamb-';
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const num = n => Number(n || 0).toLocaleString(EN ? 'en' : 'pt-BR');
const load = name => fetch(`data/${name}.json`).then(r => { if (!r.ok) throw Error(`HTTP ${r.status}`); return r.json(); });
const failed = el => () => { el.textContent = 'Não foi possível carregar os dados. Recarregue a página.'; };
const STATUS = {fonte: ['', 'não convertido'], automatico: ['auto', 'conversão automática'], revisado: ['ok', 'revisado']};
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
  header.innerHTML = `<div class="bar"><a class="brand" href="${EN ? 'en.html' : './'}"><b>Corpus Tupinambá</b><small>${EN ? 'Texts and treebank' : 'Textos e treebank'}</small></a>
    <button class="menu" type="button" aria-expanded="false">Menu</button><nav class="nav" aria-label="${EN ? 'Main' : 'Principal'}">${MENU.map(([h, t]) =>
      `<a href="${h}"${h === page ? ' aria-current="page"' : ''}>${t}</a>`).join('')}<a class="lang" href="${EN ? './' : 'en.html'}" hreflang="${EN ? 'pt-BR' : 'en'}">${EN ? 'Português' : 'English'}</a></nav></div>`;
  document.body.prepend(header);
  const btn = $('.menu', header);
  btn.onclick = () => btn.setAttribute('aria-expanded', header.classList.toggle('open'));
  const footer = document.createElement('footer');
  footer.innerHTML = `<p>${EN ? 'Cite as' : 'Como citar'}: GERARDI, Fabrício Ferraz. <i>Corpus Tupinambá</i>. ${EN ? 'Version' : 'Versão'} 0.1.0. 2026.</p>
    <p>${EN ? 'Data' : 'Dados'}: <a href="https://creativecommons.org/licenses/by-sa/4.0/${EN ? '' : 'deed.pt-br'}" rel="license">CC BY-SA 4.0</a> · <a href="${REPO}">GitHub</a></p>`;
  document.body.append(footer);
})();
