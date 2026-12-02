/**
 * Cuadro general — bandeja de pendientes.
 *
 * Responde primero "¿qué OC están en riesgo hoy y qué tengo que mover?":
 *   1. Franja con las OC vencidas (más atrasada primero).
 *   2. Tabla con las que vencen en 5 días o menos (o todas las activas).
 *   3. Lateral con acciones sugeridas, sedes y proveedores.
 *   4. Flujo de los 6 hitos con su conteo y la tabla de agrupaciones.
 *
 * Datos: GET /api/ordenes (listado) y GET /api/dashboard/resumen (totales).
 * Acciones reales: avanzar hito (PATCH), detalle con historial, guías PDF,
 * exportar CSV y carga masiva desde Excel.
 */

const POR_PAGINA = 12;

const estado = {
    ordenes: [],
    resumen: null,
    cargadoEn: null,
    tab: "pendientes",          // pendientes | vencidas | riesgo | activas
    q: "", hito: "", destino: "", origen: "",
    orden: { k: "urg", dir: "asc" },
    pagina: 1,
    marcadas: new Set(),
    avanzarIds: [],
};

const $ = (id) => document.getElementById(id);
const num = (n) => (n || 0).toLocaleString("es-CO");
const minus = (s) => s.charAt(0).toLowerCase() + s.slice(1);
const fmtMoney = (n) => new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 }).format(n || 0);
const esNacional = (o) => (o.proveedor_pais || "").trim().toLowerCase() === "colombia";
const claveTienda = (o) => o.tienda_codigo || o.tienda_nombre;
const activa = (o) => o.estado_actual !== ESTADO_FINAL && o.estado_actual !== "CANCELADO";
const siguienteHito = (o) => { const i = HITOS_OC.findIndex((h) => h.codigo === o.estado_actual); return HITOS_OC[i + 1] || null; };

// ---------------------------------------------------------------------
// Inicio
// ---------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", async () => {
    await window.AUTH_READY;
    prepararControles();
    await cargar();
    setInterval(pintarHaceCuanto, 30000);
});

async function cargar() {
    try {
        const [ordenes, resumen] = await Promise.all([API.getOrdenes(), API.getDashboard()]);
        estado.ordenes = ordenes.map((o) => ({ ...o, u: urgenciaOC(o) }));
        estado.resumen = resumen;
        estado.cargadoEn = new Date();
        const ids = new Set(estado.ordenes.map((o) => o.id));
        estado.marcadas = new Set([...estado.marcadas].filter((id) => ids.has(id)));
        llenarFiltros();
        render();
    } catch (error) {
        mostrarAlerta(error.message, "err");
    }
}

function prepararControles() {
    const hoy = new Date();
    $("hoy-fecha").textContent = hoy.toLocaleDateString("es-CO", { weekday: "long" }) + " " + fechaCorta(hoy.toISOString().slice(0, 10));
    $("f-hito").insertAdjacentHTML("beforeend", HITOS_OC.slice(0, -1).map((h) => `<option value="${h.codigo}">${h.corto}</option>`).join(""));

    document.querySelectorAll(".tab").forEach((b) => b.addEventListener("click", () => {
        // Un clic muestra solo ese grupo; otro clic vuelve a la vista combinada.
        const t = b.dataset.tab;
        estado.tab = estado.tab === t ? "pendientes" : t;
        estado.pagina = 1; render();
    }));
    $("f-buscar").addEventListener("input", debounce((e) => { estado.q = e.target.value; estado.pagina = 1; render(); }, 180));
    [["f-hito", "hito"], ["f-destino", "destino"], ["f-origen", "origen"]].forEach(([id, k]) =>
        $(id).addEventListener("change", (e) => { estado[k] = e.target.value; estado.pagina = 1; render(); }));
    $("btn-quitar-filtros").addEventListener("click", () => { quitarFiltros(); render(); });

    $("btn-actualizar").addEventListener("click", async () => { await cargar(); avisar("Datos actualizados"); });
    $("btn-exportar").addEventListener("click", () => { const l = listaTabla(); exportarCSV(`bandeja_${estado.tab}.csv`, [...franjaVencidas(), ...l]); });

    $("btn-quitar-marcas").addEventListener("click", () => { estado.marcadas.clear(); render(); });
    $("btn-lote-exportar").addEventListener("click", () => exportarCSV(`seleccion_${estado.marcadas.size}.csv`, marcadas()));
    $("btn-lote-guias").addEventListener("click", () => descargarGuias(marcadas()));
    $("btn-lote-avanzar").addEventListener("click", () => abrirAvanzar(marcadas()));

    // Carga Excel
    $("btn-abrir-carga").addEventListener("click", () => abrir("carga"));
    $("archivo-excel").addEventListener("change", (e) => { $("archivo-nombre").textContent = e.target.files[0]?.name || "Elegir archivo .xlsx"; });
    $("btn-cargar-excel").addEventListener("click", importarExcel);

    // Avanzar
    $("btn-confirmar-avanzar").addEventListener("click", confirmarAvanzar);

    // Cierre de modales
    document.querySelectorAll("[data-cerrar]").forEach((b) => b.addEventListener("click", () => cerrar(b.closest(".modal").id.replace("-modal", ""))));
    ["carga", "avanzar", "detalle"].forEach((n) => $(`${n}-scrim`).addEventListener("click", () => cerrar(n)));
    document.addEventListener("keydown", (e) => {
        if (e.key !== "Escape") return;
        cerrarMenu();
        ["detalle", "avanzar", "carga"].forEach((n) => { if (!$(`${n}-scrim`).hidden) cerrar(n); });
    });
}

function llenarFiltros() {
    const sel = $("f-destino");
    const actual = sel.value;
    const tiendas = new Map();
    estado.ordenes.forEach((o) => tiendas.set(claveTienda(o), o.tienda_nombre));
    sel.innerHTML = `<option value="">Todos</option>` + [...tiendas].sort((a, b) => a[1].localeCompare(b[1]))
        .map(([k, n]) => `<option value="${escapeHtml(k)}">${escapeHtml(k === n ? n : `${k} ${n}`)}</option>`).join("");
    sel.value = tiendas.has(actual) ? actual : "";
    if (!sel.value) estado.destino = "";
}

// ---------------------------------------------------------------------
// Datos derivados
// ---------------------------------------------------------------------
const activas = () => estado.ordenes.filter(activa);
const vencidas = () => activas().filter((o) => o.u.nivel === "vencida");
const porVencer = () => activas().filter((o) => o.u.nivel === "urgente" || o.u.nivel === "proxima");

function pasaFiltros(o) {
    const t = estado.q.trim().toLowerCase();
    return (!t || [o.numero_oc, o.proveedor_nombre, o.tienda_nombre, o.tienda_codigo, o.tienda_ciudad, o.ultima_observacion, o.agrupacion_codigo, o.tipo_mercancia]
                .filter(Boolean).join(" ").toLowerCase().includes(t))
        && (!estado.hito || o.estado_actual === estado.hito)
        && (!estado.destino || claveTienda(o) === estado.destino)
        && (!estado.origen || (estado.origen === "nac") === esNacional(o));
}

function franjaVencidas() {
    if (estado.tab !== "pendientes") return [];
    return vencidas().filter(pasaFiltros).sort((a, b) => a.u.orden - b.u.orden);
}

function listaTabla() {
    const base = estado.tab === "pendientes" || estado.tab === "riesgo" ? porVencer()
        : estado.tab === "vencidas" ? vencidas() : activas();
    const v = {
        urg: (o) => o.u.orden,
        emision: (o) => +new Date(o.fecha_creacion),
        entrega: (o) => o.fecha_entrega_estimada ? +new Date(o.fecha_entrega_estimada) : Infinity,
        unidades: (o) => o.unidades || 0,
    }[estado.orden.k];
    const s = estado.orden.dir === "asc" ? 1 : -1;
    return base.filter(pasaFiltros).sort((a, b) => (v(a) - v(b)) * s);
}

const marcadas = () => estado.ordenes.filter((o) => estado.marcadas.has(o.id));
const hayFiltros = () => !!(estado.q || estado.hito || estado.destino || estado.origen);
function quitarFiltros() {
    Object.assign(estado, { q: "", hito: "", destino: "", origen: "", pagina: 1 });
    $("f-buscar").value = ""; $("f-hito").value = ""; $("f-destino").value = ""; $("f-origen").value = "";
}

// ---------------------------------------------------------------------
// Render
// ---------------------------------------------------------------------
function render() {
    renderKpis();
    renderTabs();
    renderFranja();
    renderTabla();
    renderQueMover();
    renderSedes();
    renderProveedores();
    renderFlujo();
    renderAgrupaciones();
    pintarHaceCuanto();
}

function renderKpis() {
    const a = activas();
    const r = estado.resumen || {};
    $("kpi-total-ocs").textContent = num(a.length);
    $("kpi-unidades").textContent = num(a.reduce((s, o) => s + (o.unidades || 0), 0));
    $("kpi-transito").textContent = a.filter((o) => o.estado_actual === "TRANSPORTE_INTERNACIONAL").length;
    $("kpi-aduana").textContent = a.filter((o) => o.estado_actual === "TRANSPORTE_CEDI_NACIONAL").length;
    $("kpi-valor").textContent = fmtMoney(r.valor_declarado_total);
    $("kpi-agrupaciones").textContent = r.total_agrupaciones ?? "—";
    $("kpi-tiendas").textContent = r.total_tiendas_destino ?? "—";
}

function renderTabs() {
    const v = vencidas(), p = porVencer(), a = activas();
    $("n-vencidas").textContent = v.length;
    $("peor-atraso").textContent = v.length ? `la peor con +${Math.max(...v.map((o) => -o.u.dias))} d` : "ninguna";
    $("n-riesgo").textContent = p.length;
    $("n-urgentes").textContent = `${p.filter((o) => o.u.nivel === "urgente").length} en 0-2 d`;
    $("n-proximas").textContent = `${p.filter((o) => o.u.nivel === "proxima").length} en 3-5 d`;
    $("n-activas").textContent = a.length;
    $("n-enfecha").textContent = `${a.length - v.length - p.length} en fecha`;
    const t = estado.tab;
    document.querySelector(".tab.red").setAttribute("aria-selected", t === "vencidas" || t === "pendientes");
    document.querySelector(".tab.orange").setAttribute("aria-selected", t === "riesgo" || t === "pendientes");
    document.querySelector(".tab.plain").setAttribute("aria-selected", t === "activas");
    const lista = t === "pendientes" ? [...v, ...p] : t === "vencidas" ? v : t === "riesgo" ? p : a;
    $("unidades-lista").textContent = num(lista.reduce((s, o) => s + (o.unidades || 0), 0));
    $("unidades-lbl").textContent = t === "pendientes" ? "unidades atrasadas o por vencer" : "unidades en esta lista";
    $("btn-quitar-filtros").hidden = !hayFiltros();
}

function celdaSituacion(o) {
    return `<div class="hl-wrap">${lineaHitosHTML(o.estado_actual, o.u.nivel)}<span class="hl-lbl">${nombreCortoHito(o.estado_actual)}</span></div>
        ${o.ultima_observacion ? `<div class="obs" title="${escapeHtml(o.ultima_observacion)}">${escapeHtml(o.ultima_observacion)}</div>` : ""}`;
}

function accionesFila(o) {
    const sig = siguienteHito(o);
    return `<div class="acts-row">
        ${sig && esAdmin() ? `<button type="button" class="go" data-accion="avanzar" data-id="${o.id}" title="Pasar a ${minus(sig.corto)}">Avanzar</button>`
              : `<button type="button" class="go quiet" data-accion="ver" data-id="${o.id}">Ver</button>`}
        <button type="button" class="more" data-accion="menu" data-id="${o.id}" aria-haspopup="menu" aria-expanded="false" aria-label="Más acciones para ${escapeHtml(o.numero_oc)}">···</button>
    </div>`;
}

function renderFranja() {
    const lista = franjaVencidas();
    const cont = $("franja-vencidas");
    if (!lista.length) { cont.innerHTML = ""; return; }
    const MAX = 8;
    cont.innerHTML = `<div class="late" aria-label="OC vencidas">
        <div class="late-h"><b>Vencidas</b><span>la más atrasada primero</span></div>
        <div class="late-grid">${lista.slice(0, MAX).map((o) => `
            <article class="late-i" data-accion="ver" data-id="${o.id}">
                <div class="late-top"><span class="late-d">${o.u.texto}</span>
                    <span class="late-when">debía llegar el <span class="mono">${fechaCorta(o.fecha_entrega_estimada)}</span></span></div>
                <div class="oc">${escapeHtml(o.numero_oc)}</div>
                <div class="late-r">${escapeHtml(o.proveedor_nombre)}</div>
                <div class="late-r t">${o.tienda_codigo ? `<span class="mono">${escapeHtml(o.tienda_codigo)}</span> ` : ""}${escapeHtml(o.tienda_nombre)}${o.unidades != null ? ` <span class="mono">${num(o.unidades)} und</span>` : ""}</div>
                ${celdaSituacion(o)}
                <div class="late-a">${accionesFila(o)}</div>
            </article>`).join("")}</div>
        ${lista.length > MAX ? `<div class="late-more"><button type="button" class="linkbtn" data-accion="ver-vencidas">Ver las ${lista.length} vencidas en la tabla</button></div>` : ""}
        <div class="late-foot">Por vencer en los próximos 5 días</div>
    </div>`;
}

function renderTabla() {
    const lista = listaTabla();
    const paginas = Math.max(1, Math.ceil(lista.length / POR_PAGINA));
    estado.pagina = Math.min(estado.pagina, paginas);
    const desde = (estado.pagina - 1) * POR_PAGINA;
    const visibles = lista.slice(desde, desde + POR_PAGINA);
    const marcadasPag = visibles.filter((o) => estado.marcadas.has(o.id)).length;

    // Barra de herramientas: normal o con OC marcadas
    $("tools-normal").hidden = estado.marcadas.size > 0;
    $("tools-marcadas").hidden = estado.marcadas.size === 0;
    $("n-marcadas").textContent = estado.marcadas.size;

    const th = (k, label, r) => {
        const on = estado.orden.k === k;
        return `<th class="${r ? "r" : ""}" ${on ? `aria-sort="${estado.orden.dir === "asc" ? "ascending" : "descending"}"` : ""}>
            <button type="button" class="sort" data-sort="${k}" ${on ? "data-on" : ""}>${label}<i>${on ? (estado.orden.dir === "asc" ? "▲" : "▼") : "▲▼"}</i></button></th>`;
    };

    if (!visibles.length) {
        const vacioPendientes = estado.tab === "pendientes" && !hayFiltros();
        $("tabla-bandeja").innerHTML = `<div class="empty"><b>${hayFiltros() ? "Ninguna OC coincide con los filtros." : vacioPendientes ? "Nada vence en los próximos 5 días." : estado.tab === "vencidas" ? "No hay OC vencidas." : "No hay OC en esta lista."}</b>
            ${hayFiltros() ? `<button type="button" class="linkbtn" data-accion="quitar-filtros">Quitar filtros</button>` : estado.ordenes.length ? "" : "Carga órdenes desde Excel o créalas en Administración."}</div>`;
    } else {
        $("tabla-bandeja").innerHTML = `<div class="tbl-wrap"><table class="t">
            <thead><tr>
                <th class="cb"><input type="checkbox" id="marcar-pagina" aria-label="Marcar las OC de esta página" ${marcadasPag && marcadasPag === visibles.length ? "checked" : ""}></th>
                ${th("urg", "Urgencia")}<th>OC</th><th>Proveedor y destino</th><th>Dónde va</th>
                ${th("emision", "Emisión")}${th("entrega", "Entrega est.")}${th("unidades", "Unid.", true)}<th class="r"><span class="visually-hidden">Acciones</span></th>
            </tr></thead>
            <tbody>${visibles.map((o) => `
                <tr class="${estado.marcadas.has(o.id) ? "on" : ""}" data-accion="ver" data-id="${o.id}">
                    <td class="cb"><input type="checkbox" data-marcar="${o.id}" aria-label="Marcar ${escapeHtml(o.numero_oc)}" ${estado.marcadas.has(o.id) ? "checked" : ""}></td>
                    <td><span class="urg ${o.u.nivel}">${o.u.texto}</span></td>
                    <td><span class="oc">${escapeHtml(o.numero_oc)}</span></td>
                    <td class="route"><div class="p" title="${escapeHtml(o.proveedor_nombre)}${o.proveedor_pais ? ` (${escapeHtml(o.proveedor_pais)})` : ""}">${escapeHtml(o.proveedor_nombre)}</div>
                        <div class="t2">${o.tienda_codigo ? `<span class="mono">${escapeHtml(o.tienda_codigo)}</span> ` : ""}${escapeHtml(o.tienda_nombre)}</div></td>
                    <td>${celdaSituacion(o)}</td>
                    <td><span class="when">${fechaCorta(o.fecha_creacion)}</span></td>
                    <td><span class="when ${o.u.nivel === "vencida" ? "late-txt" : ""}">${fechaCorta(o.fecha_entrega_estimada)}</span></td>
                    <td class="r"><span class="qty">${o.unidades != null ? num(o.unidades) : "—"}</span></td>
                    <td class="r">${accionesFila(o)}</td>
                </tr>`).join("")}</tbody></table></div>`;
        const mp = $("marcar-pagina");
        mp.indeterminate = marcadasPag > 0 && marcadasPag < visibles.length;
        mp.addEventListener("change", () => {
            const todas = marcadasPag === visibles.length;
            visibles.forEach((o) => todas ? estado.marcadas.delete(o.id) : estado.marcadas.add(o.id));
            render();
        });
    }

    $("contador").innerHTML = `<span class="mono">${lista.length ? desde + 1 : 0}–${Math.min(desde + POR_PAGINA, lista.length)}</span> de <span class="mono">${lista.length}</span> OC`;
    const nums = Array.from({ length: paginas }, (_, i) => i + 1).filter((p) => p === 1 || p === paginas || Math.abs(p - estado.pagina) <= 1);
    $("paginas").innerHTML = `<button type="button" data-pag="${estado.pagina - 1}" ${estado.pagina === 1 ? "disabled" : ""} aria-label="Página anterior">‹</button>`
        + nums.map((p, i) => `${i && p - nums[i - 1] > 1 ? "<span>…</span>" : ""}<button type="button" data-pag="${p}" ${p === estado.pagina ? 'aria-current="page"' : ""}>${p}</button>`).join("")
        + `<button type="button" data-pag="${estado.pagina + 1}" ${estado.pagina === paginas ? "disabled" : ""} aria-label="Página siguiente">›</button>`;
}

function renderQueMover() {
    const a = activas(), v = vencidas(), p = porVencer();
    const enRiesgo = (o) => o.u.nivel === "vencida" || o.u.nivel === "urgente";
    const items = [];

    const aduana = a.filter((o) => o.estado_actual === "TRANSPORTE_CEDI_NACIONAL");
    const aduanaRiesgo = aduana.filter(enRiesgo);
    if (aduanaRiesgo.length) items.push({ t: "Escalar con el agente de aduanas", d: `${aduana.length} OC en aduana, ${aduanaRiesgo.length} vencida(s) o por vencer en 2 días`, go: { tab: "activas", hito: "TRANSPORTE_CEDI_NACIONAL" } });

    const porProv = agrupar(v, (o) => o.proveedor_nombre);
    const peorProv = Object.entries(porProv).sort((x, y) => y[1].length - x[1].length || peorAtraso(y[1]) - peorAtraso(x[1]))[0];
    if (peorProv) items.push({ t: `Pedir nueva fecha a ${peorProv[0]}`, d: `${peorProv[1].length} OC vencida${peorProv[1].length > 1 ? "s" : ""}, la más atrasada con ${peorAtraso(peorProv[1])} días`, go: { tab: "vencidas", q: peorProv[0] } });

    const porTienda = agrupar([...v, ...p], claveTienda);
    const peorT = Object.entries(porTienda).sort((x, y) => y[1].length - x[1].length)[0];
    if (peorT) items.push({ t: `Avisar a ${peorT[1][0].tienda_nombre}`, d: `${peorT[1].length} OC atrasadas o por vencer, ${num(peorT[1].reduce((s, o) => s + (o.unidades || 0), 0))} unidades`, go: { tab: "pendientes", destino: peorT[0] } });

    const cedi = a.filter((o) => o.estado_actual === "PROCESAMIENTO_CEDI" && enRiesgo(o));
    if (cedi.length) items.push({ t: "Priorizar alistamiento en CEDI", d: `${cedi.length} OC en procesamiento vencidas o por vencer en 2 días`, go: { tab: "activas", hito: "PROCESAMIENTO_CEDI" } });

    const intl = a.filter((o) => o.estado_actual === "TRANSPORTE_INTERNACIONAL" && enRiesgo(o));
    if (intl.length) items.push({ t: "Confirmar arribo con la naviera", d: `${intl.length} OC aún navegando con la fecha encima`, go: { tab: "activas", hito: "TRANSPORTE_INTERNACIONAL" } });

    $("que-mover").innerHTML = items.length
        ? items.slice(0, 5).map((m, i) => `<li><button type="button" data-mover="${i}"><b>${escapeHtml(m.t)}</b><span>${escapeHtml(m.d)}</span></button></li>`).join("")
        : `<li class="none">Nada urgente. Todo va en fecha.</li>`;
    estado._mover = items;
}

function renderSedes() {
    const a = activas();
    const sedes = Object.entries(agrupar(a, claveTienda)).map(([k, l]) => ({
        k, nombre: l[0].tienda_nombre, codigo: l[0].tienda_codigo, act: l.length,
        ven: l.filter((o) => o.u.nivel === "vencida").length,
        urg: l.filter((o) => o.u.nivel === "urgente").length,
        pro: l.filter((o) => o.u.nivel === "proxima").length,
    })).sort((x, y) => (y.ven * 100 + (y.urg + y.pro) * 10 + y.act) - (x.ven * 100 + (x.urg + x.pro) * 10 + x.act));
    const max = Math.max(1, ...sedes.map((s) => s.act));
    $("lista-sedes").innerHTML = sedes.length ? sedes.map((s) => {
        const resto = s.act - s.ven - s.urg - s.pro;
        return `<button type="button" class="site" data-sede="${escapeHtml(s.k)}" aria-pressed="${estado.destino === s.k}">
            <span class="nm">${s.codigo ? `<span class="mono">${escapeHtml(s.codigo)}</span>` : ""}${escapeHtml(s.nombre)}</span>
            <span class="ct">${s.ven ? `<em>${s.ven}</em>` : ""}${s.act}</span>
            <span class="bar" style="width:${(s.act / max) * 100}%">${s.ven ? `<b class="r" style="flex:${s.ven}"></b>` : ""}${s.urg ? `<b class="o" style="flex:${s.urg}"></b>` : ""}${s.pro ? `<b class="y" style="flex:${s.pro}"></b>` : ""}${resto ? `<b class="p" style="flex:${resto}"></b>` : ""}</span>
        </button>`;
    }).join("") : `<div class="vacio">Sin OC activas.</div>`;
}

function renderProveedores() {
    const provs = Object.entries(agrupar(estado.ordenes, (o) => o.proveedor_nombre)).map(([n, l]) => {
        const dias = l.map((o) => o.dias_transito_estimado).filter((d) => d != null);
        return { n, pais: l[0].proveedor_pais, act: l.filter(activa).length, ven: l.filter((o) => activa(o) && o.u.nivel === "vencida").length,
                 prom: dias.length ? Math.round(dias.reduce((a, b) => a + b, 0) / dias.length) : null };
    }).sort((x, y) => y.ven - x.ven || y.act - x.act);
    $("lista-proveedores").innerHTML = provs.length ? provs.slice(0, 8).map((p) => `
        <button type="button" class="site" data-proveedor="${escapeHtml(p.n)}">
            <span class="nm">${escapeHtml(p.n)}${p.pais ? ` <span class="mono">${escapeHtml(p.pais)}</span>` : ""}</span>
            <span class="ct">${p.ven ? `<em>${p.ven}</em>` : ""}${p.prom != null ? `${p.prom} d` : "—"}</span>
        </button>`).join("") : `<div class="vacio">Sin proveedores con OC.</div>`;
}

function renderFlujo() {
    const etapas = HITOS_OC.map((h) => {
        const en = estado.ordenes.filter((o) => o.estado_actual === h.codigo);
        return { ...h, n: en.length, ven: en.filter((o) => o.u.nivel === "vencida").length,
                 rie: en.filter((o) => o.u.nivel === "urgente" || o.u.nivel === "proxima").length };
    });
    const cuello = etapas.slice(0, -1).sort((a, b) => (b.ven * 2 + b.rie) - (a.ven * 2 + a.rie))[0];
    const hayCuello = cuello && cuello.ven + cuello.rie > 0;
    $("flujo-nota").textContent = (hayCuello ? `El cuello de botella hoy está en ${minus(cuello.corto)}. ` : "Sin cuellos de botella. ") + "Toca una etapa para ver sus OC en la bandeja.";
    $("flujo").innerHTML = etapas.map((e) => {
        const final = e.codigo === ESTADO_FINAL;
        const activo = estado.tab === "activas" && estado.hito === e.codigo;
        const sx = final ? "llegaron a tienda" : e.ven ? `<em>${e.ven} vencidas</em>${e.rie ? `, ${e.rie} por vencer` : ""}` : e.rie ? `${e.rie} por vencer` : "en fecha";
        return `<button type="button" class="stage ${final ? "done" : ""} ${hayCuello && cuello.codigo === e.codigo ? "hot" : ""}" data-etapa="${e.codigo}" aria-pressed="${activo}" ${final ? "disabled" : ""}>
            <div class="sn">${e.n}</div><div class="sl">${e.corto}</div><div class="sx">${sx}</div></button>`;
    }).join("");
}

function renderAgrupaciones() {
    const ags = (estado.resumen?.agrupaciones) || [];
    const cont = $("agrupaciones-container");
    if (!ags.length) { cont.innerHTML = `<div class="vacio">No hay agrupaciones ni órdenes registradas aún.</div>`; return; }
    const vencPor = agrupar(vencidas(), (o) => o.agrupacion_codigo || "SIN-AGRUPACION");
    cont.innerHTML = `<div class="tbl-wrap"><table class="t">
        <thead><tr><th style="padding-left:18px">Código</th><th>Nombre</th><th class="r">OC</th><th class="r">Vencidas</th><th class="r">Unidades</th><th class="r">Valor declarado</th><th>Entrega</th><th>Tiendas destino</th><th></th></tr></thead>
        <tbody>${ags.map((g) => {
            const nv = (vencPor[g.codigo] || []).length;
            const rango = g.fecha_entrega_min ? (g.fecha_entrega_min === g.fecha_entrega_max || !g.fecha_entrega_max ? fechaCorta(g.fecha_entrega_min) : `${fechaCorta(g.fecha_entrega_min)} a ${fechaCorta(g.fecha_entrega_max)}`) : "—";
            return `<tr>
                <td style="padding-left:18px"><span class="oc">${escapeHtml(g.codigo)}</span></td>
                <td>${escapeHtml(g.nombre)}</td>
                <td class="r"><span class="qty">${g.total_ocs}</span></td>
                <td class="r"><span class="qty" style="${nv ? "color:var(--red);font-weight:600" : "color:var(--ink-3)"}">${nv}</span></td>
                <td class="r"><span class="qty">${num(g.total_unidades)}</span></td>
                <td class="r"><span class="qty">${fmtMoney(g.valor_total)}</span></td>
                <td><span class="when">${rango}</span></td>
                <td><span class="obs" style="margin:0" title="${escapeHtml(g.tiendas_destino.join(", "))}">${escapeHtml(g.tiendas_destino.join(", "))}</span></td>
                <td class="r">${g.id ? `<button type="button" class="linkbtn" data-agrupacion="${escapeHtml(g.codigo)}">Ver sus OC</button>` : ""}</td>
            </tr>`;
        }).join("")}</tbody></table></div>`;
}

function pintarHaceCuanto() {
    if (!estado.cargadoEn) return;
    const d = estado.cargadoEn;
    $("sync-hora").textContent = `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
    const min = Math.floor((Date.now() - d) / 60000);
    $("sync-hace").textContent = min < 1 ? "(recién cargados)" : `(hace ${min} min)`;
}

// ---------------------------------------------------------------------
// Interacción (delegación de eventos)
// ---------------------------------------------------------------------
document.addEventListener("click", (e) => {
    const el = e.target.closest("[data-accion],[data-sort],[data-pag],[data-mover],[data-sede],[data-proveedor],[data-etapa],[data-agrupacion],[data-marcar]");
    if (!el) return;

    if (el.dataset.marcar) {
        e.stopPropagation();
        const id = Number(el.dataset.marcar);
        estado.marcadas.has(id) ? estado.marcadas.delete(id) : estado.marcadas.add(id);
        render();
        return;
    }
    if (el.dataset.sort) {
        const k = el.dataset.sort;
        estado.orden = estado.orden.k === k ? { k, dir: estado.orden.dir === "asc" ? "desc" : "asc" } : { k, dir: k === "emision" || k === "unidades" ? "desc" : "asc" };
        estado.pagina = 1; render(); return;
    }
    if (el.dataset.pag) { estado.pagina = Number(el.dataset.pag); renderTabla(); return; }
    if (el.dataset.mover) { enfocar(estado._mover[Number(el.dataset.mover)].go); return; }
    if (el.dataset.sede) { estado.destino === el.dataset.sede ? (quitarFiltros(), render()) : enfocar({ tab: "pendientes", destino: el.dataset.sede }); return; }
    if (el.dataset.proveedor) { enfocar({ tab: "activas", q: el.dataset.proveedor }); return; }
    if (el.dataset.etapa) { (estado.tab === "activas" && estado.hito === el.dataset.etapa) ? (quitarFiltros(), render()) : enfocar({ tab: "activas", hito: el.dataset.etapa }); return; }
    if (el.dataset.agrupacion) { enfocar({ tab: "activas", q: el.dataset.agrupacion }); return; }

    const o = estado.ordenes.find((x) => x.id === Number(el.dataset.id));
    switch (el.dataset.accion) {
        case "ver": if (o) abrirDetalle(o); break;
        case "avanzar": e.stopPropagation(); if (o) abrirAvanzar([o]); break;
        case "menu": e.stopPropagation(); if (o) abrirMenu(el, o); break;
        case "quitar-filtros": quitarFiltros(); render(); break;
        case "ver-vencidas": estado.tab = "vencidas"; estado.pagina = 1; render(); break;
    }
});

function enfocar({ tab = "activas", q = "", hito = "", destino = "" }) {
    quitarFiltros();
    Object.assign(estado, { tab, q, hito, destino, pagina: 1 });
    $("f-buscar").value = q; $("f-hito").value = hito; $("f-destino").value = destino;
    render();
    $("bandeja").scrollIntoView({ behavior: "smooth", block: "start" });
}

// Menú de fila
let menuAbierto = null;
function abrirMenu(boton, o) {
    if (menuAbierto?.boton === boton) { cerrarMenu(); return; }
    cerrarMenu();
    const sig = siguienteHito(o);
    const m = document.createElement("div");
    m.className = "menu"; m.setAttribute("role", "menu");
    m.innerHTML = `
        <button type="button" role="menuitem" data-m="ver">Ver detalle e historial</button>
        <button type="button" role="menuitem" data-m="guia">Descargar guía PDF</button>
        <a role="menuitem" href="tracking.html?oc=${encodeURIComponent(o.numero_oc)}" target="_blank" rel="noopener">Abrir consulta pública</a>
        <hr class="solo-admin">
        <button type="button" role="menuitem" class="solo-admin" data-m="avanzar" ${sig ? "" : "disabled"}>${sig ? `Pasar a ${minus(sig.corto)}` : "Ya llegó al último hito"}</button>`;
    document.body.appendChild(m);
    const r = boton.getBoundingClientRect(), alto = m.offsetHeight;
    m.style.right = `${window.innerWidth - r.right}px`;
    m.style.top = `${r.bottom + alto > window.innerHeight - 8 ? r.top - alto - 4 : r.bottom + 4}px`;
    boton.setAttribute("aria-expanded", "true");
    m.addEventListener("click", (ev) => {
        const b = ev.target.closest("[data-m]");
        if (!b) return;
        ev.stopPropagation();
        cerrarMenu();
        if (b.dataset.m === "ver") abrirDetalle(o);
        if (b.dataset.m === "guia") descargarGuias([o]);
        if (b.dataset.m === "avanzar") abrirAvanzar([o]);
    });
    menuAbierto = { m, boton };
}
function cerrarMenu() {
    if (!menuAbierto) return;
    menuAbierto.boton.setAttribute("aria-expanded", "false");
    menuAbierto.m.remove();
    menuAbierto = null;
}
document.addEventListener("mousedown", (e) => { if (menuAbierto && !menuAbierto.m.contains(e.target) && !menuAbierto.boton.contains(e.target)) cerrarMenu(); });
window.addEventListener("scroll", cerrarMenu, true);
window.addEventListener("resize", cerrarMenu);

// Modales
function abrir(n) { $(`${n}-scrim`).hidden = false; $(n === "detalle" ? "detalle" : `${n}-modal`).hidden = false; }
function cerrar(n) { $(`${n}-scrim`).hidden = true; $(n === "detalle" ? "detalle" : `${n}-modal`).hidden = true; }

// Detalle con historial
async function abrirDetalle(o) {
    const d = $("detalle");
    d.innerHTML = `<header><div><div class="d-oc">${escapeHtml(o.numero_oc)}</div><div class="d-sub">Cargando…</div></div>
        <button class="x" type="button" data-cerrar-detalle aria-label="Cerrar">×</button></header>`;
    abrir("detalle");
    d.querySelector("[data-cerrar-detalle]").addEventListener("click", () => cerrar("detalle"));
    try {
        const det = await API.get(`/api/ordenes/${o.id}`);
        const u = urgenciaOC(det);
        const idx = HITOS_OC.findIndex((h) => h.codigo === det.estado_actual);
        const sig = siguienteHito(det);
        const color = ["vencida", "urgente", "proxima", "entregada"].includes(u.nivel) ? u.nivel : "";
        d.innerHTML = `
            <header><div><div class="d-oc">${escapeHtml(det.numero_oc)}</div>
                <div class="d-sub">${escapeHtml(det.proveedor.nombre)} hacia ${escapeHtml(det.tienda.codigo)} ${escapeHtml(det.tienda.nombre)}</div></div>
                <button class="x" type="button" data-cerrar-detalle aria-label="Cerrar">×</button></header>
            <div class="body">
                <span class="urg ${u.nivel}">${u.largo}</span>
                ${o.ultima_observacion ? `<div class="note ${u.nivel === "vencida" ? "red" : ""}">${escapeHtml(o.ultima_observacion)}</div>` : ""}
                <dl class="kv">
                    <dt>Emisión</dt><dd class="mono">${fechaCorta(det.fecha_creacion)}</dd>
                    <dt>Entrega estimada</dt><dd class="mono">${fechaCorta(det.fecha_entrega_estimada)}</dd>
                    <dt>Tránsito estimado</dt><dd>${det.dias_transito_estimado != null ? `<span class="mono">${det.dias_transito_estimado}</span> días` : "—"}</dd>
                    <dt>Mercancía</dt><dd>${escapeHtml(det.tipo_mercancia || "—")}</dd>
                    <dt>Unidades</dt><dd class="mono">${det.unidades != null ? num(det.unidades) : "—"}</dd>
                    <dt>Valor declarado</dt><dd class="mono">${det.valor_declarado != null ? fmtMoney(det.valor_declarado) : "—"}</dd>
                    <dt>Agrupación</dt><dd>${det.agrupacion ? `<span class="mono">${escapeHtml(det.agrupacion.codigo)}</span> ${escapeHtml(det.agrupacion.nombre)}` : "—"}</dd>
                    <dt>Proveedor</dt><dd>${escapeHtml(det.proveedor.nombre)} (${escapeHtml(det.proveedor.pais)})</dd>
                    <dt>Destino</dt><dd>${escapeHtml(det.tienda.direccion || det.tienda.nombre)}, ${escapeHtml(det.tienda.ciudad)}</dd>
                </dl>
                <ol class="tl">${HITOS_OC.map((h, k) => {
                    const regs = det.historial.filter((x) => x.estado === h.codigo);
                    const r = regs[regs.length - 1];
                    const st = k < idx ? "done" : k === idx ? `now ${color}` : "todo";
                    return `<li class="${st}"><span class="dot"></span>
                        <div><div class="nm">${escapeHtml(HITOS_OC[k].corto)}</div>${r?.observaciones ? `<div class="ds">${escapeHtml(r.observaciones)}${r.usuario ? ` (${escapeHtml(r.usuario)})` : ""}</div>` : ""}</div>
                        <span class="dt">${r ? fechaCorta(r.fecha_registro) : ""}</span></li>`;
                }).join("")}</ol>
            </div>
            <footer>
                <button type="button" class="btn-t" data-d="guia">Descargar guía</button>
                ${sig ? `<button type="button" class="btn-t solid solo-admin" data-d="avanzar">Pasar a ${minus(sig.corto)}</button>` : ""}
            </footer>`;
        d.querySelector("[data-cerrar-detalle]").addEventListener("click", () => cerrar("detalle"));
        d.querySelector("[data-d=guia]").addEventListener("click", () => descargarGuias([o]));
        d.querySelector("[data-d=avanzar]")?.addEventListener("click", () => abrirAvanzar([o]));
    } catch (error) {
        d.querySelector(".d-sub").textContent = error.message;
    }
}

// Avanzar (una o varias OC)
function abrirAvanzar(lista) {
    const ids = lista.filter((o) => siguienteHito(o)).map((o) => o.id);
    if (!ids.length) { avisar("Las OC elegidas ya están en el último hito"); return; }
    estado.avanzarIds = ids;
    const una = ids.length === 1 ? estado.ordenes.find((o) => o.id === ids[0]) : null;
    $("avanzar-titulo").textContent = una ? `Avanzar ${una.numero_oc}` : `Avanzar ${ids.length} OC`;
    $("avanzar-sub").textContent = una ? `De ${minus(nombreCortoHito(una.estado_actual))} a ${minus(siguienteHito(una).corto)}` : "Cada una pasa a su siguiente hito";
    $("avanzar-obs").value = "";
    const omitidas = lista.length - ids.length;
    $("avanzar-lista").hidden = !!una;
    $("avanzar-lista").innerHTML = una ? "" : ids.map((id) => { const o = estado.ordenes.find((x) => x.id === id); return `<div><span class="mono">${escapeHtml(o.numero_oc)}</span><span>${nombreCortoHito(o.estado_actual)} → ${siguienteHito(o).corto}</span></div>`; }).join("")
        + (omitidas ? `<div><span>${omitidas} ya entregada(s), se omiten</span></div>` : "");
    $("btn-confirmar-avanzar").textContent = una ? "Avanzar" : `Avanzar ${ids.length} OC`;
    $("btn-confirmar-avanzar").disabled = false;
    abrir("avanzar");
    $("avanzar-obs").focus();
}

async function confirmarAvanzar() {
    const btn = $("btn-confirmar-avanzar");
    btn.disabled = true;
    const obs = $("avanzar-obs").value.trim() || null;
    let ok = 0; const errores = [];
    for (const id of estado.avanzarIds) {
        const o = estado.ordenes.find((x) => x.id === id);
        try { await API.avanzarEstado(id, { observaciones: obs }); ok++; }
        catch (error) { errores.push(`${o?.numero_oc}: ${error.message}`); }
    }
    cerrar("avanzar");
    if (!$("detalle").hidden) cerrar("detalle");
    estado.marcadas.clear();
    await cargar();
    if (errores.length) mostrarAlerta(`${ok} OC avanzadas. No se pudieron avanzar ${errores.length}: ${errores.join(" · ")}`, "warn");
    else avisar(ok === 1 ? "OC avanzada al siguiente hito" : `${ok} OC avanzadas al siguiente hito`);
}

// Carga masiva desde Excel
async function importarExcel() {
    const input = $("archivo-excel");
    if (!input.files.length) { $("resultado-carga").innerHTML = `<div class="note">Elige un archivo .xlsx antes de importar.</div>`; return; }
    const btn = $("btn-cargar-excel");
    btn.disabled = true;
    try {
        const r = await API.cargarExcel(input.files[0]);
        $("resultado-carga").innerHTML = `<span class="ok">${r.creadas}</span>OC importadas${r.agrupacion ? ` en la agrupación <b>${escapeHtml(r.agrupacion)}</b>` : ""}.
            ${r.errores?.length ? `<div class="note">Filas con error (${r.errores.length}):<ul>${r.errores.map((x) => `<li>${escapeHtml(x)}</li>`).join("")}</ul></div>` : ""}`;
        input.value = ""; $("archivo-nombre").textContent = "Elegir archivo .xlsx";
        await cargar();
    } catch (error) {
        $("resultado-carga").innerHTML = `<div class="note red">${escapeHtml(error.message)}</div>`;
    } finally {
        btn.disabled = false;
    }
}

// ---------------------------------------------------------------------
// Exportar CSV y guías PDF
// ---------------------------------------------------------------------
function exportarCSV(nombre, ordenes) {
    const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const filas = [["OC", "Urgencia", "Hito actual", "Emisión", "Entrega estimada", "Proveedor", "País", "Tienda", "Ciudad", "Unidades", "Valor declarado", "Agrupación", "Última observación"],
        ...ordenes.map((o) => [o.numero_oc, o.u.texto, nombreCortoHito(o.estado_actual), fechaCorta(o.fecha_creacion), fechaCorta(o.fecha_entrega_estimada), o.proveedor_nombre, o.proveedor_pais,
            `${o.tienda_codigo || ""} ${o.tienda_nombre}`.trim(), o.tienda_ciudad, o.unidades, o.valor_declarado, o.agrupacion_codigo, o.ultima_observacion])];
    bajar(new Blob(["﻿" + filas.map((f) => f.map(esc).join(";")).join("\r\n")], { type: "text/csv;charset=utf-8" }), nombre);
    avisar(`${ordenes.length} OC exportadas a CSV`);
}

function pdfTexto(s) {
    return String(s ?? "").split("").map((ch) => {
        const c = ch.charCodeAt(0);
        if ("()\\".includes(ch)) return "\\" + ch;
        if (c > 255) return ch === "→" ? "->" : (ch === "—" || ch === "–") ? "-" : "?";
        if (c > 126) return "\\" + c.toString(8).padStart(3, "0");
        return ch;
    }).join("");
}

function paginaGuia(det) {
    const L = [];
    const t = (x, y, s, z = 10, b) => L.push(`BT /${b ? "F2" : "F1"} ${z} Tf ${x} ${y} Td (${pdfTexto(s)}) Tj ET`);
    const ln = (y) => L.push(`0.8 G 0.6 w 50 ${y} m 545 ${y} l S`);
    const u = urgenciaOC(det);
    t(50, 790, "Tracking Logístico", 11, true); t(50, 776, "Guía de despacho", 8);
    t(400, 790, "Guía de despacho", 11, true); t(400, 776, `Generada ${fechaCorta(new Date().toISOString().slice(0, 10))}`, 8); ln(764);
    t(50, 733, `OC ${det.numero_oc}`, 18, true); t(50, 715, `${nombreCortoHito(det.estado_actual)}  |  ${u.largo}`, 10);
    let y = 684;
    [["Proveedor", `${det.proveedor.codigo} ${det.proveedor.nombre} (${det.proveedor.pais})`], ["Destino", `${det.tienda.codigo} ${det.tienda.nombre}`],
     ["Dirección", `${det.tienda.direccion || "—"}, ${det.tienda.ciudad}`], ["Emisión", fechaCorta(det.fecha_creacion)], ["Entrega estimada", fechaCorta(det.fecha_entrega_estimada)],
     ["Agrupación", det.agrupacion ? det.agrupacion.codigo : "—"], ["Mercancía", det.tipo_mercancia || "—"], ["Unidades", det.unidades != null ? num(det.unidades) : "—"],
     ["Valor declarado", det.valor_declarado != null ? fmtMoney(det.valor_declarado) : "—"]]
        .forEach(([k, v]) => { t(50, y, k, 8, true); t(160, y, v, 10); y -= 19; });
    ln(y + 6); y -= 16; t(50, y, "Hitos", 9, true); y -= 18;
    const idx = HITOS_OC.findIndex((h) => h.codigo === det.estado_actual);
    HITOS_OC.forEach((h, k) => {
        const r = det.historial.filter((x) => x.estado === h.codigo).pop();
        t(50, y, k < idx ? "x" : k === idx ? ">" : "-", 10, true); t(66, y, h.corto, 10, k <= idx); t(470, y, r ? fechaCorta(r.fecha_registro) : "", 9); y -= 17;
        if (r?.observaciones) { t(66, y, r.observaciones.slice(0, 90), 8); y -= 14; }
    });
    ln(130); t(50, 105, "Recibido por: ______________________________", 10); t(330, 105, "Fecha: ____ / ____ / ________", 10);
    return L.join("\n");
}

async function descargarGuias(lista) {
    if (!lista.length) return;
    avisar(`Preparando ${lista.length} guía${lista.length > 1 ? "s" : ""}…`);
    try {
        const detalles = [];
        for (const o of lista) detalles.push(await API.get(`/api/ordenes/${o.id}`));
        const streams = detalles.map(paginaGuia);
        const objs = [];
        objs[1] = "<< /Type /Catalog /Pages 2 0 R >>";
        objs[2] = `<< /Type /Pages /Kids [${streams.map((_, i) => `${5 + i * 2} 0 R`).join(" ")}] /Count ${streams.length} >>`;
        objs[3] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>";
        objs[4] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>";
        streams.forEach((s, i) => {
            objs[5 + i * 2] = `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents ${6 + i * 2} 0 R >>`;
            objs[6 + i * 2] = `<< /Length ${s.length} >>\nstream\n${s}\nendstream`;
        });
        let pdf = "%PDF-1.4\n"; const off = [];
        for (let i = 1; i < objs.length; i++) { off[i] = pdf.length; pdf += `${i} 0 obj\n${objs[i]}\nendobj\n`; }
        const x = pdf.length;
        pdf += `xref\n0 ${objs.length}\n0000000000 65535 f \n` + off.slice(1).map((o) => `${String(o).padStart(10, "0")} 00000 n \n`).join("")
            + `trailer\n<< /Size ${objs.length} /Root 1 0 R >>\nstartxref\n${x}\n%%EOF`;
        bajar(new Blob([pdf], { type: "application/pdf" }), lista.length === 1 ? `guia_${lista[0].numero_oc}.pdf` : `guias_${lista.length}_oc.pdf`);
        avisar(`${lista.length} guía${lista.length > 1 ? "s" : ""} descargada${lista.length > 1 ? "s" : ""}`);
    } catch (error) {
        mostrarAlerta(error.message, "err");
    }
}

function bajar(blob, nombre) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = nombre; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// ---------------------------------------------------------------------
// Utilidades
// ---------------------------------------------------------------------
function agrupar(lista, clave) { return lista.reduce((m, o) => { (m[clave(o)] ||= []).push(o); return m; }, {}); }
function peorAtraso(l) { return Math.max(...l.map((o) => -o.u.dias)); }
function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

let temporizadorToast = null;
function avisar(msg) {
    const t = $("toast");
    t.textContent = msg; t.hidden = false;
    clearTimeout(temporizadorToast);
    temporizadorToast = setTimeout(() => { t.hidden = true; }, 3200);
}

function mostrarAlerta(msg, tipo) {
    const cls = { ok: "dash-alert-ok", err: "dash-alert-err", warn: "dash-alert-warn" }[tipo] || "dash-alert-warn";
    $("alert-container").innerHTML = `<div class="dash-alert ${cls}" role="alert"><span>${escapeHtml(msg)}</span>
        <button type="button" class="dash-alert-close" aria-label="Cerrar" onclick="this.parentElement.remove()">×</button></div>`;
}
