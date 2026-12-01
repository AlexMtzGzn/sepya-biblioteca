
"use strict";

const panel = document.getElementById("impresion-panel");
const barcode = panel.dataset.barcode;

const tipo = document.getElementById("tipo-etiqueta");
const selector = document.getElementById("plantilla-etiqueta");
const posicion = document.getElementById("posicion-etiqueta");
const guias = document.getElementById("guias-etiqueta");
const generar = document.getElementById("generar-etiqueta");

const hoja = document.getElementById("hoja-etiquetas");
const informacion = document.getElementById("informacion-hoja");
const mensaje = document.getElementById("mensaje-impresion");

let plantillas = [];
let generando = false;

function notificar(texto, error = false) {
    mensaje.className = error
        ? "alert-error"
        : "status-success";

    mensaje.textContent = texto;
}

function plantillaSeleccionada() {
    return plantillas.find(
        p => p.id === Number(selector.value)
    );
}

function actualizarBoton() {
    generar.disabled =
        generando || !plantillaSeleccionada();
}

function dibujarHoja() {
    const p = plantillaSeleccionada();

    hoja.replaceChildren();

    if (!p) {
        informacion.textContent = "";
        return;
    }

    const capacidad = p.columnas * p.filas;

    const papel = {
        carta: [215.9, 279.4],
        a4: [210, 297],
        rollo: [p.ancho, p.alto]
    }[p.papel];

    const [ancho, alto] = papel;

    hoja.style.aspectRatio = `${ancho} / ${alto}`;

    for (let i = 0; i < capacidad; i++) {
        const columna = i % p.columnas;
        const fila = Math.floor(i / p.columnas);

        const x = p.margen_izquierdo
            + columna * (p.ancho + p.separacion_x);

        const y = p.margen_superior
            + fila * (p.alto + p.separacion_y);

        const boton = document.createElement("button");

        boton.type = "button";
        boton.className = "celda-etiqueta";
        boton.textContent = String(i + 1);

        boton.style.left = `${x / ancho * 100}%`;
        boton.style.top = `${y / alto * 100}%`;

        boton.style.width = `${p.ancho / ancho * 100}%`;
        boton.style.height = `${p.alto / alto * 100}%`;

        const seleccionada =
            Number(posicion.value) === i + 1;

        boton.classList.toggle(
            "seleccionada",
            seleccionada
        );

        boton.setAttribute(
            "aria-pressed",
            String(seleccionada)
        );

        boton.setAttribute(
            "aria-label",
            `Posición ${i + 1}`
        );

        boton.addEventListener("click", () => {
            posicion.value = String(i + 1);
            dibujarHoja();
        });

        hoja.appendChild(boton);
    }

    informacion.textContent =
        `${p.ancho} × ${p.alto} mm · ` +
        `${capacidad} etiquetas por hoja · ` +
        `Posición seleccionada: ${posicion.value}`;
}

function actualizarPosiciones() {
    const p = plantillaSeleccionada();

    posicion.replaceChildren();

    if (!p) {
        posicion.disabled = true;
        hoja.replaceChildren();
        informacion.textContent = "";
        actualizarBoton();
        return;
    }

    const capacidad = p.columnas * p.filas;

    for (let i = 1; i <= capacidad; i++) {
        posicion.add(
            new Option(`Posición ${i}`, String(i))
        );
    }

    posicion.disabled = false;
    posicion.value = "1";

    guias.checked = p.mostrar_guias;

    dibujarHoja();
    actualizarBoton();
}

function actualizarPlantillas() {
    const disponibles = plantillas.filter(
        p => p.activa && p.tipo === tipo.value
    );

    selector.replaceChildren();
    mensaje.textContent = "";

    if (!disponibles.length) {
        selector.add(
            new Option("No hay plantillas activas", "")
        );

        selector.disabled = true;

        actualizarPosiciones();

        notificar(
            "No hay plantillas activas para este tipo.",
            true
        );

        return;
    }

    for (const p of disponibles) {
        const nombre = p.predeterminada
            ? `${p.nombre} (Predeterminada)`
            : p.nombre;

        selector.add(
            new Option(nombre, String(p.id))
        );
    }

    const predeterminada = disponibles.find(
        p => p.predeterminada
    );

    if (predeterminada) {
        selector.value = String(predeterminada.id);
    }

    selector.disabled = false;

    actualizarPosiciones();
}

async function cargarPlantillas() {
    try {
        const respuesta = await fetch(
            "/api/v1/plantillas"
        );

        if (!respuesta.ok) {
            throw new Error(
                "No fue posible consultar las plantillas."
            );
        }

        plantillas = await respuesta.json();

        actualizarPlantillas();

    } catch (error) {
        notificar(error.message, true);
    }
}

async function generarPDF() {
    const p = plantillaSeleccionada();

    if (!p || generando) {
        return;
    }

    const parametros = new URLSearchParams({
        barcode: barcode,
        plantilla_id: String(p.id),
        posicion: posicion.value,
        guias: String(guias.checked)
    });

    const url =
        `/api/v1/etiquetas/${p.tipo}?${parametros}`;

    const ventana = window.open(
        "about:blank",
        "_blank"
    );

    if (!ventana) {
        notificar(
            "Permite las ventanas emergentes.",
            true
        );
        return;
    }

    ventana.opener = null;
    ventana.document.body.textContent =
        "Generando etiqueta del ejemplar...";

    generando = true;
    actualizarBoton();

    try {
        const respuesta = await fetch(url);

        if (!respuesta.ok) {
            const resultado = await respuesta.json()
                .catch(() => ({}));

            const detalle = resultado.detail;

            throw new Error(
                Array.isArray(detalle)
                    ? detalle.map(e => e.msg).join("; ")
                    : detalle || "No fue posible generar el PDF."
            );
        }

        const archivo = await respuesta.blob();
        const urlPDF = URL.createObjectURL(archivo);

        if (ventana.closed) {
            URL.revokeObjectURL(urlPDF);
            return;
        }

        ventana.location.href = urlPDF;

        const liberar = setInterval(() => {
            if (ventana.closed) {
                URL.revokeObjectURL(urlPDF);
                clearInterval(liberar);
            }
        }, 2000);

        notificar(
            "PDF del ejemplar generado correctamente."
        );

    } catch (error) {
        ventana.close();
        notificar(error.message, true);

    } finally {
        generando = false;
        actualizarBoton();
    }
}

tipo.addEventListener(
    "change",
    actualizarPlantillas
);

selector.addEventListener(
    "change",
    actualizarPosiciones
);

posicion.addEventListener(
    "change",
    dibujarHoja
);

generar.addEventListener(
    "click",
    generarPDF
);

cargarPlantillas();
