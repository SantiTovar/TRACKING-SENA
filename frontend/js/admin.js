/**
 * Dashboard administrador: OC, catálogos, tiempos y escaneo.
 */

document.addEventListener("DOMContentLoaded", async () => {
    await window.AUTH_READY;

    const alertContainer = document.getElementById("alert-container");

    await Promise.all([
        cargarSelects(),
        cargarOrdenes(),
        cargarTablaTiendas(),
        cargarTablaProveedores(),
        cargarConfigTransito(),
    ]);

    document.getElementById("form-crear-oc").addEventListener("submit", onCrearOc);
    document.getElementById("form-tienda").addEventListener("submit", onCrearTienda);
    document.getElementById("form-proveedor").addEventListener("submit", onCrearProveedor);
    document.getElementById("form-transito").addEventListener("submit", onGuardarTransito);
    document.getElementById("form-escaneo").addEventListener("submit", onEscaneo);
    document.getElementById("form-cambiar-password").addEventListener("submit", onCambiarPassword);

    document.getElementById("buscar-tienda").addEventListener("input", debounce(async (e) => {
        await cargarSelects(e.target.value, document.getElementById("buscar-proveedor").value);
    }, 300));

    document.getElementById("buscar-proveedor").addEventListener("input", debounce(async (e) => {
        await cargarSelects(document.getElementById("buscar-tienda").value, e.target.value);
    }, 300));

    document.getElementById("filtro-tiendas").addEventListener("input", debounce(async (e) => {
        await cargarTablaTiendas(e.target.value);
    }, 300));

    document.getElementById("filtro-proveedores").addEventListener("input", debounce(async (e) => {
        await cargarTablaProveedores(e.target.value);
    }, 300));

    /** Fecha de hoy en formato AAAA-MM-DD (hora local), para el límite del calendario. */
    function hoyIso() {
        const d = new Date();
        return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    }

    const inputFecha = document.getElementById("fecha_creacion");
    inputFecha.max = hoyIso(); // no se permiten fechas futuras
    inputFecha.value = hoyIso();

    async function onCrearOc(event) {
        event.preventDefault();
        const form = event.target;
        // Validación en el navegador: marca en rojo los campos inválidos y
        // muestra el mensaje de cada uno. Si algo falla, no se llama a la API.
        if (!form.checkValidity()) {
            form.classList.add("was-validated");
            mostrarAlerta("Revise los campos marcados en rojo.", "warning");
            return;
        }
        form.classList.remove("was-validated");
        const formData = new FormData(form);
        try {
            const payload = {
                numero_oc: formData.get("numero_oc"),
                fecha_creacion: formData.get("fecha_creacion") || null,
                tienda_id: parseInt(formData.get("tienda_id"), 10),
                proveedor_id: parseInt(formData.get("proveedor_id"), 10),
                unidades: parseInt(formData.get("unidades") || "0", 10),
                tipo_mercancia: formData.get("tipo_mercancia") || null,
                valor_declarado: formData.get("valor_declarado")
                    ? parseFloat(formData.get("valor_declarado"))
                    : null,
                observaciones: formData.get("observaciones") || null,
            };
            const agCodigo = formData.get("agrupacion_codigo");
            if (agCodigo) {
                const ags = await API.getAgrupaciones();
                let ag = ags.find((a) => a.codigo === String(agCodigo).toUpperCase());
                if (!ag) {
                    ag = await API.crearAgrupacion({
                        codigo: String(agCodigo).toUpperCase(),
                        nombre: `Agrupación ${agCodigo}`,
                    });
                }
                payload.agrupacion_id = ag.id;
            }
            const orden = await API.crearOrden(payload);
            mostrarAlerta(
                `OC ${orden.numero_oc} creada. Entrega estimada: ${formatearFecha(orden.fecha_entrega_estimada)} (${orden.dias_transito_estimado} días)`,
                "success"
            );
            form.reset();
            inputFecha.value = hoyIso();
            await cargarOrdenes();
        } catch (error) {
            mostrarAlerta(error.message, "danger");
        }
    }

    async function onCrearTienda(event) {
        event.preventDefault();
        const fd = new FormData(event.target);
        try {
            await API.crearTienda({
                codigo: fd.get("codigo"),
                nombre: fd.get("nombre"),
                ciudad: fd.get("ciudad"),
                direccion: fd.get("direccion") || null,
            });
            mostrarAlerta("Tienda agregada correctamente.", "success");
            event.target.reset();
            await Promise.all([cargarSelects(), cargarTablaTiendas()]);
        } catch (error) {
            mostrarAlerta(error.message, "danger");
        }
    }

    async function onCrearProveedor(event) {
        event.preventDefault();
        const fd = new FormData(event.target);
        try {
            await API.crearProveedor({
                codigo: fd.get("codigo"),
                nombre: fd.get("nombre"),
                pais: fd.get("pais"),
            });
            mostrarAlerta("Proveedor agregado correctamente.", "success");
            event.target.reset();
            await Promise.all([cargarSelects(), cargarTablaProveedores()]);
        } catch (error) {
            mostrarAlerta(error.message, "danger");
        }
    }

    async function onGuardarTransito(event) {
        event.preventDefault();
        const inputs = document.querySelectorAll(".input-dias-transito");
        const items = Array.from(inputs).map((input) => ({
            estado_codigo: input.dataset.estado,
            dias_estimados: parseInt(input.value, 10),
        }));
        try {
            await API.actualizarConfigTransito(items);
            mostrarAlerta("Tiempos de tránsito actualizados.", "success");
        } catch (error) {
            mostrarAlerta(error.message, "danger");
        }
    }

    async function onEscaneo(event) {
        event.preventDefault();
        const resultado = document.getElementById("escaneo-resultado");
        try {
            const res = await API.registrarEscaneo({
                numero_oc: document.getElementById("escaneo-oc").value.trim(),
                punto_escaneo: document.getElementById("escaneo-punto").value,
                observaciones: document.getElementById("escaneo-obs").value || null,
            });
            resultado.innerHTML = `
                <div class="alert alert-success">
                    <i class="bi bi-check-circle me-1"></i> ${escapeHtml(res.mensaje)}
                </div>`;
            document.getElementById("escaneo-oc").value = "";
            document.getElementById("escaneo-oc").focus();
            await cargarOrdenes();
        } catch (error) {
            resultado.innerHTML = `<div class="alert alert-danger">${escapeHtml(error.message)}</div>`;
        }
    }

    async function onCambiarPassword(event) {
        event.preventDefault();
        const resultado = document.getElementById("cambiar-password-resultado");
        const actual = document.getElementById("password_actual").value;
        const nueva = document.getElementById("password_nueva").value;
        try {
            const res = await API.cambiarPassword(actual, nueva);
            resultado.innerHTML = `<div class="alert alert-success">${escapeHtml(res.mensaje)}</div>`;
            event.target.reset();
        } catch (error) {
            resultado.innerHTML = `<div class="alert alert-danger">${escapeHtml(error.message)}</div>`;
        }
    }

    async function cargarSelects(qTienda = "", qProv = "") {
        const [tiendas, proveedores] = await Promise.all([
            API.getTiendas(qTienda || undefined),
            API.getProveedores(qProv || undefined),
        ]);
        document.getElementById("tienda_id").innerHTML = tiendas
            .map((t) => `<option value="${t.id}">${escapeHtml(t.codigo)} — ${escapeHtml(t.nombre)} (${escapeHtml(t.ciudad)})</option>`)
            .join("");
        document.getElementById("proveedor_id").innerHTML = proveedores
            .map((p) => `<option value="${p.id}">${escapeHtml(p.codigo)} — ${escapeHtml(p.nombre)} (${escapeHtml(p.pais)})</option>`)
            .join("");
    }

    async function cargarOrdenes() {
        const tbody = document.getElementById("tabla-ordenes-body");
        try {
            const ordenes = await API.getOrdenes();
            if (!ordenes.length) {
                tbody.innerHTML = `<tr><td colspan="8" class="text-center text-muted py-4">No hay órdenes registradas.</td></tr>`;
                return;
            }
            tbody.innerHTML = ordenes.map((o) => {
                const alerta = calcularAlerta(o);
                return `
                <tr>
                    <td><span class="oc-badge">${escapeHtml(o.numero_oc)}</span></td>
                    <td><span class="fecha-secundario">${formatearFecha(o.fecha_creacion)}</span></td>
                    <td><span class="fecha-secundario">${o.fecha_entrega_estimada ? formatearFecha(o.fecha_entrega_estimada) : "—"}</span></td>
                    <td>${escapeHtml(o.tienda_nombre)}</td>
                    <td>${escapeHtml(o.proveedor_nombre)}</td>
                    <td>
                        <span class="estado-pill estado-alerta-${alerta.css} d-block mb-1 text-center">${alerta.icon} ${alerta.label}</span>
                        <small class="text-secondary d-block text-center" style="font-size:0.7rem">${escapeHtml(o.nombre_estado_actual)}</small>
                    </td>
                    <td>${barraProgreso(o.estado_actual)}</td>
                    <td>
                        <button class="btn btn-sm btn-outline-primary btn-avanzar"
                            data-id="${o.id}" data-oc="${escapeHtml(o.numero_oc)}"
                            ${o.estado_actual === "TRANSPORTE_FINAL" ? "disabled" : ""}>
                            <i class="bi bi-arrow-right-circle"></i>
                        </button>
                    </td>
                </tr>`;
            }).join("");

            document.querySelectorAll(".btn-avanzar").forEach((btn) => {
                btn.addEventListener("click", () => avanzarOrden(btn));
            });
        } catch (error) {
            mostrarAlerta(error.message, "danger");
        }
    }

    function calcularAlerta(o) {
        if (o.estado_actual === 'CANCELADO') {
            return { label: 'Cancelado', css: 'cancelado', icon: '⚫' };
        }
        if (o.estado_actual === 'TRANSPORTE_FINAL') {
            return { label: 'Entregado', css: 'entregado', icon: '🟢' };
        }
        
        if (o.fecha_entrega_estimada) {
            const hoy = new Date();
            const entrega = new Date(o.fecha_entrega_estimada + "T00:00:00");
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

    async function cargarTablaTiendas(q = "") {
        const tbody = document.getElementById("tabla-tiendas-body");
        const tiendas = await API.getTiendas(q || undefined);
        tbody.innerHTML = tiendas.map((t) => `
            <tr><td>${escapeHtml(t.codigo)}</td><td>${escapeHtml(t.nombre)}</td><td>${escapeHtml(t.ciudad)}</td><td>${t.direccion ? escapeHtml(t.direccion) : "—"}</td></tr>
        `).join("") || `<tr><td colspan="4" class="text-muted">Sin tiendas</td></tr>`;
    }

    async function cargarTablaProveedores(q = "") {
        const tbody = document.getElementById("tabla-proveedores-body");
        const proveedores = await API.getProveedores(q || undefined);
        tbody.innerHTML = proveedores.map((p) => `
            <tr><td>${escapeHtml(p.codigo)}</td><td>${escapeHtml(p.nombre)}</td><td>${escapeHtml(p.pais)}</td></tr>
        `).join("") || `<tr><td colspan="3" class="text-muted">Sin proveedores</td></tr>`;
    }

    async function cargarConfigTransito() {
        const tbody = document.getElementById("tabla-transito-body");
        const configs = await API.getConfigTransito();
        tbody.innerHTML = configs.map((c) => `
            <tr>
                <td>${c.nombre_estado}</td>
                <td style="max-width:120px">
                    <input type="number" min="0" max="365" class="form-control input-dias-transito"
                           data-estado="${c.estado_codigo}" value="${c.dias_estimados}">
                </td>
            </tr>`).join("");
    }

    async function avanzarOrden(btn) {
        const obs = prompt(`Observaciones para ${btn.dataset.oc} (opcional):`, "");
        if (obs === null) return;
        try {
            await API.avanzarEstado(btn.dataset.id, { observaciones: obs || null, usuario: "admin" });
            mostrarAlerta(`${btn.dataset.oc} avanzó al siguiente hito.`, "success");
            await cargarOrdenes();
        } catch (error) {
            mostrarAlerta(error.message, "danger");
        }
    }

    function barraProgreso(estadoActual) {
        const estados = ["CREACION","CEDI_ORIGEN","TRANSPORTE_INTERNACIONAL","TRANSPORTE_CEDI_NACIONAL","PROCESAMIENTO_CEDI","TRANSPORTE_FINAL"];
        const idx = estados.indexOf(estadoActual);
        const pct = Math.round(((idx + 1) / estados.length) * 100);
        return `<div class="progress progress-sm"><div class="progress-bar" style="width:${pct}%"></div></div>`;
    }

    function formatearFecha(fechaIso) {
        if (!fechaIso) return "—";
        return new Date(fechaIso + "T00:00:00").toLocaleDateString("es-CO", { year: "numeric", month: "short", day: "numeric" });
    }

    let temporizadorAlerta = null;

    function mostrarAlerta(mensaje, tipo) {
        // Cancelar el cierre automático de la alerta anterior para que no
        // borre la nueva antes de tiempo.
        clearTimeout(temporizadorAlerta);
        alertContainer.innerHTML = `
            <div class="alert alert-${tipo} alert-dismissible fade show">${escapeHtml(mensaje)}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>`;
        temporizadorAlerta = setTimeout(() => { alertContainer.innerHTML = ""; }, 6000);
    }

    function debounce(fn, ms) {
        let t;
        return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
    }
});
