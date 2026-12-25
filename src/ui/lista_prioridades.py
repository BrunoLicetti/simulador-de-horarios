"""Lista de prioridades ordenable (Streamlit components v2).

Cada preferencia es una tarjeta con asa (⠿), ícono, nombre, descripción, insignia «#n» y peso.
Se reordena arrastrando (con el dedo: desde el asa, así el resto de la tarjeta deja desplazar
la página) o con las flechas ↑ ↓. Python recibe el nuevo orden al soltar o al pulsar una flecha.
"""
import streamlit as st

CSS = """
.lista { display:flex; flex-direction:column; gap:10px; font-family:inherit; }
.tarjeta { display:flex; align-items:center; gap:14px; background:#fff; border:1px solid #E2E8F0;
           border-radius:16px; padding:14px 16px; box-shadow:0 1px 2px rgba(15,23,42,.04);
           user-select:none; -webkit-user-select:none; transition: box-shadow .15s, transform .15s; }
.tarjeta.arrastrando { transition:none; box-shadow:0 10px 25px rgba(79,70,229,.25); border-color:#A5B4FC; position:relative; z-index:2; }
.asa { touch-action:none; cursor:grab; color:#94A3B8; padding:6px 2px; font-size:22px; }
.asa:active { cursor:grabbing; }
.icono { width:42px; height:42px; border-radius:12px; display:flex; align-items:center; justify-content:center;
         color:#fff; flex:none; }
.ms { font-family:"Material Symbols Rounded"; font-size:22px; line-height:1; font-feature-settings:"liga";
      font-weight:normal; font-style:normal; }
.texto { flex:1; min-width:0; }
.nombre { font-weight:700; color:#0F172A; font-size:15px; }
.desc { color:#64748B; font-size:13px; }
.derecha { text-align:right; flex:none; }
.insignia { display:inline-block; color:#fff; font-weight:700; font-size:12px; padding:3px 10px; border-radius:999px; }
.peso { font-family:ui-monospace, monospace; color:#94A3B8; font-size:11px; margin-top:3px; }
.flechas { display:flex; flex-direction:column; gap:2px; flex:none; }
.flechas button { border:none; background:transparent; cursor:pointer; color:#64748B; padding:2px 4px;
                  border-radius:6px; font-size:18px; line-height:1; }
.flechas button:hover:not(:disabled) { background:#EEF2FF; color:#4F46E5; }
.flechas button:disabled { color:#CBD5E1; cursor:default; }
@media (max-width: 640px) {
  .tarjeta { gap:10px; padding:12px; }
  .desc { display:none; }
  .etiqueta { display:none; }   /* en el celular la insignia queda en «#1» */
  .icono { width:36px; height:36px; }
}
"""

JS = """
export default function({ parentElement, data, setStateValue }) {
  const raiz = parentElement.querySelector('#raiz');
  let orden = [...data.orden];
  const porId = Object.fromEntries(data.items.map(i => [i.id, i]));
  const COLORES = ['#4F46E5', '#2563EB', '#334155', '#64748B'];  // la última siempre gris
  const ETIQUETAS = ['Prioridad máxima', 'Alta prioridad', 'Prioridad media', 'Menor prioridad'];
  const n = orden.length;
  const pesoDe = (pos) => n - pos;          // igual que pesos_por_posicion en el motor

  const enviar = () => setStateValue('orden', [...orden]);
  const mover = (i, j) => { const [x] = orden.splice(i, 1); orden.splice(j, 0, x); };

  function dibujar() {
    raiz.innerHTML = '';
    const lista = document.createElement('div'); lista.className = 'lista';
    orden.forEach((id, pos) => {
      const it = porId[id];
      const t = document.createElement('div'); t.className = 'tarjeta'; t.dataset.id = id;
      const etiqueta = pos === n - 1 && n > 1 ? ETIQUETAS[3] : ETIQUETAS[Math.min(pos, 2)];
      t.innerHTML = `
        <div class="asa ms" title="Arrastra para ordenar">drag_indicator</div>
        <div class="icono" style="background:${it.color}"><span class="ms">${it.icono}</span></div>
        <div class="texto"><div class="nombre">${it.nombre}</div><div class="desc">${it.desc}</div></div>
        <div class="derecha"><span class="insignia" style="background:${pos === n - 1 && n > 1 ? COLORES[3] : COLORES[Math.min(pos, 2)]}">#${pos + 1}<span class="etiqueta"> ${etiqueta}</span></span>
          <div class="peso">peso ${pesoDe(pos)}</div></div>
        <div class="flechas"><button class="ms" data-d="-1" ${pos === 0 ? 'disabled' : ''} title="Subir">arrow_upward</button>
          <button class="ms" data-d="1" ${pos === n - 1 ? 'disabled' : ''} title="Bajar">arrow_downward</button></div>`;
      t.querySelectorAll('.flechas button').forEach(b => b.onclick = () => {
        mover(pos, pos + Number(b.dataset.d)); dibujar(); enviar();
      });
      lista.append(t);
    });
    raiz.append(lista);
    activarArrastre(lista);
  }

  function activarArrastre(lista) {
    let tarjeta = null, inicioY = 0;
    // Mientras se arrastra, escuchamos el movimiento en toda la ventana (más robusto que
    // capturar el puntero: sigue funcionando aunque el cursor salga de la lista).
    const mover_ = (e) => {
      if (!tarjeta) return;
      e.preventDefault();
      tarjeta.style.transform = `translateY(${e.clientY - inicioY}px)`;
      // Si pasó la mitad de la vecina, intercambiamos posiciones en el DOM
      const hermanas = [...lista.children];
      const i = hermanas.indexOf(tarjeta);
      // Medimos con getBoundingClientRect (offsetHeight vale 0 dentro del componente)
      const r = tarjeta.getBoundingClientRect(); const centro = r.top + r.height / 2;
      const arriba = hermanas[i - 1], abajo = hermanas[i + 1];
      const ra = arriba && arriba.getBoundingClientRect(), rb = abajo && abajo.getBoundingClientRect();
      if (ra && centro < ra.top + ra.height / 2) {
        const antes = tarjeta.getBoundingClientRect().top;
        lista.insertBefore(tarjeta, arriba);
        inicioY -= antes - tarjeta.getBoundingClientRect().top;   // compensar el salto en el DOM
      } else if (rb && centro > rb.top + rb.height / 2) {
        const antes = tarjeta.getBoundingClientRect().top;
        lista.insertBefore(abajo, tarjeta);
        inicioY -= antes - tarjeta.getBoundingClientRect().top;
      }
      tarjeta.style.transform = `translateY(${e.clientY - inicioY}px)`;
    };
    const soltar = () => {
      window.removeEventListener('pointermove', mover_);
      window.removeEventListener('pointerup', soltar);
      window.removeEventListener('pointercancel', soltar);
      if (!tarjeta) return;
      tarjeta = null;
      const nuevo = [...lista.children].map(t => t.dataset.id);
      const cambio = nuevo.join() !== orden.join();
      orden = nuevo; dibujar();
      if (cambio) enviar();
    };
    lista.addEventListener('pointerdown', (e) => {
      const t = e.target.closest('.tarjeta'); if (!t || e.target.closest('.flechas')) return;
      // Con el dedo solo se arrastra desde el asa (el resto deja desplazar la página)
      if (e.pointerType === 'touch' && !e.target.closest('.asa')) return;
      tarjeta = t; inicioY = e.clientY; t.classList.add('arrastrando'); e.preventDefault();
      window.addEventListener('pointermove', mover_, { passive: false });
      window.addEventListener('pointerup', soltar);
      window.addEventListener('pointercancel', soltar);
    });
  }

  dibujar();
}
"""

_lista = st.components.v2.component("lista_prioridades", html='<div id="raiz"></div>', css=CSS, js=JS)


def lista_prioridades(items: list[dict], orden: list[str], key: str) -> list[str]:
    """Muestra las tarjetas en `orden` y devuelve el orden elegido (lista de ids).

    items: [{"id", "nombre", "desc", "icono" (Material), "color"}]
    """
    r = _lista(key=key, data={"items": items, "orden": orden}, default={"orden": orden},
               on_orden_change=lambda: None)
    nuevo = [i for i in r.orden if i in orden]
    return nuevo if sorted(nuevo) == sorted(orden) else orden
