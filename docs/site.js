const raiz = document.documentElement;

// ---- tema claro ou escuro
const tema = document.querySelector('.tema');
const marca = () => tema.setAttribute('aria-checked', raiz.dataset.tema === 'claro');
tema.addEventListener('click', () => {
  const claro = raiz.dataset.tema !== 'claro';
  if (claro) raiz.dataset.tema = 'claro'; else delete raiz.dataset.tema;
  localStorage.setItem('tema', claro ? 'claro' : 'escuro'); marca();
});
marca();

// ---- perguntas
document.querySelectorAll('.ac>button').forEach(b => b.addEventListener('click', () => {
  b.setAttribute('aria-expanded', b.parentElement.classList.toggle('aberto'));
}));

// ---- as secções entram ao deslizar (só esconde o que ainda está abaixo do ecrã)
if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const ver = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('visto'); ver.unobserve(e.target); } }));
  document.querySelectorAll('section h2, .funcao, .dois > *, .passos li').forEach(el => {
    if (el.getBoundingClientRect().top > innerHeight) { el.classList.add('entra'); ver.observe(el); }
  });
}
