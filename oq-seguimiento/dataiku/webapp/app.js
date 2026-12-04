/* Webapp "Agenda OQ" - pestaña JS */
(function () {
  var URL = function (p) { return getWebAppBackendUrl(p); };
  var COLOR = { OCT1: 'var(--oct1)', OCT2: 'var(--oct2)', OCT3: 'var(--oct3)', EXT: 'var(--ext)' };
  var TALLERES = ['Todos', 'OCT1', 'OCT2', 'OCT3', 'EXT'];
  var PASOS = [['Todos', ''], ['Preparación', 'PREPARACION'], ['Confección', 'CONFECCION'], ['Terminación', 'TERMINACION']];
  var DIAS = ['Domingo', 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado'];
  var ICONO = { 'Pendiente': '○', 'Vencida': '!', 'Seguida': '✓', 'Éxito': '✓', 'Parcial': '◐', 'No éxito': '✕', 'Anulada': '⊘' };

  var S = { filas: [], hoy: '', usuario: {}, resultados: [], vista: 'semana', lunes: null, taller: 'Todos', paso: '', q: '', sel: null, res: 'Pendiente' };
  try { S.taller = localStorage.getItem('oq_taller') || 'Todos'; S.paso = localStorage.getItem('oq_paso') || ''; S.periodo = localStorage.getItem('oq_periodo') || ''; } catch (e) {}
  S.periodo = S.periodo || 'anio';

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
    im.onload = function () { document.documentElement.style.setProperty('--patron', 'url("' + u + '")'); };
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
      '<div class="c4"><span class="st ' + cls(e) + '">' + (ICONO[e] || '') + ' ' + esc(e) + '</span>' + finBadge(f) + (f.FECHA_PREVISTA === S.hoy ? '<span class="hoyb">Hoy</span>' : '') + '</div></div>';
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
      $('barra').innerHTML = '<span class="tit">Análisis</span><div class="seg" id="per">' +
        [['3m', 'Últimos 3 meses'], ['anio', 'Este año'], ['todo', 'Todo']].map(function (p) { return '<button data-p="' + p[0] + '" class="' + (S.periodo === p[0] ? 'on' : '') + '">' + p[1] + '</button>'; }).join('') + '</div>';
      $('lista').innerHTML = analisis(fs);
      $('per').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; S.periodo = b.dataset.p; try { localStorage.setItem('oq_periodo', S.periodo); } catch (x) {} pinta(); };
    }
  }
  // ---------- análisis
  var MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
  var RES_COL = { 'Éxito': '#12926A', 'Parcial': '#E08A00', 'No éxito': '#D93A2B', 'Anulada': '#8A8FA3', 'Sin resultado': '#D0D5DD' };
  var CON_RES = ['Éxito', 'Parcial', 'No éxito'];
  function dias(a, b) { return Math.round((Date.UTC(+b.slice(0, 4), +b.slice(5, 7) - 1, +b.slice(8, 10)) - Date.UTC(+a.slice(0, 4), +a.slice(5, 7) - 1, +a.slice(8, 10))) / 864e5); }
  function pct(a, b) { return b ? Math.round(100 * a / b) : null; }
  function pc(v) { return v === null ? '–' : v + '%'; }
  function resDe(f) { return CON_RES.concat(['Anulada']).indexOf(f.RESULTADO) >= 0 ? f.RESULTADO : 'Sin resultado'; }
  function apila(cuenta, total) {
    return '<div class="stk">' + Object.keys(RES_COL).map(function (k) {
      return cuenta[k] ? '<i style="width:' + (100 * cuenta[k] / total) + '%;background:' + RES_COL[k] + '" title="' + k + ': ' + cuenta[k] + '"></i>' : '';
    }).join('') + '</div>';
  }
  function grupo(fs, clave) {
    var g = {};
    fs.forEach(function (f) {
      [].concat(clave(f)).forEach(function (k) {
        if (!k) return;
        var a = g[k] = g[k] || { k: k, n: 0, pas: 0, seg: 0, ven: 0, conRes: 0, exito: 0, ret: [], res: {} };
        a.n++;
        var pasada = f.FECHA_PREVISTA && f.FECHA_PREVISTA < S.hoy;
        if (pasada) { a.pas++; if (f.ESTADO !== 'Vencida') a.seg++; }
        if (f.ESTADO === 'Vencida') a.ven++;
        var r = resDe(f); a.res[r] = (a.res[r] || 0) + 1;
        if (pasada && CON_RES.indexOf(f.RESULTADO) >= 0) { a.conRes++; if (f.RESULTADO === 'Éxito') a.exito++; }
        if (f.FECHA_SEGUIMIENTO && f.FECHA_PREVISTA) a.ret.push(dias(f.FECHA_PREVISTA, f.FECHA_SEGUIMIENTO));
      });
    });
    return Object.keys(g).map(function (k) { var a = g[k]; a.retMed = a.ret.length ? Math.round(10 * a.ret.reduce(function (x, y) { return x + y; }, 0) / a.ret.length) / 10 : null; return a; });
  }
  function enPeriodo(f) {
    if (!f.FECHA_PREVISTA) return S.periodo === 'todo';
    if (S.periodo === 'todo') return true;
    if (S.periodo === 'anio') return f.FECHA_PREVISTA.slice(0, 4) === S.hoy.slice(0, 4);
    return f.FECHA_PREVISTA >= suma(S.hoy, -91) && f.FECHA_PREVISTA <= S.hoy;
  }
  function analisis(todas) {
    var fs = todas.filter(enPeriodo), tot = grupo(fs, function () { return 'T'; })[0];
    if (!tot) return '<div class="vacio">No hay OQ en este periodo con los filtros elegidos.</div>';
    var pS = pct(tot.seg, tot.pas), pR = pct(tot.conRes, tot.pas), pE = pct(tot.exito, tot.conRes);
    var sinCerrar = fs.filter(function (f) { return f.FECHA_PREVISTA && f.FECHA_PREVISTA < S.hoy && f.ESTADO !== 'Vencida' && resDe(f) === 'Sin resultado'; })
      .sort(function (a, b) { return a.FECHA_PREVISTA < b.FECHA_PREVISTA ? -1 : 1; });
    var fin = finales(fs);
    var h = '<div class="an-kpis">' +
      '<div class="ak"><b>' + tot.n + '</b><span>OQ en el periodo</span></div>' +
      '<div class="ak ok"><b>' + pc(pS) + '</b><span>Seguidas (de ' + tot.pas + ' con fecha pasada)</span></div>' +
      '<div class="ak ' + (pR !== null && pR < 50 ? 'ko' : 'az') + '"><b>' + pc(pR) + '</b><span>Con resultado (trazabilidad para el emisor)</span></div>' +
      '<div class="ak ok"><b>' + pc(pE) + '</b><span>Éxito sobre las que tienen resultado</span></div>' +
      '<div class="ak"><b>' + (tot.retMed === null ? '–' : (tot.retMed > 0 ? '+' : '') + tot.retMed + ' d') + '</b><span>Desfase medio seguimiento vs. prevista</span></div>' +
      '<div class="ak ' + (tot.ven ? 'ko' : '') + '"><b>' + tot.ven + '</b><span>Vencidas sin seguir</span></div>' +
      '<div class="ak fin-k"><b>' + fin.cerr + ' / ' + fin.n + '</b><span>OQ cerradas con resultado final (' + pc(pct(fin.cerr, fin.n)) + ')</span></div></div>';
    // evolución mensual
    var m = {}; fs.forEach(function (f) { if (!f.FECHA_PREVISTA) return; var k = f.FECHA_PREVISTA.slice(0, 7), r = f.ESTADO === 'Vencida' ? 'Vencida' : resDe(f); m[k] = m[k] || { n: 0 }; m[k].n++; m[k][r] = (m[k][r] || 0) + 1; });
    var ks = Object.keys(m).sort().slice(-12), mx = Math.max.apply(null, ks.map(function (k) { return m[k].n; }).concat([1]));
    var colM = Object.assign({ 'Vencida': '#7A1F14' }, RES_COL);
    h += '<div class="an-grid"><div class="an-card ancho"><h4>Evolución mensual <small>OQ por mes y cómo han terminado</small></h4><div class="meses">' + ks.map(function (k) {
      return '<div class="mes" title="' + m[k].n + ' OQ"><span class="mn">' + m[k].n + '</span><div class="col" style="height:' + (100 * m[k].n / mx) + '%">' +
        ['Sin resultado', 'Anulada', 'No éxito', 'Parcial', 'Éxito', 'Vencida'].map(function (r) { return m[k][r] ? '<i style="flex:' + m[k][r] + ';background:' + colM[r] + '" title="' + r + ': ' + m[k][r] + '"></i>' : ''; }).join('') +
        '</div><span class="ml">' + MESES[+k.slice(5, 7) - 1] + (k.slice(5, 7) === '01' || k === ks[0] ? ' ' + k.slice(2, 4) : '') + '</span></div>';
    }).join('') + '</div>' + leyenda(colM) + '</div>';
    // resultados
    h += '<div class="an-card"><h4>Cómo han terminado <small>OQ con fecha pasada</small></h4>' + (function () {
      var pas = fs.filter(function (f) { return f.FECHA_PREVISTA && f.FECHA_PREVISTA < S.hoy; }), c = {};
      pas.forEach(function (f) { var r = resDe(f); c[r] = (c[r] || 0) + 1; });
      return apila(c, pas.length || 1) + '<div class="hb-lista">' + Object.keys(RES_COL).map(function (k) {
        return '<div class="hb"><span class="hb-k"><i class="pto" style="background:' + RES_COL[k] + '"></i>' + k + '</span><b>' + (c[k] || 0) + '</b><span class="hb-p">' + pc(pct(c[k] || 0, pas.length)) + '</span></div>';
      }).join('') + '</div>';
    })() + '</div>';
    // puestos
    var pu = grupo(fs, function (f) { return ['PREPARACION', 'CONFECCION', 'TERMINACION'].filter(function (p) { return util(f[p]); }).map(function (p) { return f[p].replace(/\s+/g, '').toUpperCase(); }); })
      .sort(function (a, b) { return b.n - a.n; }).slice(0, 10), mp = pu.length ? pu[0].n : 1;
    h += '<div class="an-card"><h4>Puestos con más OQ <small>top 10 · preparación, confección y terminación</small></h4>' + pu.map(function (a) {
      return '<div class="hbar"><span class="hb-k">' + esc(a.k) + '</span><div class="hb-b"><i style="width:' + (100 * a.n / mp) + '%"></i></div><b>' + a.n + '</b><span class="hb-p">' + (a.conRes ? pc(pct(a.exito, a.conRes)) + ' éxito' : '') + '</span></div>';
    }).join('') + '</div>';
    // talleres
    h += '<div class="an-card ancho"><h4>Por taller</h4>' + tablaGrupo(grupo(fs, function (f) { return f.TALLER || '—'; }).sort(function (a, b) { return a.k < b.k ? -1 : 1; }), 'Taller') + '</div>';
    // solicitantes
    h += '<div class="an-card ancho"><h4>Por solicitante <small>¿reciben resultado de sus OQ?</small></h4>' + tablaGrupo(grupo(fs, function (f) { return (f.SOLICITANTE || '—').trim().replace(/\s+/g, ' ').replace(/\.\s*/g, '. ').trim().toUpperCase(); }).sort(function (a, b) { return b.n - a.n; }).slice(0, 15), 'Solicitante') + '</div>';
    // resultado final por OQ
    h += '<div class="an-card"><h4>Resultado final de las OQ <small>' + fin.n + ' OQ · lo cierra el emisor</small></h4>' + apila(fin.c, fin.n || 1) +
      '<div class="hb-lista">' + Object.keys(RES_COL).map(function (k) {
        var et = k === 'Sin resultado' ? 'Sin cerrar' : k;
        return '<div class="hb"><span class="hb-k"><i class="pto" style="background:' + RES_COL[k] + '"></i>' + et + '</span><b>' + (fin.c[k] || 0) + '</b><span class="hb-p">' + pc(pct(fin.c[k] || 0, fin.n)) + '</span></div>';
      }).join('') + '</div></div>';
    var dec = {}; fin.lista.forEach(function (o) { if (o.c && o.c.DECISION) dec[o.c.DECISION] = (dec[o.c.DECISION] || 0) + 1; });
    var dk = Object.keys(dec).sort(function (a, b) { return dec[b] - dec[a]; }), dm = dk.length ? dec[dk[0]] : 1;
    h += '<div class="an-card"><h4>Decisiones tomadas <small>OQ cerradas</small></h4>' + (dk.length ? dk.map(function (k) {
      return '<div class="hbar dec"><span class="hb-k">' + esc(k) + '</span><div class="hb-b"><i style="width:' + (100 * dec[k] / dm) + '%"></i></div><b>' + dec[k] + '</b><span></span></div>';
    }).join('') : '<div class="vacio">Aún no hay OQ cerradas con decisión.</div>') + '</div>';
    var pc2 = fin.lista.filter(function (o) { return !o.c && o.terminada; }).sort(function (a, b) { return a.ult < b.ult ? -1 : 1; });
    h += '<div class="an-card ancho"><h4>Pendientes de cierre <small>' + pc2.length + ' OQ con todos sus pasos seguidos y sin resultado final · pulsa para cerrar</small></h4>' +
      (pc2.length ? '<table class="tabla clic"><tr><th>OQ</th><th>Último paso</th><th>Pasos</th><th>Motivo</th><th>Solicitante</th></tr>' + pc2.slice(0, 25).map(function (o) {
        var u = o.pasos[o.pasos.length - 1];
        return '<tr data-id="' + esc(u.AGENDA_ID) + '"><td style="white-space:nowrap"><b>' + esc(o.oq) + '</b></td><td style="white-space:nowrap">' + dmy(o.ult) + '</td><td>' +
          o.pasos.map(function (p) { return '<span class="st ' + cls(p.ESTADO) + '" title="' + esc(p.TALLER) + '">' + esc(p.TALLER || '—') + '</span>'; }).join(' ') + '</td><td>' + esc(u.MOTIVO || u.NOMBRE) + '</td><td>' + esc(u.SOLICITANTE) + '</td></tr>';
      }).join('') + '</table>' + (pc2.length > 25 ? '<p class="cnt">… y ' + (pc2.length - 25) + ' más.</p>' : '') : '<div class="vacio">No hay OQ pendientes de cierre.</div>') + '</div>';
    // pendientes de cerrar
    h += '<div class="an-card ancho"><h4>Seguidas sin resultado <small>' + sinCerrar.length + ' OQ · las más antiguas primero · pulsa para completar</small></h4>' +
      (sinCerrar.length ? '<table class="tabla clic"><tr><th>OQ</th><th>Prevista</th><th>Taller</th><th>Motivo</th><th>Solicitante</th></tr>' + sinCerrar.slice(0, 25).map(function (f) {
        return '<tr data-id="' + esc(f.AGENDA_ID) + '"><td style="white-space:nowrap"><b>' + esc(f.OQ_ID) + '</b></td><td>' + dmy(f.FECHA_PREVISTA) + '</td><td>' + esc(f.TALLER) + '</td><td>' + esc(f.MOTIVO || f.NOMBRE) + '</td><td>' + esc(f.SOLICITANTE) + '</td></tr>';
      }).join('') + '</table>' + (sinCerrar.length > 25 ? '<p class="cnt">… y ' + (sinCerrar.length - 25) + ' más.</p>' : '') : '<div class="vacio">Todas las OQ seguidas tienen resultado.</div>') + '</div></div>';
    return h + '<p class="cnt" style="margin-top:12px">Se aplican los filtros de taller y paso de arriba. Los datos completos están en la carpeta oq_seguimiento.</p>';
  }
  function finales(fs) {
    var g = {};
    fs.forEach(function (f) { (g[f.OQ_BASE] = g[f.OQ_BASE] || []).push(f); });
    var lista = Object.keys(g).map(function (k) {
      var ps = pasosDe(k), c = S.cierres[k];
      var ult = ps.reduce(function (m, p) { return p.FECHA_PREVISTA > m ? p.FECHA_PREVISTA : m; }, '');
      return { oq: k, pasos: ps, c: c, ult: ult, terminada: ps.every(function (p) { return p.ESTADO !== 'Pendiente' && p.ESTADO !== 'Vencida'; }) };
    }), c = {};
    lista.forEach(function (o) { var r = o.c ? o.c.RESULTADO_FINAL : 'Sin resultado'; c[r] = (c[r] || 0) + 1; });
    return { lista: lista, n: lista.length, cerr: lista.filter(function (o) { return o.c; }).length, c: c };
  }
  function leyenda(c) { return '<div class="ley">' + Object.keys(c).map(function (k) { return '<span><i class="pto" style="background:' + c[k] + '"></i>' + k + '</span>'; }).join('') + '</div>'; }
  function tablaGrupo(gs, nombre) {
    return '<div class="tabla-scroll"><table class="tabla"><tr><th>' + nombre + '</th><th>OQ</th><th>% seguidas</th><th>% con resultado</th><th>% éxito</th><th>Desfase medio</th><th>Vencidas</th><th style="min-width:160px">Resultados</th></tr>' +
      gs.map(function (a) {
        var pS = pct(a.seg, a.pas), pR = pct(a.conRes, a.pas);
        return '<tr><td><b>' + esc(a.k) + '</b></td><td>' + a.n + '</td>' +
          '<td><span class="sem ' + (pS === null ? '' : pS >= 90 ? 'ok' : pS >= 70 ? 'pa' : 'ko') + '">' + pc(pS) + '</span></td>' +
          '<td><span class="sem ' + (pR === null ? '' : pR >= 70 ? 'ok' : pR >= 40 ? 'pa' : 'ko') + '">' + pc(pR) + '</span></td>' +
          '<td>' + (a.conRes ? pc(pct(a.exito, a.conRes)) + ' <small>(' + a.conRes + ')</small>' : '–') + '</td>' +
          '<td>' + (a.retMed === null ? '–' : (a.retMed > 0 ? '+' : '') + a.retMed + ' d') + '</td>' +
          '<td>' + (a.ven ? '<b style="color:var(--ko)">' + a.ven + '</b>' : '0') + '</td><td>' + apila(a.res, a.n) + '</td></tr>';
      }).join('') + '</table></div>';
  }

  // ---------- ficha lateral
  $('lista').onclick = function (e) { var c = e.target.closest('.card, tr[data-id]'); if (c) abre(c.dataset.id); };
  function dato(t, v) { return v ? '<div class="dato"><i>' + t + '</i><div>' + esc(v) + '</div></div>' : ''; }
  function abre(id) {
    var f = S.filas.filter(function (x) { return x.AGENDA_ID === id; })[0]; if (!f) return;
    S.sel = f; S.res = f.RESULTADO || 'Pendiente';
    var c = colorTaller(f.TALLER);
    var venc = f.ESTADO === 'Vencida';
    $('fichaCab').innerHTML = '<button class="x" id="bX" aria-label="Cerrar">×</button><div class="eti">ORDEN DE CALIDAD</div>' +
      '<div class="t"><span class="oq">' + esc(f.OQ_ID) + '</span><span class="tg" style="color:#fff;background:' + c + ';border-color:' + c + '">' + esc(f.TALLER || '—') + '</span>' +
      '<span class="st ' + cls(f.ESTADO) + '">' + (ICONO[f.ESTADO] || '') + ' ' + esc(f.ESTADO) + '</span></div>' +
      '<div class="mot">' + esc(f.MOTIVO || f.NOMBRE) + '</div><div class="fdatos">' +
      '<div class="fdato ' + (venc ? 'r' : 'y') + '"><i>FECHA PREVISTA</i><b>' + (dmy(f.FECHA_PREVISTA) || 'sin fecha') + '</b></div>' +
      (f.SOLICITANTE ? '<div class="fdato"><i>SOLICITANTE</i><b>' + esc(f.SOLICITANTE) + '</b></div>' : '') +
      (f.DURACION ? '<div class="fdato"><i>DURACIÓN</i><b>' + esc(f.DURACION) + '</b></div>' : '') +
      (f.REFERENCIA ? '<div class="fdato"><i>REFERENCIA</i><b>' + esc(f.REFERENCIA) + '</b></div>' : '') + '</div>';
    var pasos = [['PREPARACION', 'Preparación', 'prep'], ['CONFECCION', 'Confección', 'conf'], ['TERMINACION', 'Terminación', 'term']]
      .filter(function (p) { return util(f[p[0]]); });
    var tarea = function (k, t, v) { return v ? '<div class="tarea ' + k + '"><i>' + t + '</i>' + esc(v) + '</div>' : ''; };
    var d = '<div class="bloque-cab"><span class="num">2</span><h3>Qué hay que hacer</h3></div><div class="bloque-in">' +
      tarea('taller', 'TAREAS DEL TALLER', f.TAREAS_TALLER) + tarea('fp', 'TAREAS FP / DM', f.TAREAS_FP_DM);
    if (pasos.length) d += '<div class="sub-t">Puesta en fabricación</div><div class="linea-pasos">' + pasos.map(function (p, i) {
      return '<div class="lp ' + p[2] + '"><div class="eje"><span class="pt">' + (i + 1) + '</span><span class="ln"></span></div><div class="tx"><i>' + p[1].toUpperCase() + '</i><b>' + esc(f[p[0]]) + '</b></div></div>';
    }).join('') + '</div>';
    if (f.PASO_ANTERIOR) d += '<div class="ant"><i>PASO ANTERIOR</i>' + esc(f.PASO_ANTERIOR) + '</div>';
    var extra = dato('CÓDIGOS', f.CODIGOS) + dato('DIMENSIONES', f.DIMENSIONES) + dato('FECHA EN EL EXCEL', f.FECHA_TEXTO_ORIGINAL) +
      (f.ACTUALIZADO_EN ? dato('ÚLTIMO CAMBIO', f.ACTUALIZADO_EN + ' · ' + f.ACTUALIZADO_POR) : '');
    if (extra) d += '<div class="sub-t">Más datos</div><div class="rejilla-d">' + extra + '</div>';
    $('detalle').innerHTML = d + '</div>';
    S.editCierre = false; S.cf = null; pintaCierre(f); document.querySelector('.ficha-cuerpo').scrollTop = 0;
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

  // ---------- resultado final de la OQ (cierre por el emisor)
  function pasosDe(oq) {
    return S.filas.filter(function (x) { return x.OQ_BASE === oq; }).sort(function (a, b) {
      return (a.OQ_ID + '#' + ('00' + parseInt(a.N_EJECUCION || 1, 10)).slice(-3)) < (b.OQ_ID + '#' + ('00' + parseInt(b.N_EJECUCION || 1, 10)).slice(-3)) ? -1 : 1;
    });
  }
  function finBadge(f) {
    var c = S.cierres && S.cierres[f.OQ_BASE];
    return c ? '<span class="fin r-' + cls(c.RESULTADO_FINAL) + '" title="Resultado final de la OQ">FINAL · ' + esc(c.RESULTADO_FINAL) + '</span>' : '';
  }
  function pintaCierre(f) {
    var oq = f.OQ_BASE, c = S.cierres[oq], pasos = pasosDe(oq);
    if (!oq) oq = f.AGENDA_ID;
    var h = '<div class="bloque-cab"><span class="num">3</span><h3>Resultado final de la OQ ' + esc(oq) + '</h3>' +
      '<span class="cab-nota">Lo cierra el emisor cuando todos los pasos han terminado</span></div><div class="bloque-in cierre-in">';
    // recorrido: todos los pasos / talleres de la OQ con su comentario
    h += '<div class="recorrido-oq"><div class="sub-t">Recorrido de la OQ · ' + pasos.length + (pasos.length === 1 ? ' paso' : ' pasos') + '</div>' + pasos.map(function (p, i) {
      var col = colorTaller(p.TALLER);
      return '<div class="rp' + (p.AGENDA_ID === f.AGENDA_ID ? ' actual' : '') + '" data-id="' + esc(p.AGENDA_ID) + '"><div class="eje"><span class="pt" style="background:' + col + '">' + (i + 1) + '</span><span class="ln"></span></div>' +
        '<div class="rp-tx"><div class="rp-t"><b>' + esc(p.TALLER || '—') + '</b><span class="rp-oq">' + esc(p.OQ_ID) + '</span><span class="st ' + cls(p.ESTADO) + '">' + (ICONO[p.ESTADO] || '') + ' ' + esc(p.ESTADO) + '</span></div>' +
        '<small>Prevista ' + (dmy(p.FECHA_PREVISTA) || 'sin fecha') + (p.FECHA_SEGUIMIENTO ? ' · seguida ' + dmy(p.FECHA_SEGUIMIENTO) : '') + (p.SEGUIDO_POR ? ' · ' + esc(p.SEGUIDO_POR) : '') + '</small>' +
        (p.COMENTARIOS ? '<p>' + esc(p.COMENTARIOS) + '</p>' : '') + '</div></div>';
    }).join('') + '</div>';
    // cierre
    h += '<div class="cierre-zona">' + (S.backendViejo ? '<div class="nota-av" style="background:var(--kobg);color:var(--ko)">Falta actualizar la pestaña <b>Python</b> de la webapp y pulsar <b>Restart backend</b>: sin eso el cierre no se puede guardar.</div>' : '');
    if (c && !S.editCierre) {
      h += '<div class="cz r-' + cls(c.RESULTADO_FINAL) + '"><i>RESULTADO FINAL</i><b>' + (ICONO[c.RESULTADO_FINAL] || '') + ' ' + esc(c.RESULTADO_FINAL) + '</b>' +
        (c.DECISION ? '<div class="cz-dec">Decisión: <b>' + esc(c.DECISION) + '</b></div>' : '') +
        (c.CONCLUSION ? '<p>' + esc(c.CONCLUSION) + '</p>' : '') +
        '<small>Cerrada el ' + dmy(c.FECHA_CIERRE) + (c.CERRADO_POR ? ' por ' + esc(c.CERRADO_POR) : '') + '</small></div>' +
        '<div class="acciones"><button type="button" class="sec" id="cEditar">Editar el cierre</button></div>';
    } else {
      var pend = pasos.filter(function (p) { return p.ESTADO === 'Pendiente' || p.ESTADO === 'Vencida'; }).length;
      if (!S.cf) S.cf = {};
      h += (pend ? '<div class="nota-av">Quedan <b>' + pend + '</b> ' + (pend === 1 ? 'paso sin seguir' : 'pasos sin seguir') + '. Puedes cerrar igualmente si ya tienes la conclusión.</div>' : '') +
        '<div class="campo"><label>Resultado final</label><div class="resultados" id="cRes">' + S.resFin.map(function (r) {
          return '<button type="button" class="r-' + cls(r) + (S.cf.res === r ? ' on' : '') + '" data-r="' + r + '">' + (ICONO[r] || '') + ' ' + r + '</button>';
        }).join('') + '</div></div>' +
        '<div class="campo"><label>Decisión</label><div class="decs" id="cDec">' + S.decisiones.map(function (r) {
          return '<button type="button" class="' + (S.cf.dec === r ? 'on' : '') + '" data-d="' + esc(r) + '">' + esc(r) + '</button>';
        }).join('') + '</div></div>' +
        '<div class="campo"><label>Conclusión</label><textarea id="cCon" rows="2" placeholder="Qué se ha concluido de la OQ, datos, próximos pasos…">' + esc(S.cf.con || '') + '</textarea></div>' +
        '<div class="fila3"><div class="campo"><label>Fecha de cierre</label><input type="date" id="cFecha" value="' + esc(S.cf.fecha || S.hoy) + '"></div>' +
        '<div class="campo"><label>Cerrado por</label><input type="text" id="cPor" value="' + esc(S.cf.por || S.usuario.nombre || '') + '"></div>' +
        '<button type="button" class="pri" id="cGuardar">Cerrar la OQ</button></div>' +
        (c ? '<div class="acciones"><button type="button" class="sec rojo" id="cReabrir">Reabrir OQ</button><button type="button" class="sec" id="cCancel">Cancelar</button></div>' : '') +
        '<div class="aviso" id="cAviso"></div>';
    }
    $('cierre').innerHTML = h + '</div></div>';
  }
  function cfDesdeCierre(c) { S.cf = c ? { res: c.RESULTADO_FINAL, dec: c.DECISION, con: c.CONCLUSION, fecha: c.FECHA_CIERRE, por: c.CERRADO_POR } : {}; }
  function leeCf() { if ($('cCon')) { S.cf.con = $('cCon').value; S.cf.fecha = $('cFecha').value; S.cf.por = $('cPor').value; } }
  $('cierre').onclick = function (e) {
    var f = S.sel; if (!f) return;
    var rp = e.target.closest('.rp[data-id]');
    if (rp && rp.dataset.id !== f.AGENDA_ID) { abre(rp.dataset.id); return; }
    var b = e.target.closest('button'); if (!b) return;
    if (b.id === 'cEditar') { cfDesdeCierre(S.cierres[f.OQ_BASE]); S.editCierre = true; pintaCierre(f); return; }
    if (b.id === 'cCancel') { S.editCierre = false; pintaCierre(f); return; }
    if (b.dataset.r) { leeCf(); S.cf.res = b.dataset.r; pintaCierre(f); return; }
    if (b.dataset.d) { leeCf(); S.cf.dec = S.cf.dec === b.dataset.d ? '' : b.dataset.d; pintaCierre(f); return; }
    if (b.id === 'cGuardar' || b.id === 'cReabrir') {
      leeCf();
      var reabrir = b.id === 'cReabrir';
      if (!reabrir && !S.cf.res) { $('cAviso').style.color = 'var(--ko)'; $('cAviso').textContent = 'Elige el resultado final.'; return; }
      if (reabrir && !confirm('¿Reabrir la OQ ' + f.OQ_BASE + '? Se borrará su resultado final (queda en el historial).')) return;
      b.disabled = true; $('cAviso').style.color = 'var(--soft)'; $('cAviso').textContent = 'Guardando…';
      var cuerpo = reabrir ? { OQ: f.OQ_BASE, RESULTADO_FINAL: '' } :
        { OQ: f.OQ_BASE, RESULTADO_FINAL: S.cf.res, DECISION: S.cf.dec || '', CONCLUSION: S.cf.con || '', FECHA_CIERRE: S.cf.fecha || S.hoy, CERRADO_POR: S.cf.por || '' };
      fetch(URL('/api/cierre'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) })
        .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || 'Error'); return j; }); })
        .then(function () { return carga(); })
        .then(function () { S.editCierre = false; S.cf = {}; pintaCierre(S.sel); })
        .catch(function (err) { $('cAviso').style.color = 'var(--ko)'; $('cAviso').textContent = 'No se ha podido guardar: ' + err.message; b.disabled = false; });
    }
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
      S.filas = d.filas; S.hoy = d.hoy; S.usuario = d.usuario || {}; S.resultados = d.resultados; S.cierres = d.cierres || {}; S.resFin = d.resultados_finales || ['Éxito', 'Parcial', 'No éxito', 'Anulada'];
      S.decisiones = d.decisiones || ['Generalizar / aplicar', 'Repetir con cambios', 'Seguir en observación', 'Descartar', 'Otra'];
      S.backendViejo = !d.resultados_finales;
      // OQ26269-2 -> OQ26269 (por si el backend no lo envía)
      S.filas.forEach(function (f) { if (!f.OQ_BASE) { var m = String(f.OQ_ID || '').match(/OQ\s*\d+/i); f.OQ_BASE = m ? m[0].replace(/\s/g, '').toUpperCase() : (f.OQ_ID || f.AGENDA_ID); } });
      if (!S.lunes) S.lunes = lunesDe(S.hoy);
      $('usuario').textContent = (S.usuario.nombre || S.usuario.login || 'Usuario') + ' · Seguimiento';
      pinta();
    }).catch(function (e) { $('lista').innerHTML = '<div class="vacio">No se han podido cargar los datos de SharePoint.<br><small>' + esc(e.message) + '</small></div>'; });
  }
  carga();
})();
