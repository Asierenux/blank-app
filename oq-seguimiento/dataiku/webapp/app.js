/* Webapp "Agenda OQ" - pestaña JS */
(function () {
  var URL = function (p) { return getWebAppBackendUrl(p); };
  var COLOR = { OCT1: 'var(--oct1)', OCT2: 'var(--oct2)', OCT3: 'var(--oct3)', EXT: 'var(--ext)' };
  var TALLERES = ['Todos', 'OCT1', 'OCT2', 'OCT3', 'EXT'];
  var PASOS = [['Todos', ''], ['Preparación', 'PREPARACION'], ['Confección', 'CONFECCION'], ['Terminación', 'TERMINACION']];
  var DIAS = ['Domingo', 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado'];
  var ICONO = { 'Pendiente': '○', 'Vencida': '!', 'Seguida': '✓', 'Éxito': '✓', 'Parcial': '◐', 'No éxito': '✕', 'Anulada': '⊘' };

  var S = { filas: [], hoy: '', usuario: {}, resultados: [], vista: 'semana', lunes: null, taller: 'Todos', paso: '', q: '', sel: null, res: 'Pendiente' };
  try { S.taller = localStorage.getItem('oq_taller') || 'Todos'; S.paso = localStorage.getItem('oq_paso') || ''; } catch (e) {}

  var $ = function (id) { return document.getElementById(id); };
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function iso(d) { return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); }
  function fecha(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function suma(s, n) { var d = fecha(s); d.setDate(d.getDate() + n); return iso(d); }
  function dmy(s) { if (!s) return ''; var p = s.split('-'); return p[2] + '/' + p[1] + '/' + p[0]; }
  function lunesDe(s) { var d = fecha(s); var w = (d.getDay() + 6) % 7; d.setDate(d.getDate() - w); return iso(d); }
  function colorTaller(t) { for (var k in COLOR) if ((t || '').indexOf(k) >= 0) return COLOR[k]; return 'var(--gris)'; }
  function util(v) { v = (v || '').trim().toLowerCase(); return v && v !== '-' && v !== 'ras'; }
  function cls(e) { return (e || '').split(' ')[0]; }

  // ---------- recursos de marca (logo y fuentes desde la carpeta oq_recursos)
  $('logo').src = URL('/recurso/logo_michelin_blanco.png');
  var st = document.createElement('style');
  st.textContent = "@font-face{font-family:BIB;src:url(" + URL('/recurso/BIB-Bold.ttf') + ")}" +
    "@font-face{font-family:Noto;src:url(" + URL('/recurso/NotoSans-Regular.ttf') + ")}" +
    "@font-face{font-family:Noto;font-weight:700;src:url(" + URL('/recurso/NotoSans-Bold.ttf') + ")}";
  document.head.appendChild(st);

  // fondo de la cabecera (mismo patrón que la app de CAB): primera imagen que exista en oq_recursos
  (function fondo(nombres) {
    if (!nombres.length) return;
    var im = new Image(), u = URL('/recurso/' + nombres[0]);
    im.onload = function () { document.querySelector('.hero').style.setProperty('--patron', 'url("' + u + '")'); };
    im.onerror = function () { fondo(nombres.slice(1)); };
    im.src = u;
  })(['patron.webp', 'fondo_cabecera.png', 'fondo_cabecera.jpg', 'fondo_cabecera.svg']);

  // ---------- filtros
  function pintaFiltros() {
    $('fTaller').innerHTML = TALLERES.map(function (t) { return '<button class="chip' + (S.taller === t ? ' on' : '') + '" data-t="' + t + '">' + t + '</button>'; }).join('');
    $('fPaso').innerHTML = PASOS.map(function (p) { return '<button class="chip' + (S.paso === p[1] ? ' on' : '') + '" data-p="' + p[1] + '">' + p[0] + '</button>'; }).join('');
  }
  $('fTaller').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; S.taller = b.dataset.t; try { localStorage.setItem('oq_taller', S.taller); } catch (x) {} pinta(); };
  $('fPaso').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; S.paso = b.dataset.p; try { localStorage.setItem('oq_paso', S.paso); } catch (x) {} pinta(); };
  $('tabs').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; S.vista = b.dataset.v; pinta(); };

  function filtradas() {
    return S.filas.filter(function (f) {
      if (S.taller !== 'Todos' && (f.TALLER || '').indexOf(S.taller) < 0) return false;
      if (S.paso && !util(f[S.paso])) return false;
      return true;
    });
  }

  // ---------- KPIs
  function pintaKpis(fs) {
    var hoy = S.hoy, fin = suma(S.lunes, 6);
    var nHoy = fs.filter(function (f) { return f.FECHA_PREVISTA === hoy; }).length;
    var nSem = fs.filter(function (f) { return f.FECHA_PREVISTA >= S.lunes && f.FECHA_PREVISTA <= fin; }).length;
    var nVen = fs.filter(function (f) { return f.ESTADO === 'Vencida'; }).length;
    var conRes = fs.filter(function (f) { return ['Éxito', 'Parcial', 'No éxito'].indexOf(f.RESULTADO) >= 0; });
    var pct = conRes.length ? Math.round(100 * conRes.filter(function (f) { return f.RESULTADO === 'Éxito'; }).length / conRes.length) + '%' : '–';
    $('kpis').innerHTML = '<div class="k y"><b>' + nHoy + '</b><span>Hoy</span></div>' +
      '<div class="k"><b>' + nSem + '</b><span>Semana mostrada</span></div>' +
      '<div class="k r"><b>' + nVen + '</b><span>Vencidas sin seguir</span></div>' +
      '<div class="k"><b>' + pct + '</b><span>Éxito (con resultado)</span></div>';
  }

  // ---------- tarjeta
  function tarjeta(f) {
    var c = colorTaller(f.TALLER), e = f.ESTADO;
    var pasos = [['PREPARACION', 'PREPARACIÓN', 'p-prep'], ['CONFECCION', 'CONFECCIÓN', 'p-conf'], ['TERMINACION', 'TERMINACIÓN', 'p-term']]
      .filter(function (p) { return util(f[p[0]]); })
      .map(function (p) { return '<span class="paso ' + p[2] + '"><b>' + p[1] + '</b><span>' + esc(f[p[0]]) + '</span></span>'; }).join('');
    var h = '<div class="card ' + cls(e) + '" style="border-left-color:' + c + '" data-id="' + esc(f.AGENDA_ID) + '">' +
      '<div class="c1"><div class="oq">' + esc(f.OQ_ID) + '</div><span class="tg" style="color:' + c + ';border-color:' + c + '">' + esc(f.TALLER || '—') + '</span></div>' +
      '<div class="c2"><div class="mot">' + esc(f.MOTIVO || f.NOMBRE) + '</div>' + (pasos ? '<div class="pasos">' + pasos + '</div>' : '');
    if (f.TIPO_FECHA === 'APROXIMADA' && f.FECHA_TEXTO_ORIGINAL) h += '<div class="aprox">Fecha aproximada: ' + esc(f.FECHA_TEXTO_ORIGINAL) + '</div>';
    if (f.COMENTARIOS) h += '<div class="com" style="border-left-color:' + c + '"><i style="color:' + c + '">COMENTARIO DE ' + esc(f.TALLER) + (f.SEGUIDO_POR ? ' · ' + esc(f.SEGUIDO_POR) : '') + '</i>' + esc(f.COMENTARIOS) + '</div>';
    if (f.PASO_ANTERIOR) h += '<div class="ant"><i>PASO ANTERIOR</i>' + esc(f.PASO_ANTERIOR) + '</div>';
    h += '</div><div class="c3"><div>' + esc(f.SOLICITANTE) + '</div>' + (f.CODIGOS ? '<div class="cod">Cód. ' + esc(f.CODIGOS) + '</div>' : '') + '</div>' +
      '<div class="c4"><span class="st ' + cls(e) + '">' + (ICONO[e] || '') + ' ' + esc(e) + '</span>' + (f.FECHA_PREVISTA === S.hoy ? '<span class="hoyb">Hoy</span>' : '') + '</div></div>';
    return h;
  }
  function porDia(fs, desc) {
    var g = {};
    fs.forEach(function (f) { var k = f.FECHA_PREVISTA || 'sin'; (g[k] = g[k] || []).push(f); });
    var ks = Object.keys(g).sort(); if (desc) ks.reverse();
    if (!ks.length) return '<div class="vacio">No hay OQ con estos filtros.</div>';
    return ks.map(function (k) {
      var t = k === 'sin' ? 'Sin fecha' : DIAS[fecha(k).getDay()] + ' ' + dmy(k);
      return '<div class="dh"><span class="dn">' + t + '</span>' + (k === S.hoy ? '<span class="hoyb">HOY</span>' : '') +
        '<span class="cnt">' + g[k].length + ' OQ</span></div>' + g[k].map(tarjeta).join('');
    }).join('');
  }

  // ---------- vistas
  function pinta() {
    pintaFiltros();
    document.querySelectorAll('#tabs button').forEach(function (b) { b.classList.toggle('on', b.dataset.v === S.vista); });
    var fs = filtradas(); pintaKpis(fs);
    var fin = suma(S.lunes, 6);
    if (S.vista === 'semana') {
      $('barra').innerHTML = '<span class="tit">Semana del ' + dmy(S.lunes) + ' al ' + dmy(fin) + '</span>' +
        '<button id="bAnt">‹ Anterior</button><button id="bEsta">Esta semana</button><button id="bSig">Siguiente ›</button>';
      $('lista').innerHTML = porDia(fs.filter(function (f) { return f.FECHA_PREVISTA >= S.lunes && f.FECHA_PREVISTA <= fin; }));
      $('bAnt').onclick = function () { S.lunes = suma(S.lunes, -7); pinta(); };
      $('bSig').onclick = function () { S.lunes = suma(S.lunes, 7); pinta(); };
      $('bEsta').onclick = function () { S.lunes = lunesDe(S.hoy); pinta(); };
    } else if (S.vista === 'pendientes') {
      var v = fs.filter(function (f) { return f.ESTADO === 'Vencida'; });
      $('barra').innerHTML = '<span class="tit">Vencidas sin seguir (' + v.length + ')</span>';
      $('lista').innerHTML = v.length ? porDia(v, true) : '<div class="vacio">Todo al día: no hay OQ vencidas sin seguir.</div>';
    } else if (S.vista === 'buscar') {
      $('barra').innerHTML = '<span class="tit">Buscar</span><input id="q" placeholder="Número de OQ, motivo, solicitante, código…" value="' + esc(S.q) + '">';
      var q = S.q.trim().toLowerCase();
      var r = q ? fs.filter(function (f) { return [f.OQ_ID, f.MOTIVO, f.NOMBRE, f.SOLICITANTE, f.CODIGOS, f.REFERENCIA, f.COMENTARIOS].join(' ').toLowerCase().indexOf(q) >= 0; }) : [];
      $('lista').innerHTML = q ? porDia(r.slice(0, 200), true) : '<div class="vacio">Escribe para buscar en todas las OQ.</div>';
      var inp = $('q'); inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length);
      inp.oninput = function () { S.q = inp.value; pinta(); };
    } else {
      $('barra').innerHTML = '<span class="tit">Análisis por taller</span>';
      $('lista').innerHTML = analisis(fs);
    }
  }
  function analisis(fs) {
    var t = {};
    fs.forEach(function (f) {
      var k = f.TALLER || '—', a = t[k] = t[k] || { n: 0, pasadas: 0, seg: 0, ven: 0, exito: 0, conRes: 0 };
      a.n++;
      if (f.FECHA_PREVISTA && f.FECHA_PREVISTA < S.hoy) { a.pasadas++; if (f.SEGUIDO === 'Sí' || f.ESTADO !== 'Vencida') a.seg++; }
      if (f.ESTADO === 'Vencida') a.ven++;
      if (['Éxito', 'Parcial', 'No éxito'].indexOf(f.RESULTADO) >= 0) { a.conRes++; if (f.RESULTADO === 'Éxito') a.exito++; }
    });
    var filas = Object.keys(t).sort().map(function (k) {
      var a = t[k], ps = a.pasadas ? Math.round(100 * a.seg / a.pasadas) : 0, pe = a.conRes ? Math.round(100 * a.exito / a.conRes) : null;
      return '<tr><td><b>' + esc(k) + '</b></td><td>' + a.n + '</td><td>' + a.pasadas + '</td>' +
        '<td><div style="display:flex;align-items:center;gap:8px"><div class="bar"><i style="width:' + ps + '%"></i></div>' + ps + '%</div></td>' +
        '<td>' + a.ven + '</td><td>' + (pe === null ? '–' : pe + '% (' + a.conRes + ')') + '</td></tr>';
    }).join('');
    return '<table class="tabla"><tr><th>Taller</th><th>OQ</th><th>Con fecha pasada</th><th>% seguidas</th><th>Vencidas</th><th>% éxito (con resultado)</th></tr>' + filas + '</table>' +
      '<p class="cnt" style="margin-top:12px">Se aplica el filtro de paso. Los datos completos están en la carpeta oq_seguimiento para analizarlos en Dataiku.</p>';
  }

  // ---------- ficha lateral
  $('lista').onclick = function (e) { var c = e.target.closest('.card'); if (c) abre(c.dataset.id); };
  function dato(t, v) { return v ? '<div class="dato"><i>' + t + '</i><div>' + esc(v) + '</div></div>' : ''; }
  function abre(id) {
    var f = S.filas.filter(function (x) { return x.AGENDA_ID === id; })[0]; if (!f) return;
    S.sel = f; S.res = f.RESULTADO || 'Pendiente';
    var c = colorTaller(f.TALLER);
    $('fichaCab').innerHTML = '<div class="t"><span class="oq">' + esc(f.OQ_ID) + '</span><span class="tg" style="color:#fff;background:' + c + ';border-color:' + c + '">' + esc(f.TALLER) + '</span>' +
      '<span class="st ' + cls(f.ESTADO) + '">' + (ICONO[f.ESTADO] || '') + ' ' + esc(f.ESTADO) + '</span><button class="x" id="bX" aria-label="Cerrar">×</button></div>' +
      '<div class="m">' + esc(f.MOTIVO || f.NOMBRE) + '</div><div class="m">Prevista: <b style="color:#FCE500">' + (dmy(f.FECHA_PREVISTA) || 'sin fecha') + '</b>' + (f.SOLICITANTE ? ' · Solicitante: ' + esc(f.SOLICITANTE) : '') + '</div>';
    $('detalle').innerHTML = '<h3>Qué hay que hacer</h3>' + dato('TAREAS DEL TALLER', f.TAREAS_TALLER) + dato('TAREAS FP / DM', f.TAREAS_FP_DM) +
      dato('PREPARACIÓN', util(f.PREPARACION) && f.PREPARACION) + dato('CONFECCIÓN', util(f.CONFECCION) && f.CONFECCION) + dato('TERMINACIÓN', util(f.TERMINACION) && f.TERMINACION) +
      dato('PASO ANTERIOR', f.PASO_ANTERIOR) + dato('DURACIÓN', f.DURACION) + dato('CÓDIGOS', f.CODIGOS) + dato('REFERENCIA', f.REFERENCIA) + dato('DIMENSIONES', f.DIMENSIONES) +
      dato('FECHA EN EL EXCEL', f.FECHA_TEXTO_ORIGINAL) + (f.ACTUALIZADO_EN ? dato('ÚLTIMO CAMBIO', f.ACTUALIZADO_EN + ' · ' + f.ACTUALIZADO_POR) : '');
    $('eSeguido').checked = f.SEGUIDO === 'Sí';
    $('eFecha').value = f.FECHA_SEGUIMIENTO || '';
    $('eComentarios').value = f.COMENTARIOS || '';
    $('ePor').value = f.SEGUIDO_POR || S.usuario.nombre || '';
    pintaResultados(); $('aviso').textContent = '';
    $('bX').onclick = cierra;
    $('velo').classList.add('on'); $('ficha').classList.add('on'); $('ficha').setAttribute('aria-hidden', 'false');
  }
  function pintaResultados() {
    $('eResultado').innerHTML = S.resultados.map(function (r) {
      return '<button type="button" class="r-' + cls(r) + (S.res === r ? ' on' : '') + '" data-r="' + r + '">' + (ICONO[r] || '') + ' ' + r + '</button>';
    }).join('');
  }
  $('eResultado').onclick = function (e) {
    var b = e.target.closest('button'); if (!b) return; S.res = b.dataset.r; pintaResultados();
    if (S.res !== 'Pendiente' && !$('eSeguido').checked) $('eSeguido').checked = true;
    if ($('eSeguido').checked && !$('eFecha').value) $('eFecha').value = S.hoy;
  };
  $('eSeguido').onchange = function () { if (this.checked && !$('eFecha').value) $('eFecha').value = S.hoy; };
  $('bHoy').onclick = function () { $('eFecha').value = S.hoy; $('eSeguido').checked = true; };
  $('bAyer').onclick = function () { $('eFecha').value = suma(S.hoy, -1); $('eSeguido').checked = true; };
  function cierra() { $('velo').classList.remove('on'); $('ficha').classList.remove('on'); $('ficha').setAttribute('aria-hidden', 'true'); }
  $('velo').onclick = cierra; $('bCerrar').onclick = cierra;
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') cierra(); });

  $('bGuardar').onclick = function () {
    var f = S.sel; if (!f) return;
    var cuerpo = { AGENDA_ID: f.AGENDA_ID, SEGUIDO: $('eSeguido').checked, FECHA_SEGUIMIENTO: $('eFecha').value,
      RESULTADO: S.res, COMENTARIOS: $('eComentarios').value, SEGUIDO_POR: $('ePor').value };
    if (cuerpo.SEGUIDO && !cuerpo.FECHA_SEGUIMIENTO) { $('aviso').style.color = 'var(--ko)'; $('aviso').textContent = 'Pon la fecha real de seguimiento.'; return; }
    $('bGuardar').disabled = true; $('aviso').style.color = 'var(--soft)'; $('aviso').textContent = 'Guardando…';
    fetch(URL('/api/seguimiento'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || 'Error'); return j; }); })
      .then(function () { return carga(); })
      .then(function () { $('aviso').style.color = 'var(--ok)'; $('aviso').textContent = '✓ Guardado'; setTimeout(cierra, 500); })
      .catch(function (err) { $('aviso').style.color = 'var(--ko)'; $('aviso').textContent = 'No se ha podido guardar: ' + err.message; })
      .then(function () { $('bGuardar').disabled = false; });
  };

  // ---------- carga
  var t0 = Date.now();
  function carga() {
    return fetch(URL('/api/datos')).then(function (r) {
      return r.json().catch(function () { throw new Error('el backend respondió ' + r.status + ' (mira la pestaña Log)'); })
        .then(function (d) { d._status = r.status; return d; });
    }).then(function (d) {
      if (d._status === 202 || d.cargando) {
        $('lista').innerHTML = '<div class="vacio">Leyendo la lista de SharePoint… ' + Math.round((Date.now() - t0) / 1000) + ' s</div>';
        return new Promise(function (ok) { setTimeout(ok, 2000); }).then(carga);
      }
      if (!d.filas) throw new Error(d.error || 'sin datos');
      S.filas = d.filas; S.hoy = d.hoy; S.usuario = d.usuario || {}; S.resultados = d.resultados;
      if (!S.lunes) S.lunes = lunesDe(S.hoy);
      $('usuario').textContent = (S.usuario.nombre || S.usuario.login || 'Usuario') + ' · Seguimiento';
      pinta();
    }).catch(function (e) { $('lista').innerHTML = '<div class="vacio">No se han podido cargar los datos de SharePoint.<br><small>' + esc(e.message) + '</small></div>'; });
  }
  carga();
})();
