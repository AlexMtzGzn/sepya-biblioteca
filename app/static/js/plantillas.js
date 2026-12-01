
"use strict";

const API = "/api/v1/plantillas";

let plantillas = [];
let ocupado = false;

const lista = document.getElementById("lista-plantillas");
const mensaje = document.getElementById("mensaje-plantillas");

const filtroTipo = document.getElementById("filtro-tipo");
const filtroEstado = document.getElementById("filtro-estado");
const buscador = document.getElementById("buscar-plantilla");

function escaparHTML(valor) {
    const elemento = document.createElement("div");
    elemento.textContent = String(valor ?? "");
    return elemento.innerHTML;
}

function notificar(texto, error = false) {
    mensaje.className = error ? "alert-error" : "status-success";
    mensaje.textContent = texto;
}

async function solicitar(url, opciones = {}) {
    const respuesta = await fetch(url, opciones);

    if (!respuesta.ok) {
        const resultado = await respuesta.json().catch(() => ({}));
        const detalle = resultado.detail;

        throw new Error(
            Array.isArray(detalle)
                ? detalle.map(e => e.msg).join("; ")
                : detalle || `Error HTTP ${respuesta.status}`
        );
    }

    if (respuesta.status === 204) {
        return null;
    }

    return respuesta;
}

function actualizarResumen() {
    document.getElementById("total-plantillas").textContent =
        plantillas.length;

    document.getElementById("total-activas").textContent =
        plantillas.filter(p => p.activa).length;

    document.getElementById("total-predeterminadas").textContent =
        plantillas.filter(p => p.activa && p.predeterminada).length;

    document.getElementById("total-inactivas").textContent =
        plantillas.filter(p => !p.activa).length;
}

function botonAccion(id, accion, texto, deshabilitado = false, clase = "") {
    return `
        <button
            type="button"
            class="btn-secundario ${clase}"
            data-id="${Number(id)}"
            data-accion="${accion}"
            ${deshabilitado || ocupado ? "disabled" : ""}
        >
            ${texto}
        </button>
    `;
}

function tarjetaPlantilla(p) {
    const tipo = p.tipo === "dewey"
        ? "Clasificación Dewey"
        : "Código de barras";

    const papel = {
        carta: "Carta",
        a4: "A4",
        rollo: "Rollo térmico"
    }[p.papel] || p.papel;

    const capacidad = p.columnas * p.filas;

    return `
        <article class="plantilla-card">

            <div class="plantilla-header">

                <span class="plantilla-tipo">
                    ${escaparHTML(tipo)}
                </span>

                <span class="${p.activa ? "estado-activo" : "estado-inactivo"}">
                    ${p.activa ? "Activa" : "Inactiva"}
                </span>

            </div>

            <h3>${escaparHTML(p.nombre)}</h3>

            <div class="plantilla-medidas">
                ${escaparHTML(p.ancho)}
                ×
                ${escaparHTML(p.alto)} mm
            </div>

            <div class="plantilla-detalles">

                <div>
                    <span>Papel</span>
                    <strong>${escaparHTML(papel)}</strong>
                </div>

                <div>
                    <span>Capacidad por hoja</span>
                    <strong>${capacidad}</strong>
                </div>

                <div>
                    <span>Columnas</span>
                    <strong>${p.columnas}</strong>
                </div>

                <div>
                    <span>Filas</span>
                    <strong>${p.filas}</strong>
                </div>

                <div>
                    <span>Tamaño del escudo</span>
                    <strong>${p.tamano_logo} mm</strong>
                </div>

                <div>
                    <span>Fuente principal</span>
                    <strong>${p.fuente_principal} pt</strong>
                </div>

            </div>

            <div class="plantilla-predeterminada">
                ${
                    p.predeterminada
                        ? "★ Plantilla predeterminada"
                        : "Plantilla personalizada"
                }
            </div>

            <div class="plantilla-acciones">

                <a
                    class="btn-secundario"
                    style="text-decoration: none;"
                    href="/biblioteca/plantillas/${Number(p.id)}/editar"
                >
                    Editar
                </a>

                ${botonAccion(p.id, "duplicar", "Duplicar")}

                ${botonAccion(p.id, "preview", "Vista previa")}

                ${botonAccion(
                    p.id,
                    "predeterminada",
                    "Predeterminada",
                    p.predeterminada || !p.activa
                )}

                ${botonAccion(
                    p.id,
                    p.activa ? "desactivar" : "activar",
                    p.activa ? "Desactivar" : "Activar",
                    p.predeterminada
                )}

                ${botonAccion(
                    p.id,
                    "eliminar",
                    "Eliminar",
                    p.predeterminada,
                    "btn-peligro"
                )}

            </div>

        </article>
    `;
}

function mostrarPlantillas() {
    const tipo = filtroTipo.value;
    const estado = filtroEstado.value;
    const texto = buscador.value.trim().toLowerCase();

    const resultados = plantillas.filter(p => {
        if (tipo && p.tipo !== tipo) {
            return false;
        }

        if (estado === "activas" && !p.activa) {
            return false;
        }

        if (estado === "inactivas" && p.activa) {
            return false;
        }

        return p.nombre.toLowerCase().includes(texto);
    });

    lista.innerHTML = resultados.map(tarjetaPlantilla).join("");

    mensaje.className = "muted";

    mensaje.textContent = resultados.length
        ? `${resultados.length} plantilla(s) encontrada(s)`
        : "No se encontraron plantillas.";
}

async function cargarPlantillas() {
    const respuesta = await solicitar(API);

    plantillas = await respuesta.json();

    actualizarResumen();
    mostrarPlantillas();
}

async function duplicarPlantilla(p) {
    const nombre = window.prompt(
        "Nombre de la nueva plantilla:",
        `${p.nombre} - Copia`
    );

    if (nombre === null) {
        return null;
    }

    const nuevoNombre = nombre.trim();

    if (!nuevoNombre || nuevoNombre.length > 100) {
        throw new Error(
            "Introduce un nombre válido de hasta 100 caracteres."
        );
    }

    const respuesta = await solicitar(
        `${API}/${p.id}/duplicar`,
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                nombre: nuevoNombre
            })
        }
    );

    const resultado = await respuesta.json();

    window.location.href =
        `/biblioteca/plantillas/${resultado.id}/editar`;

    return null;
}

async function establecerPredeterminada(p) {
    if (!p.activa || p.predeterminada) {
        return null;
    }

    const confirmado = window.confirm(
        `¿Establecer "${p.nombre}" como plantilla predeterminada?\n\n` +
        "Reemplazará la predeterminada actual de este tipo."
    );

    if (!confirmado) {
        return null;
    }

    await solicitar(
        `${API}/${p.id}/predeterminada`,
        { method: "POST" }
    );

    return "Plantilla predeterminada actualizada.";
}

async function cambiarEstado(p) {
    if (p.predeterminada) {
        throw new Error(
            "Primero establece otra plantilla como predeterminada."
        );
    }

    const accion = p.activa ? "desactivar" : "activar";

    if (!window.confirm(`¿Deseas ${accion} "${p.nombre}"?`)) {
        return null;
    }

    await solicitar(
        `${API}/${p.id}/${accion}`,
        { method: "POST" }
    );

    return p.activa
        ? "Plantilla desactivada correctamente."
        : "Plantilla activada correctamente.";
}

async function eliminarPlantilla(p) {
    if (p.predeterminada) {
        throw new Error(
            "No puedes eliminar una plantilla predeterminada."
        );
    }

    const confirmado = window.confirm(
        `¿Eliminar definitivamente "${p.nombre}"?\n\n` +
        "Esta operación no se puede deshacer."
    );

    if (!confirmado) {
        return null;
    }

    await solicitar(
        `${API}/${p.id}`,
        { method: "DELETE" }
    );

    return "Plantilla eliminada correctamente.";
}

async function vistaPrevia(p) {
    const colegio = window.prompt(
        "Selecciona el colegio:\n\n" +
        "CMV = Colegio Monteverde\n" +
        "CSF = Colegio Santa Fe",
        "CMV"
    );

    if (colegio === null) {
        return null;
    }

    const codigo = colegio.trim().toUpperCase();

    if (!["CMV", "CSF"].includes(codigo)) {
        throw new Error("Selecciona CMV o CSF.");
    }

    const modo = window.confirm(
        "¿Generar una hoja completa?\n\n" +
        "Aceptar: hoja completa.\n" +
        "Cancelar: etiqueta individual."
    ) ? "hoja" : "individual";

    const ventana = window.open("about:blank", "_blank");

    if (!ventana) {
        throw new Error(
            "Permite las ventanas emergentes del navegador."
        );
    }

    ventana.opener = null;
    ventana.document.body.textContent = "Generando PDF...";

    try {
        const { id, ...configuracion } = p;

        const respuesta = await solicitar(
            `${API}/vista-previa/pdf`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    configuracion,
                    colegio: codigo,
                    modo
                })
            }
        );

        const archivo = await respuesta.blob();
        const url = URL.createObjectURL(archivo);

        if (ventana.closed) {
            URL.revokeObjectURL(url);
            return null;
        }

        ventana.location.href = url;

        const liberar = setInterval(() => {
            if (ventana.closed) {
                URL.revokeObjectURL(url);
                clearInterval(liberar);
            }
        }, 2000);

        return "Vista previa PDF generada correctamente.";

    } catch (error) {
        ventana.close();
        throw error;
    }
}

lista.addEventListener("click", async evento => {
    const boton = evento.target.closest("button[data-accion]");

    if (!boton || boton.disabled || ocupado) {
        return;
    }

    const id = Number(boton.dataset.id);
    const accion = boton.dataset.accion;
    const plantilla = plantillas.find(p => p.id === id);

    if (!plantilla) {
        return;
    }

    ocupado = true;
    mostrarPlantillas();

    let resultado = null;
    let errorOperacion = null;

    try {
        switch (accion) {

            case "duplicar":
                resultado = await duplicarPlantilla(plantilla);
                break;

            case "predeterminada":
                resultado = await establecerPredeterminada(plantilla);
                break;

            case "activar":
            case "desactivar":
                resultado = await cambiarEstado(plantilla);
                break;

            case "eliminar":
                resultado = await eliminarPlantilla(plantilla);
                break;

            case "preview":
                resultado = await vistaPrevia(plantilla);
                break;
        }

        if (resultado && accion !== "preview") {
            try {
                await cargarPlantillas();
            } catch {
                plantillas = [];
                actualizarResumen();
                errorOperacion =
                    "Operación realizada, pero no se pudo actualizar el listado. Recarga la página.";
            }
        }

    } catch (error) {
        errorOperacion = error.message;

    } finally {
        ocupado = false;
        mostrarPlantillas();

        if (errorOperacion) {
            notificar(errorOperacion, true);
        } else if (resultado) {
            notificar(resultado);
        }
    }
});

filtroTipo.addEventListener("change", mostrarPlantillas);
filtroEstado.addEventListener("change", mostrarPlantillas);
buscador.addEventListener("input", mostrarPlantillas);

cargarPlantillas().catch(error => {
    lista.innerHTML = "";
    notificar(error.message, true);
});
