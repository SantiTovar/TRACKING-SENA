/**
 * Urgencia y línea de hitos compartidas por el cuadro general, el panel
 * administrador y la consulta pública de tracking.
 *
 * Escala de urgencia (un solo significado en toda la aplicación):
 *   vencida  → rojo     (la fecha estimada ya pasó)
 *   urgente  → naranja  (vence hoy, mañana o en 2 días)
 *   proxima  → amarillo (vence en 3 a 5 días)
 *   calma    → sin color (faltan más de 5 días)
 *   entregada→ verde    (llegó al último hito)
 */

const HITOS_OC = [
    { codigo: "CREACION", corto: "Creada" },
    { codigo: "CEDI_ORIGEN", corto: "CEDI origen" },
    { codigo: "TRANSPORTE_INTERNACIONAL", corto: "Tránsito internacional" },
    { codigo: "TRANSPORTE_CEDI_NACIONAL", corto: "Aduana y CEDI nacional" },
    { codigo: "PROCESAMIENTO_CEDI", corto: "Procesamiento CEDI" },
    { codigo: "TRANSPORTE_FINAL", corto: "Entregada" },
];
const ESTADO_FINAL = "TRANSPORTE_FINAL";

function nombreCortoHito(codigo) {
    const h = HITOS_OC.find((x) => x.codigo === codigo);
    return h ? h.corto : codigo;
}

/** Días entre hoy (sin hora) y una fecha ISO "AAAA-MM-DD". Negativo = ya pasó. */
function diasHasta(fechaIso) {
    const hoy = new Date();
    hoy.setHours(0, 0, 0, 0);
    const f = new Date(fechaIso + "T00:00:00");
    return Math.round((f - hoy) / 86400000);
}

/**
 * Clasifica una OC según su fecha estimada de entrega.
 * Recibe cualquier objeto con estado_actual y fecha_entrega_estimada.
 */
function urgenciaOC(o) {
    if (o.estado_actual === "CANCELADO") return { nivel: "cancelada", texto: "cancelada", largo: "Cancelada", orden: 9999 };
    if (o.estado_actual === ESTADO_FINAL) return { nivel: "entregada", texto: "entregada", largo: "Entregada", orden: 9000 };
    if (!o.fecha_entrega_estimada) return { nivel: "calma", texto: "sin fecha", largo: "Sin fecha estimada", orden: 8000 };
    const d = diasHasta(o.fecha_entrega_estimada);
    if (d < 0) return { nivel: "vencida", texto: `+${-d} d`, largo: `Vencida hace ${-d} día${d === -1 ? "" : "s"}`, orden: d, dias: d };
    if (d <= 2) {
        const t = d === 0 ? "vence hoy" : d === 1 ? "vence mañana" : "vence en 2 d";
        return { nivel: "urgente", texto: t, largo: t.charAt(0).toUpperCase() + t.slice(1).replace(" d", " días"), orden: d, dias: d };
    }
    if (d <= 5) return { nivel: "proxima", texto: `vence en ${d} d`, largo: `Vence en ${d} días`, orden: d, dias: d };
    return { nivel: "calma", texto: `faltan ${d} d`, largo: "En fecha", orden: d, dias: d };
}

/** HTML de la mini línea de hitos (en qué paso va la OC). */
function lineaHitosHTML(estadoActual, nivel) {
    const idx = HITOS_OC.findIndex((h) => h.codigo === estadoActual);
    const color = ["vencida", "urgente", "proxima", "entregada"].includes(nivel) ? nivel : "";
    const partes = HITOS_OC.map((h, k) => {
        const linea = k > 0 ? `<i class="${k <= idx ? "done" : ""}"></i>` : "";
        const cls = k < idx ? "done" : k === idx ? `now ${color}` : "";
        return `${linea}<span class="${cls}" title="${h.corto}"></span>`;
    });
    return `<span class="hl" role="img" aria-label="Hito ${idx + 1} de ${HITOS_OC.length}: ${nombreCortoHito(estadoActual)}">${partes.join("")}</span>`;
}

/** Fecha ISO → DD/MM/AAAA (formato compacto para tablas). */
function fechaCorta(fechaIso) {
    if (!fechaIso) return "—";
    const [a, m, d] = String(fechaIso).slice(0, 10).split("-");
    return `${d}/${m}/${a}`;
}
