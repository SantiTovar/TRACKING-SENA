/**
 * Dashboard — Cuadro General
 * Diseño dark edition (Linear/Vercel style)
 */

/* ─────────────────────────────────────────────────────
   INICIALIZACIÓN
   ───────────────────────────────────────────────────── */
document.addEventListener("DOMContentLoaded", async () => {
    await window.AUTH_READY;
    await cargarDashboard();

    document.getElementById("btn-cargar-excel").addEventListener("click", async () => {
        const input = document.getElementById("archivo-excel");
        if (!input.files.length) {
            mostrarAlerta("Seleccione un archivo Excel antes de importar.", "warn");
            return;
        }
        try {
            const resultado = await API.cargarExcel(input.files[0]);
            const box = document.getElementById("resultado-carga");

            let erroresHtml = "";
            if (resultado.errores && resultado.errores.length) {
                erroresHtml = `<div style="margin-top:1rem; font-size:12px; color:var(--warning);">
                    <strong style="font-weight:600;">Errores (${resultado.errores.length}):</strong>
                    <ul style="margin:0.4rem 0 0 1rem; padding:0;">
                        ${resultado.errores.map(e => `<li style="margin-bottom:0.2rem;">${escapeHtml(e)}</li>`).join("")}
                    </ul>
                </div>`;
            }

            box.innerHTML = `
                <div class="upload-result-label">Resultado de importación</div>
                <span class="upload-success-count">${resultado.creadas}</span>
                <span class="upload-success-label">OC(s) importadas${resultado.agrupacion ? ` · ${escapeHtml(resultado.agrupacion)}` : ""}</span>
                ${erroresHtml}`;

            input.value = "";
            await cargarDashboard();
        } catch (error) {
            mostrarAlerta(error.message, "err");
        }
    });
});

/* ─────────────────────────────────────────────────────
   CARGA PRINCIPAL
   ───────────────────────────────────────────────────── */
async function cargarDashboard() {
    const data = await API.getDashboard();
    renderKpis(data);
    try {
        renderGraficos(data);
    } catch (e) {
        console.error("Error renderizando gráficos:", e);
        document.querySelectorAll(".chart-primary, .chart-sidebar-item").forEach(el => {
            const canvas = el.querySelector("canvas");
            if (canvas) {
                canvas.insertAdjacentHTML("afterend",
                    `<p style="font-size:11px; color:var(--danger); margin-top:0.5rem;">Error al cargar gráfico: ${e.message}</p>`);
            }
        });
    }
    renderAgrupaciones(data.agrupaciones);
}

/* ─────────────────────────────────────────────────────
   # renderKpis — actualiza los 5 valores individuales
   Los IDs corresponden a elementos fijos en el HTML.
   ───────────────────────────────────────────────────── */
function renderKpis(data) {
    document.getElementById("kpi-total-ocs").textContent   = data.total_ordenes;
    document.getElementById("kpi-agrupaciones").textContent = data.total_agrupaciones;
    document.getElementById("kpi-tiendas").textContent     = data.total_tiendas_destino;
    document.getElementById("kpi-transito").textContent    = data.ordenes_en_transito;
    document.getElementById("kpi-unidades").textContent    = data.total_unidades.toLocaleString("es-CO");
    document.getElementById("kpi-valor").textContent       = fmtMoney(data.valor_declarado_total);
}

/* ─────────────────────────────────────────────────────
   # renderGraficos — 4 charts con dark theme
   Usa Chart.defaults globales para aplicar el tema oscuro
   a todos los ejes, labels y grid lines.
   ───────────────────────────────────────────────────── */
function renderGraficos(data) {
    // === Aplicar light theme global a Chart.js ===
    Chart.defaults.color          = "#888888";
    Chart.defaults.borderColor    = "#e5e5e5";
    Chart.defaults.font.family    = "'Inter', system-ui, sans-serif";
    Chart.defaults.font.size      = 11;
    Chart.defaults.font.weight    = "300";

    // Recopilar órdenes de todas las agrupaciones
    const ordenes = [];
    data.agrupaciones.forEach(ag => {
        if (ag.ordenes) ordenes.push(...ag.ordenes);
    });

    // Destruir instancias previas para evitar bugs de redibujado
    if (window._charts) {
        window._charts.forEach(c => c.destroy());
    }
    window._charts = [];

    // ── GRÁFICO 1: Distribución por Estado (Doughnut) ──
    const estadosLabels     = data.por_estado.map(e => e.nombre);
    const estadosCantidades = data.por_estado.map(e => e.cantidad);
    const estadosColores    = [
        "#6366f1",  // CREACION              — acento indigo
        "#3b82f6",  // CEDI_ORIGEN           — azul
        "#8b5cf6",  // TRANSPORTE_INTL       — violeta
        "#f59e0b",  // TRANSPORTE_NACIONAL   — ámbar
        "#22c55e",  // PROCESAMIENTO_CEDI    — verde
        "#14b8a6",  // TRANSPORTE_FINAL      — teal
    ];

    const ctxEstados = document.getElementById("chart-estados").getContext("2d");
    window._charts.push(new Chart(ctxEstados, {
        type: "doughnut",
        data: {
            labels: estadosLabels,
            datasets: [{
                data: estadosCantidades,
                backgroundColor: estadosColores,
                borderColor: "#f7f7f7",   /* borde del doughnut = fondo de la página */
                borderWidth: 3,
                hoverBorderColor: "#0f0f0f"
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "62%",
            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        boxWidth: 8,
                        boxHeight: 8,
                        padding: 12,
                        font: { size: 11, weight: "300" },
                        color: "#555555"
                    }
                },
                tooltip: {
                    backgroundColor: "#ffffff",
                    borderColor: "#e0e0e0",
                    borderWidth: 1,
                    titleColor: "#111111",
                    bodyColor: "#777777",
                    padding: 10
                }
            }
        }
    }));

    // === Procesar datos para charts 2, 3 y 4 ===
    const bySupplier  = {};
    const byCity      = {};
    const transitByS  = {};

    ordenes.forEach(o => {
        const prov   = o.proveedor_nombre || "Desconocido";
        const ciudad = o.tienda_ciudad    || "Desconocido";

        bySupplier[prov]  = (bySupplier[prov] || 0) + 1;
        byCity[ciudad]    = (byCity[ciudad]    || 0) + 1;

        if (o.dias_transito_estimado != null) {
            transitByS[prov] = transitByS[prov] || [];
            transitByS[prov].push(o.dias_transito_estimado);
        }
    });

    const avgTransit = {};
    Object.keys(transitByS).forEach(p => {
        const arr = transitByS[p];
        avgTransit[p] = Math.round((arr.reduce((a, b) => a + b, 0) / arr.length) * 10) / 10;
    });

    // Opciones base para bar charts oscuros
    const darkBarOpts = (xLabel = "") => ({
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: {
            backgroundColor: "#ffffff", borderColor: "#e0e0e0", borderWidth: 1,
            titleColor: "#111111", bodyColor: "#777777", padding: 8
        }},
        scales: {
            x: {
                grid: { color: "#1a1a1a" },
                ticks: { color: "#444", font: { size: 10, weight: "300" } }
            },
            y: {
                beginAtZero: true,
                grid: { color: "#1a1a1a" },
                ticks: { color: "#444", font: { size: 10, weight: "300" }, stepSize: 1 },
                ...(xLabel ? { title: { display: true, text: xLabel, color: "#444", font: { size: 10 } }} : {})
            }
        }
    });

    // ── GRÁFICO 2: Órdenes por Proveedor ──
    const supNames  = Object.keys(bySupplier);
    const supCounts = Object.values(bySupplier);
    const ctxProv   = document.getElementById("chart-proveedores").getContext("2d");
    window._charts.push(new Chart(ctxProv, {
        type: "bar",
        data: {
            labels: supNames.length ? supNames : ["Sin datos"],
            datasets: [{
                data: supCounts.length ? supCounts : [0],
                backgroundColor: "rgba(99,102,241,0.6)",
                borderColor: "#6366f1",
                borderWidth: 1,
                borderRadius: 0
            }]
        },
        options: darkBarOpts()
    }));

    // ── GRÁFICO 3: Tiempos promedio por Proveedor ──
    const tLabels = Object.keys(avgTransit);
    const tValues = Object.values(avgTransit);
    const ctxTiempos = document.getElementById("chart-tiempos").getContext("2d");
    window._charts.push(new Chart(ctxTiempos, {
        type: "bar",
        data: {
            labels: tLabels.length ? tLabels : ["Sin datos"],
            datasets: [{
                data: tValues.length ? tValues : [0],
                backgroundColor: "rgba(34,197,94,0.4)",
                borderColor: "#22c55e",
                borderWidth: 1,
                borderRadius: 0
            }]
        },
        options: darkBarOpts("días")
    }));

    // ── GRÁFICO 4: Órdenes por Ciudad (horizontal) ──
    const cityNames  = Object.keys(byCity);
    const cityCounts = Object.values(byCity);
    const ctxCiudades = document.getElementById("chart-ciudades").getContext("2d");
    window._charts.push(new Chart(ctxCiudades, {
        type: "bar",
        data: {
            labels: cityNames.length ? cityNames : ["Sin datos"],
            datasets: [{
                data: cityCounts.length ? cityCounts : [0],
                backgroundColor: "rgba(245,158,11,0.4)",
                borderColor: "#f59e0b",
                borderWidth: 1,
                borderRadius: 0
            }]
        },
        options: {
            ...darkBarOpts(),
            indexAxis: "y"
        }
    }));
}

/* ─────────────────────────────────────────────────────
   # renderAgrupaciones — lista de grupos con tabla de OCs
   Genera HTML para cada agrupación con su tabla interna.
   ───────────────────────────────────────────────────── */
function renderAgrupaciones(agrupaciones) {
    const container = document.getElementById("agrupaciones-container");

    if (!agrupaciones || !agrupaciones.length) {
        container.innerHTML = `
            <div class="ag-empty-state">
                <div style="font-size:11px; text-transform:uppercase; letter-spacing:0.12em; color:var(--text-sub); margin-bottom:0.5rem;">Sin datos</div>
                <div>No hay agrupaciones ni órdenes registradas aún.</div>
            </div>`;
        return;
    }

    container.innerHTML = agrupaciones.map(ag => {
        const ordenes = ag.ordenes || [];
        return `
        <div class="ag-group">
            <div class="ag-group-header">
                <div class="ag-group-left">
                    <span class="ag-code-badge">${escapeHtml(ag.codigo)}</span>
                    <span class="ag-nombre">${escapeHtml(ag.nombre)}</span>
                </div>
                <div class="ag-group-right">
                    <span class="ag-stat">${ag.total_ocs} orden${ag.total_ocs !== 1 ? "es" : ""}</span>
                    <span class="ag-stat">${ag.total_unidades.toLocaleString("es-CO")} und.</span>
                    <span class="ag-stat">${fmtMoney(ag.valor_total)}</span>
                    ${ag.fecha_entrega_min
                        ? `<span class="ag-stat">Entrega: ${fmtRangoFechas(ag.fecha_entrega_min, ag.fecha_entrega_max)}</span>`
                        : ""}
                </div>
            </div>

            <div style="overflow-x:auto;">
                <table class="dash-table">
                    <thead>
                        <tr>
                            <th>Orden de compra</th>
                            <th>Mercancía</th>
                            <th>Tienda</th>
                            <th>Proveedor</th>
                            <th>Entrega estimada</th>
                            <th>Estado</th>
                            <th>Progreso</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${ordenes.map(o => {
                            const alerta   = getAlertaStatus(o);
                            const progreso = getProgreso(o.estado_actual);
                            return `
                            <tr>
                                <td>
                                    <span class="oc-num">${escapeHtml(o.numero_oc)}</span>
                                    ${o.unidades != null ? `<span class="cell-sub">${o.unidades} unidades</span>` : ""}
                                </td>
                                <td>${o.tipo_mercancia ? escapeHtml(o.tipo_mercancia) : "—"}</td>
                                <td>
                                    ${escapeHtml(o.tienda_nombre)}
                                    <span class="cell-sub">${escapeHtml(o.tienda_ciudad)}</span>
                                </td>
                                <td>${escapeHtml(o.proveedor_nombre)}</td>
                                <td style="color:var(--text-sub); font-size:12px;">
                                    ${o.fecha_entrega_estimada ? fmtFecha(o.fecha_entrega_estimada) : "—"}
                                </td>
                                <td>
                                    <span class="status-chip chip-${alerta.css}">${alerta.label}</span>
                                    <div class="estado-name">${escapeHtml(o.nombre_estado_actual)}</div>
                                </td>
                                <td>
                                    <div class="prog-wrap">
                                        <div class="prog-fill" style="width:${progreso}%"></div>
                                    </div>
                                    <span class="prog-label">${progreso}%</span>
                                </td>
                            </tr>`;
                        }).join("")}
                    </tbody>
                </table>
            </div>
        </div>`;
    }).join("");
}

/* ─────────────────────────────────────────────────────
   HELPERS — formato y semáforo
   ───────────────────────────────────────────────────── */
function fmtMoney(n) {
    return new Intl.NumberFormat("es-CO", {
        style: "currency", currency: "COP", maximumFractionDigits: 0
    }).format(n);
}

function fmtFecha(f) {
    return new Date(f + "T00:00:00").toLocaleDateString("es-CO", {
        year: "numeric", month: "short", day: "numeric"
    });
}

function fmtRangoFechas(min, max) {
    if (!min && !max) return "—";
    if (min === max || !max) return fmtFecha(min);
    return `${fmtFecha(min)} – ${fmtFecha(max)}`;
}

function mostrarAlerta(msg, tipo) {
    const map = { ok: "dash-alert-ok", err: "dash-alert-err", warn: "dash-alert-warn" };
    const cls = map[tipo] || "dash-alert-warn";
    document.getElementById("alert-container").innerHTML =
        `<div class="dash-alert ${cls}">
            <span>${escapeHtml(msg)}</span>
            <button class="dash-alert-close" onclick="this.parentElement.remove()">×</button>
        </div>`;
}

/**
 * Semáforo de entrega:
 * Entregado → verde  | Retrasado → rojo
 * Riesgo    → ámbar  | En proceso → acento
 * Cancelado → gris
 */
function getAlertaStatus(o) {
    if (o.estado_actual === "CANCELADO") {
        return { label: "Cancelado", css: "cancelado" };
    }
    if (o.estado_actual === "TRANSPORTE_FINAL") {
        return { label: "Entregado", css: "entregado" };
    }
    if (o.fecha_entrega_estimada) {
        const hoy      = new Date();
        const entrega  = new Date(o.fecha_entrega_estimada + "T00:00:00");
        const diffDays = Math.ceil((entrega - hoy) / 86400000);

        if (diffDays < 0)  return { label: "Retrasado",      css: "retrasado" };
        if (diffDays <= 2) return { label: "Riesgo retraso", css: "riesgo" };
    }
    return { label: "En proceso", css: "proceso" };
}

/** Porcentaje de avance según el hito logístico actual */
function getProgreso(estado) {
    const map = {
        CREACION:                  0,
        CEDI_ORIGEN:               20,
        TRANSPORTE_INTERNACIONAL:  40,
        TRANSPORTE_CEDI_NACIONAL:  60,
        PROCESAMIENTO_CEDI:        80,
        TRANSPORTE_FINAL:          100,
    };
    return map[estado] ?? 0;
}
