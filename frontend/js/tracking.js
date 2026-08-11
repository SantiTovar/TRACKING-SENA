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
        // Nota: los campos de arriba usan textContent (no innerHTML), por lo que no requieren escapeHtml.
        
        // Fechas con clase fecha-secundario (tono apagado)
        document.getElementById("oc-fecha").textContent = formatearFecha(data.fecha_creacion);
        document.getElementById("oc-entrega").textContent =
            data.fecha_entrega_estimada
                ? formatearFecha(data.fecha_entrega_estimada)
                : "—";

        document.getElementById("oc-estado-actual").textContent = data.nombre_estado_actual;
        
        document.getElementById("oc-dias").textContent =
            data.dias_transito_estimado != null
                ? `${data.dias_transito_estimado} días`
                : "—";

        // Cargar Badge de Alerta (Semáforo)
        document.getElementById("oc-alerta-badge").innerHTML = 
            `<span class="estado-alerta-pill estado-alerta-${alerta.css}">${alerta.icon} ${alerta.label}</span>`;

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
                    <h4 class="timeline-title">${hito.nombre}</h4>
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

    function calcularAlerta(data) {
        if (data.estado_actual === 'CANCELADO') {
            return { label: 'Cancelado', css: 'cancelado', icon: '⚫' };
        }
        if (data.estado_actual === 'TRANSPORTE_FINAL') {
            return { label: 'Entregado', css: 'entregado', icon: '🟢' };
        }
        
        if (data.fecha_entrega_estimada) {
            const hoy = new Date();
            const entrega = new Date(data.fecha_entrega_estimada + "T00:00:00");
            const diffTime = entrega - hoy;
            const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
            
            if (diffDays < 0) {
                return { label: 'Retrasado', css: 'retrasado', icon: '🔴' };
            } else if (diffDays <= 2) {
                return { label: 'Riesgo de retraso', css: 'riesgo', icon: '🟡' };
            }
        }
        return { label: 'En proceso', css: 'proceso', icon: '🔵' };
    }

    function formatearFecha(fechaIso) {
        return new Date(fechaIso + "T00:00:00").toLocaleDateString("es-CO", {
            year: "numeric",
            month: "long",
            day: "numeric",
        });
    }

    function formatearFechaHora(fechaIso) {
        return new Date(fechaIso).toLocaleString("es-CO", {
            year: "numeric",
            month: "short",
            day: "numeric",
            hour: "2-digit",
            minute: "2-digit",
        });
    }
});
