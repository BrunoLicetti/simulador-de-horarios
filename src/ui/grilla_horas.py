"""Grilla para pintar horas inamovibles (Streamlit components v2).

Con el mouse: clic marca o desmarca; arrastrar pinta o borra (según cómo estaba la primera celda).
Con el dedo: tocar marca o desmarca; deslizar mueve la página como siempre;
mantener presionado un momento y luego arrastrar pinta varias celdas.

Mientras se pinta, todo ocurre en el navegador; Python recibe la lista recién al soltar.
"""
import streamlit as st

from ..modelos import DIAS_LARGOS, HORA_MAX, HORA_MIN

CSS = """
.g { display:grid; grid-template-columns:64px repeat(6, minmax(0,1fr)); user-select:none;
     -webkit-user-select:none; -webkit-touch-callout:none; font:12px "Source Sans Pro", sans-serif;
     border:1px solid #E2E8F0; border-radius:16px; overflow:hidden; background:#fff; }
.g.apagada { opacity:.45; }
.g div { height:34px; display:flex; align-items:center; justify-content:center; gap:3px;
         border-right:1px solid #EEF2F7; border-bottom:1px solid #EEF2F7; }
.g .t { background:#F8FAFC; font-weight:700; color:#475569; letter-spacing:.04em; }
.g .h { background:#F8FAFC; color:#64748B; font-family:ui-monospace, monospace; font-size:11px; }
.g .c { cursor:pointer; transition:background .08s; }
.g .c:hover { background:#F5F7FF; }
.g .c.on { background:#FFE4E6; color:#BE123C; font-weight:700; font-size:10px; letter-spacing:.03em;
           box-shadow: inset 0 0 0 1px #FDA4AF; }
.g .c.on svg { width:11px; height:11px; flex:none; }
.g .corto { display:none; }
.g.pintando { outline:2px solid #4F46E5; outline-offset:-2px; }
@media (max-width: 640px) {
  .g { grid-template-columns:44px repeat(6, minmax(0,1fr)); font-size:10px; }
  .g .t { font-size:10px; letter-spacing:0; }
  .g .largo { display:none; } .g .corto { display:inline; }
  .g .c.on span { display:none; }   /* en el celular solo el candado */
}
"""

JS = """
const CANDADO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">'
  + '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>';

export default function({ parentElement, data, setStateValue }) {
  const raiz = parentElement.querySelector('#raiz');
  const marcadas = new Set(data.marcadas);
  raiz.innerHTML = '';
  const g = document.createElement('div');
  g.className = 'g' + (data.apagada ? ' apagada' : '');
  const celda = (clase, texto) => {
    const d = document.createElement('div'); d.className = clase; d.textContent = texto; g.append(d); return d;
  };
  celda('t', 'HORA');
  data.cortos.forEach((corto, i) => {
    // Nombre largo y corto; el CSS muestra uno u otro según el ancho
    const d = celda('t', '');
    d.innerHTML = `<span class="largo">${data.dias[i]}</span><span class="corto">${corto}</span>`;
  });
  const pintar = (c) => {
    const on = marcadas.has(c.dataset.k);
    c.classList.toggle('on', on);
    c.innerHTML = on ? CANDADO + '<span>OCUPADO</span>' : '';
  };
  for (let h = data.desde; h < data.hasta; h++) {
    celda('h', h + '-' + (h + 1));
    data.dias.forEach((_, d) => { const c = celda('c', ''); c.dataset.k = d + '-' + h; pintar(c); });
  }
  raiz.append(g);

  let modo = null;                       // true = pintando, false = borrando, null = nada
  const celdaDe = (el) => (el && el.closest ? el.closest('.c') : null);
  const aplicar = (c) => {
    if (!c || !c.dataset.k) return;
    modo ? marcadas.add(c.dataset.k) : marcadas.delete(c.dataset.k);
    pintar(c);
  };
  const empezar = (c) => { modo = !marcadas.has(c.dataset.k); g.classList.add('pintando'); aplicar(c); };
  const terminar = () => {
    if (modo === null) return;
    modo = null; ultimo = null; g.classList.remove('pintando');
    setStateValue('marcadas', [...marcadas]);
  };
  const enPunto = (x, y) => celdaDe(g.getRootNode().elementFromPoint(x, y));
  // Si el puntero se mueve rápido, entre un evento y otro puede saltarse celdas:
  // recorremos la línea entre el punto anterior y el actual cada 8 px.
  let ultimo = null;
  const recorrer = (x, y) => {
    const desde = ultimo || { x, y };
    const pasos = Math.max(1, Math.ceil(Math.hypot(x - desde.x, y - desde.y) / 8));
    for (let i = 1; i <= pasos; i++) {
      aplicar(enPunto(desde.x + (x - desde.x) * i / pasos, desde.y + (y - desde.y) * i / pasos));
    }
    ultimo = { x, y };
  };

  // --- Mouse y lápiz ---
  g.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'touch') return;
    const c = celdaDe(e.target); if (!c) return;
    g.setPointerCapture(e.pointerId); ultimo = { x: e.clientX, y: e.clientY }; empezar(c);
  });
  g.addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'touch' && modo !== null) recorrer(e.clientX, e.clientY);
  });
  g.addEventListener('pointerup', (e) => { if (e.pointerType !== 'touch') terminar(); });
  g.addEventListener('pointercancel', (e) => { if (e.pointerType !== 'touch') terminar(); });

  // --- Dedo: tocar = alternar; mantener presionado y arrastrar = pintar; deslizar = desplazar ---
  let temporizador = null, inicio = null, movio = false;
  g.addEventListener('touchstart', (e) => {
    const t = e.touches[0]; const c = celdaDe(t.target); if (!c || e.touches.length > 1) return;
    inicio = { x: t.clientX, y: t.clientY, c }; movio = false;
    temporizador = setTimeout(() => {
      temporizador = null; ultimo = { x: inicio.x, y: inicio.y }; empezar(c);
      if (navigator.vibrate) navigator.vibrate(15);
    }, 300);
  }, { passive: true });
  g.addEventListener('touchmove', (e) => {
    const t = e.touches[0];
    if (modo !== null) { e.preventDefault(); recorrer(t.clientX, t.clientY); return; }
    if (inicio && Math.hypot(t.clientX - inicio.x, t.clientY - inicio.y) > 10) {
      movio = true; clearTimeout(temporizador); temporizador = null;   // es un desplazamiento
    }
  }, { passive: false });
  g.addEventListener('touchend', (e) => {
    if (temporizador) {                  // toque corto sin moverse: alternar una celda
      clearTimeout(temporizador); temporizador = null;
      if (!movio && inicio) { empezar(inicio.c); terminar(); }
      e.preventDefault();                // evita el clic "fantasma" posterior
    } else { terminar(); }
    inicio = null;
  });
  g.addEventListener('touchcancel', () => { clearTimeout(temporizador); temporizador = null; terminar(); });
  g.addEventListener('contextmenu', (e) => e.preventDefault());
}
"""

_grilla = st.components.v2.component("grilla_horas", html='<div id="raiz"></div>', css=CSS, js=JS)

CORTOS = ["LUN", "MAR", "MIÉ", "JUE", "VIE", "SÁB"]


def grilla_horas(marcadas: set[tuple[int, int]], key: str, apagada: bool = False) -> set[tuple[int, int]]:
    """Muestra la grilla y devuelve las horas marcadas como {(dia, hora)}."""
    actuales = [f"{d}-{h}" for d, h in sorted(marcadas)]
    r = _grilla(key=key, data={"dias": DIAS_LARGOS, "cortos": CORTOS, "marcadas": actuales,
                               "desde": HORA_MIN, "hasta": HORA_MAX, "apagada": apagada},
                default={"marcadas": actuales}, on_marcadas_change=lambda: None)
    return {tuple(map(int, k.split("-"))) for k in r.marcadas}
