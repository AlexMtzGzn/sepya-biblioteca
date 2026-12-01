"use strict";

const formulario = document.getElementById("form-plantilla");
const campos = document.getElementById("editor-campos");
const mensaje = document.getElementById("editor-mensaje");
const svg = document.getElementById("preview-svg");
const guardar = document.getElementById("guardar-plantilla");

const plantillaId = Number(formulario.dataset.id);

const esNueva = plantillaId === 0;

const API = esNueva
  ? "/api/v1/plantillas"
  : `/api/v1/plantillas/${plantillaId}`;

const obtener = (id) => document.getElementById(id);

let plantilla = null;

const camposTexto = ["nombre", "tipo", "papel"];

const camposNumericos = [
  "ancho",
  "alto",
  "columnas",
  "filas",
  "margen_superior",
  "margen_izquierdo",
  "separacion_x",
  "separacion_y",
  "tamano_logo",
  "fuente_principal",
  "fuente_secundaria",
  "altura_barcode",
  "ancho_barra",
];

const camposBooleanos = [
  "mostrar_logo",
  "mostrar_colegio",
  "mostrar_ubicacion",
  "mostrar_guias",
  "predeterminada",
  "activa",
];

function mostrarMensaje(texto, error = false) {
  mensaje.textContent = texto;

  mensaje.className = error ? "alert-error" : "status-success";
}

function cargarFormulario(datos) {
  for (const campo of [...camposTexto, ...camposNumericos]) {
    obtener(campo).value = datos[campo];
  }

  for (const campo of camposBooleanos) {
    obtener(campo).checked = datos[campo];
  }
}

function leerFormulario() {
  const datos = {};

  for (const campo of camposTexto) {
    datos[campo] = obtener(campo).value.trim();
  }

  for (const campo of camposNumericos) {
    datos[campo] = obtener(campo).valueAsNumber;
  }

  for (const campo of camposBooleanos) {
    datos[campo] = obtener(campo).checked;
  }

  return datos;
}

function dimensionesPapel(p) {
  if (p.papel === "carta") {
    return [215.9, 279.4];
  }

  if (p.papel === "a4") {
    return [210, 297];
  }

  return [p.ancho, p.alto];
}

function validarDistribucion(p) {
  if (!formulario.checkValidity()) {
    return "Revisa los valores del formulario.";
  }

  const [anchoPapel, altoPapel] = dimensionesPapel(p);

  const anchoOcupado =
    p.margen_izquierdo +
    p.columnas * p.ancho +
    (p.columnas - 1) * p.separacion_x;

  const altoOcupado =
    p.margen_superior + p.filas * p.alto + (p.filas - 1) * p.separacion_y;

  if (p.papel === "rollo") {
    if (p.columnas !== 1 || p.filas !== 1) {
      return "El rollo requiere una etiqueta por página.";
    }

    if (p.margen_superior || p.margen_izquierdo) {
      return "El rollo requiere márgenes en cero.";
    }
  }

  if (anchoOcupado > anchoPapel + 0.001) {
    return "Las etiquetas exceden el ancho del papel.";
  }

  if (altoOcupado > altoPapel + 0.001) {
    return "Las etiquetas exceden el alto del papel.";
  }

  if (p.mostrar_logo && p.tamano_logo > Math.min(p.ancho, p.alto)) {
    return "El escudo excede las dimensiones.";
  }

  if (p.tipo === "barcode" && p.altura_barcode >= p.alto) {
    return "La altura del código de barras es excesiva.";
  }

  if (p.predeterminada && !p.activa) {
    return "Una plantilla predeterminada debe estar activa.";
  }

  if (plantilla.predeterminada && (!p.activa || !p.predeterminada)) {
    return "Primero establece otra plantilla como predeterminada.";
  }

  return null;
}

function elementoSVG(tipo, atributos, texto = null) {
  const elemento = document.createElementNS("http://www.w3.org/2000/svg", tipo);

  for (const [clave, valor] of Object.entries(atributos)) {
    elemento.setAttribute(clave, valor);
  }

  if (texto !== null) {
    elemento.textContent = texto;
  }

  return elemento;
}

function dibujarTexto(grupo, texto, x, y, fuente) {
  grupo.appendChild(
    elementoSVG(
      "text",
      {
        x: x,
        y: y,
        "font-size": fuente,
        "text-anchor": "middle",
        "font-family": "Arial",
        fill: "#111111",
      },
      texto,
    ),
  );
}

function dibujarEtiqueta(p, x, y) {
  const grupo = elementoSVG("g", {
    transform: `translate(${x}, ${y})`,
  });

  grupo.appendChild(
    elementoSVG("rect", {
      width: p.ancho,
      height: p.alto,
      fill: "white",
      stroke: p.mostrar_guias ? "#999999" : "none",
      "stroke-width": 0.15,
    }),
  );

  const colegio = obtener("colegio-preview").value;

  const archivoLogo = colegio === "CMV" ? "monteverde.png" : "santafe.png";

  const nombreColegio =
    colegio === "CMV" ? "Colegio Monteverde" : "Colegio Santa Fe";

  const pt = 25.4 / 72;

  if (p.mostrar_logo) {
    const logo = p.tamano_logo;

    grupo.appendChild(
      elementoSVG("image", {
        href: `/static/img/logos/${archivoLogo}`,
        x: p.tipo === "dewey" ? (p.ancho - logo) / 2 : 2,
        y: 2,
        width: logo,
        height: logo,
        preserveAspectRatio: "xMidYMid meet",
      }),
    );
  }

  if (p.tipo === "dewey") {
    dibujarTexto(
      grupo,
      "516",
      p.ancho / 2,
      (p.alto * 19) / 35,
      p.fuente_principal * pt,
    );

    dibujarTexto(
      grupo,
      "EMB",
      p.ancho / 2,
      (p.alto * 25) / 35,
      p.fuente_secundaria * pt,
    );

    const datos = [];

    if (p.mostrar_colegio) {
      datos.push(colegio);
    }

    if (p.mostrar_ubicacion) {
      datos.push("HS");
    }

    dibujarTexto(
      grupo,
      datos.join(" - "),
      p.ancho / 2,
      (p.alto * 32) / 35,
      7 * pt,
    );
  } else {
    if (p.mostrar_colegio) {
      dibujarTexto(
        grupo,
        nombreColegio,
        p.mostrar_logo ? (p.ancho + p.tamano_logo + 2) / 2 : p.ancho / 2,
        (p.alto * 6) / 30,
        p.fuente_principal * pt,
      );
    }

    // Representación esquemática, no escaneable.

    const anchoDisponible = p.ancho * 0.7;

    const inicio = (p.ancho - anchoDisponible) / 2;

    const paso = anchoDisponible / 35;

    for (let i = 0; i < 35; i++) {
      grupo.appendChild(
        elementoSVG("rect", {
          x: inicio + i * paso,
          y: (p.alto * 23) / 30 - p.altura_barcode,
          width: Math.min(paso * 0.8, p.ancho_barra * (i % 3 === 0 ? 2 : 1)),
          height: p.altura_barcode,
          fill: "#111111",
        }),
      );
    }

    dibujarTexto(
      grupo,
      "1",
      p.ancho / 2,
      (p.alto * 26) / 30,
      p.fuente_principal * pt,
    );

    dibujarTexto(
      grupo,
      "Biblioteca Instituto SEPYA" + (p.mostrar_ubicacion ? " - HS" : ""),
      p.ancho / 2,
      (p.alto * 29) / 30,
      p.fuente_secundaria * pt,
    );
  }

  return grupo;
}

function actualizarPreview() {
  if (!plantilla) {
    return;
  }

  const p = leerFormulario();

  const error = validarDistribucion(p);

  const validacion = obtener("preview-validacion");

  guardar.disabled = Boolean(error);

  validacion.textContent = error || "La distribución cabe en el papel.";

  validacion.className = error ? "alert-error" : "status-success";

  svg.replaceChildren();

  if (error) {
    obtener("preview-capacidad").textContent = "—";
    obtener("preview-dimensiones").textContent = "—";

    return;
  }

  const [anchoPapel, altoPapel] = dimensionesPapel(p);

  svg.setAttribute("viewBox", `0 0 ${anchoPapel} ${altoPapel}`);

  svg.appendChild(
    elementoSVG("rect", {
      width: anchoPapel,
      height: altoPapel,
      fill: "white",
    }),
  );

  for (let fila = 0; fila < p.filas; fila++) {
    for (let columna = 0; columna < p.columnas; columna++) {
      const x = p.margen_izquierdo + columna * (p.ancho + p.separacion_x);

      const y = p.margen_superior + fila * (p.alto + p.separacion_y);

      svg.appendChild(dibujarEtiqueta(p, x, y));
    }
  }

  obtener("preview-capacidad").textContent =
    `${p.columnas * p.filas} etiquetas`;

  obtener("preview-dimensiones").textContent =
    `${anchoPapel} × ${altoPapel} mm`;
}

function configuracionInicial(tipo = "dewey") {
  const esDewey = tipo === "dewey";

  return {
    nombre: "",
    tipo: tipo,
    papel: "carta",

    ancho: esDewey ? 25 : 50,
    alto: esDewey ? 35 : 30,

    columnas: esDewey ? 7 : 4,
    filas: esDewey ? 6 : 8,

    margen_superior: esDewey ? 27.2 : 9.2,
    margen_izquierdo: esDewey ? 14.45 : 4.95,

    separacion_x: 2,
    separacion_y: 3,

    tamano_logo: 10,

    fuente_principal: esDewey ? 14 : 8,
    fuente_secundaria: esDewey ? 11 : 5.5,

    altura_barcode: 10,
    ancho_barra: 0.33,

    mostrar_logo: true,
    mostrar_colegio: true,
    mostrar_ubicacion: esDewey,
    mostrar_guias: true,

    predeterminada: false,
    activa: true,
  };
}

async function cargarPlantilla() {
  try {
    if (esNueva) {
      plantilla = configuracionInicial();

      cargarFormulario(plantilla);

      campos.disabled = false;

      obtener("tipo").disabled = false;

      mostrarMensaje("Configura los parámetros de la nueva plantilla.");

      actualizarPreview();

      return;
    }

    const respuesta = await fetch(API);

    if (!respuesta.ok) {
      throw new Error("No se encontró la plantilla.");
    }

    plantilla = await respuesta.json();

    cargarFormulario(plantilla);

    campos.disabled = false;

    obtener("tipo").disabled = true;

    mostrarMensaje("Configuración cargada correctamente.");

    actualizarPreview();
  } catch (error) {
    campos.disabled = true;

    mostrarMensaje(error.message, true);
  }
}

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();

  const datos = leerFormulario();

  const error = validarDistribucion(datos);

  if (error) {
    mostrarMensaje(error, true);
    return;
  }

  campos.disabled = true;

  try {
    const respuesta = await fetch(API, {
      method: esNueva ? "POST" : "PUT",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(datos),
    });

    const resultado = await respuesta.json();

    if (!respuesta.ok) {
      const detalle = resultado.detail;

      throw new Error(
        Array.isArray(detalle)
          ? detalle.map((e) => e.msg).join("; ")
          : detalle || "No fue posible guardar.",
      );
    }

    if (esNueva) {
      window.location.replace(`/biblioteca/plantillas/${resultado.id}/editar`);

      return;
    }

    plantilla = resultado;

    cargarFormulario(plantilla);

    mostrarMensaje("Cambios guardados correctamente.");
  } catch (error) {
    mostrarMensaje(error.message, true);
  } finally {
    campos.disabled = false;

    actualizarPreview();
  }
});

formulario.addEventListener("input", actualizarPreview);

obtener("colegio-preview").addEventListener("change", actualizarPreview);

obtener("papel").addEventListener("change", () => {
  if (obtener("papel").value === "rollo") {
    obtener("columnas").value = 1;
    obtener("filas").value = 1;

    obtener("margen_superior").value = 0;
    obtener("margen_izquierdo").value = 0;

    obtener("separacion_x").value = 0;
    obtener("separacion_y").value = 0;
  }

  actualizarPreview();
});

cargarPlantilla();

const botonPDFHoja = obtener("pdf-hoja");
const botonPDFIndividual = obtener("pdf-individual");
const mensajePDF = obtener("pdf-mensaje");

let generandoPDF = false;

function actualizarBotonesPDF() {
  const disponible =
    plantilla !== null &&
    !generandoPDF &&
    !campos.disabled &&
    !validarDistribucion(leerFormulario());

  botonPDFHoja.disabled = !disponible;
  botonPDFIndividual.disabled = !disponible;
}

async function generarVistaPDF(modo) {
  if (!plantilla || generandoPDF) {
    return;
  }

  const configuracion = leerFormulario();

  const error = validarDistribucion(configuracion);

  if (error) {
    mensajePDF.textContent = error;
    mensajePDF.className = "alert-error";

    return;
  }

  const ventana = window.open("about:blank", "_blank");

  if (!ventana) {
    mensajePDF.textContent = "Permite las ventanas emergentes del navegador.";

    mensajePDF.className = "alert-error";

    return;
  }

  ventana.opener = null;

  ventana.document.body.textContent = "Generando vista previa PDF...";

  generandoPDF = true;

  actualizarBotonesPDF();

  mensajePDF.className = "muted";
  mensajePDF.textContent = "Generando documento...";

  try {
    const respuesta = await fetch("/api/v1/plantillas/vista-previa/pdf", {
      method: "POST",

      headers: {
        "Content-Type": "application/json",
      },

      body: JSON.stringify({
        configuracion: configuracion,
        colegio: obtener("colegio-preview").value,
        modo: modo,
      }),
    });

    if (!respuesta.ok) {
      const resultado = await respuesta.json();

      const detalle = resultado.detail;

      throw new Error(
        Array.isArray(detalle)
          ? detalle.map((e) => e.msg).join("; ")
          : detalle || "Error al generar el PDF.",
      );
    }

    const archivo = await respuesta.blob();

    const url = URL.createObjectURL(archivo);

    if (!ventana.closed) {
      ventana.location.href = url;

      const liberar = setInterval(() => {
        if (ventana.closed) {
          URL.revokeObjectURL(url);

          clearInterval(liberar);
        }
      }, 2000);
    } else {
      URL.revokeObjectURL(url);
    }

    mensajePDF.className = "status-success";

    mensajePDF.textContent =
      "PDF generado correctamente. No se guardaron cambios.";
  } catch (error) {
    ventana.close();

    mensajePDF.className = "alert-error";

    mensajePDF.textContent = error.message;
  } finally {
    generandoPDF = false;

    actualizarBotonesPDF();
  }
}

botonPDFHoja.addEventListener("click", () => {
  generarVistaPDF("hoja");
});

botonPDFIndividual.addEventListener("click", () => {
  generarVistaPDF("individual");
});

formulario.addEventListener("input", actualizarBotonesPDF);

formulario.addEventListener("change", actualizarBotonesPDF);

const observadorPDF = new MutationObserver(actualizarBotonesPDF);

observadorPDF.observe(campos, {
  attributes: true,
  attributeFilter: ["disabled"],
});

actualizarBotonesPDF();
obtener("tipo").addEventListener("change", () => {
  if (!esNueva) {
    return;
  }

  const nombre = obtener("nombre").value;

  const tipo = obtener("tipo").value;

  plantilla = configuracionInicial(tipo);

  plantilla.nombre = nombre;

  cargarFormulario(plantilla);

  actualizarPreview();

  actualizarBotonesPDF();
});
