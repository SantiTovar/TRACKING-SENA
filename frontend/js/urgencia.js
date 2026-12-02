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
 *
 * La regla la calcula el backend (app/services/semaforo.py), con la fecha de
 * hoy en la zona horaria del negocio, y llega en los campos `urgencia` y
 * `dias_restantes` de cada OC. Aquí solo se traduce a texto.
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

/**
 * Texto de urgencia de una OC a partir del nivel que calcula el backend.
 * Recibe cualquier OC devuelta por la API (listado, detalle o línea de tiempo).
 */
function urgenciaOC(o) {
    const nivel = o.urgencia || "calma";
    const d = o.dias_restantes;
    const orden = d ?? 8000;
    if (nivel === "entregada") return { nivel, texto: "entregada", largo: "Entregada", orden: 9000 };
    if (d === null || d === undefined) return { nivel, texto: "sin fecha", largo: "Sin fecha estimada", orden };
    if (nivel === "vencida") return { nivel, texto: `+${-d} d`, largo: `Vencida hace ${-d} día${d === -1 ? "" : "s"}`, orden, dias: d };
    if (nivel === "urgente") {
        const t = d === 0 ? "vence hoy" : d === 1 ? "vence mañana" : `vence en ${d} d`;
        return { nivel, texto: t, largo: t.charAt(0).toUpperCase() + t.slice(1).replace(" d", " días"), orden, dias: d };
    }
    if (nivel === "proxima") return { nivel, texto: `vence en ${d} d`, largo: `Vence en ${d} días`, orden, dias: d };
    return { nivel, texto: `faltan ${d} d`, largo: "En fecha", orden, dias: d };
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
