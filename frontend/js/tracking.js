/**
 * Vista de línea de tiempo para consulta de tracking por tienda.
 */

document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("form-buscar-oc");
    const inputOc = document.getElementById("numero_oc");
    const resultado = document.getElementById("resultado-tracking");
    const vacio = document.getElementById("estado-vacio");
    const errorBox = document.getElementById("error-box");

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const numeroOc = inputOc.value.trim().toUpperCase();
        if (!numeroOc) return;

        vacio.classList.add("d-none");
        resultado.classList.add("d-none");
        errorBox.classList.add("d-none");

        try {
            const timeline = await API.getTimeline(numeroOc);
            renderTimeline(timeline);
            resultado.classList.remove("d-none");
        } catch (error) {
            errorBox.textContent = error.message;
            errorBox.classList.remove("d-none");
        }
    });

    function renderTimeline(data) {
        const alerta = calcularAlerta(data);
        const alertCss = `alerta-${alerta.css}`;

        document.getElementById("oc-numero").textContent = data.numero_oc;
        document.getElementById("oc-tienda").textContent =
            `${data.tienda.nombre} — ${data.tienda.ciudad}`;
        document.getElementById("oc-proveedor").textContent =
            `${data.proveedor.nombre} (${data.proveedor.pais})`;
                
        // Fechas con clase fecha-secundario (tono apagado)
        document.getElementById("oc-fecha").textContent = formatearFecha(data.fecha_creacion);
        document.getElementById("oc-entrega").textContent =
            data.fecha_entrega_estimada
                ? formatearFecha(data.fecha_entrega_estimada)
                : "—";

        document.getElementById("oc-estado-actual").textContent = data.nombre_estado_actual;
        
        document.getElementById("oc-dias").textContent =
            data.dias_transito_estimado != null
                ? `${data.dias_transito_estimado} días de emisión a entrega`
                : "—";

        // Cargar Badge de Alerta (Semáforo)
        document.getElementById("oc-alerta-badge").innerHTML = 
            `<span class="estado-alerta-pill estado-alerta-${alerta.css}">${alerta.label}</span>`;

        // Renderizar hitos con la clase de alerta para el hito activo
        const container = document.getElementById("timeline-hitos");
        container.innerHTML = data.hitos
            .map((hito, index) => renderHito(hito, index === data.hitos.length - 1, alertCss))
            .join("");

        const historialBody = document.getElementById("historial-body");
        historialBody.innerHTML = data.historial
            .slice()
            .reverse()
            .map(
                (h) => `
            <tr>
                <td>${formatearFechaHora(h.fecha_registro)}</td>
                <td><span class="estado-pill estado-${h.estado.toLowerCase()}">${escapeHtml(h.nombre_estado)}</span></td>
                <td>${h.observaciones ? escapeHtml(h.observaciones) : "—"}</td>
                <td>${h.usuario ? escapeHtml(h.usuario) : "—"}</td>
            </tr>`
            )
            .join("");
    }

    function renderHito(hito, isLast, alertCss) {
        const iconClass = hito.icono || "bi-circle";
        const isActivo = hito.estado_visual === "activo";
        
        // Connector styling for active steps
        const connectorClass = isActivo ? `${hito.estado_visual} ${alertCss}` : hito.estado_visual;
        const connector = isLast ? "" : `<div class="timeline-connector ${connectorClass}"></div>`;

        // Item class contains the alert level for semáforo colors
        const itemClass = isActivo ? `${hito.estado_visual} ${alertCss}` : hito.estado_visual;

        return `
            <div class="timeline-item ${itemClass}">
                <div class="timeline-marker">
                    <div class="timeline-icon">
                        <i class="bi ${iconClass}"></i>
                    </div>
                    ${connector}
                </div>
                <div class="timeline-content">
                    <h4 class="timeline-title">${escapeHtml(hito.nombre)}</h4>
                    <p class="timeline-meta">
                        ${
                            hito.fecha
                                ? `<i class="bi bi-calendar3"></i> ${formatearFechaHora(hito.fecha)}`
                                : '<span class="text-muted">Pendiente</span>'
                        }
                    </p>
                    <span class="timeline-badge badge-${hito.estado_visual} ${isActivo ? alertCss : ''}">
                        ${etiquetaVisual(hito.estado_visual)}
                    </span>
                </div>
            </div>`;
    }

    function etiquetaVisual(estado) {
        const map = {
            completado: "Completado",
            activo: "En curso",
            pendiente: "Pendiente",
        };
        return map[estado] || estado;
    }

    /** Semáforo de la OC con la escala compartida (js/urgencia.js). */
    function calcularAlerta(data) {
        const u = urgenciaOC(data);
        const css = { vencida: "vencida", urgente: "urgente", proxima: "proxima", entregada: "entregado", cancelada: "cancelado" }[u.nivel] || "proceso";
        return { label: u.largo, css };
    }

    function formatearFecha(fechaIso) {
        return fechaCorta(fechaIso);
    }

    function formatearFechaHora(fechaIso) {
        const d = new Date(fechaIso);
        const dos = (n) => String(n).padStart(2, "0");
        return `${dos(d.getDate())}/${dos(d.getMonth() + 1)}/${d.getFullYear()} ${dos(d.getHours())}:${dos(d.getMinutes())}`;
    }

    // Permite abrir la consulta directamente: tracking.html?oc=4500081234
    const ocInicial = new URLSearchParams(location.search).get("oc");
    if (ocInicial) {
        inputOc.value = ocInicial;
        form.requestSubmit();
    }
});
