
"use strict";

const obtener = id => document.getElementById(id);

const codigos = new Map();

let plantillas = [];
let ocupado = false;

const MAXIMO = 500;

const tipo = obtener("lote-tipo");
const selector = obtener("lote-plantilla");
const posicion = obtener("lote-posicion");
const guias = obtener("lote-guias");

function notificar(texto, error = false) {
    const mensaje = obtener("mensaje-lote");

    mensaje.className = error
        ? "alert-error"
        : "status-success";

    mensaje.textContent = texto;
}

async function solicitar(url, datos) {

    const opciones = datos === undefined
        ? {}
        : {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(datos)
        };

    const respuesta = await fetch(url, opciones);

    if (!respuesta.ok) {

        const resultado = await respuesta.json()
            .catch(() => ({}));

        throw new Error(
            Array.isArray(resultado.detail)
                ? resultado.detail.map(e => e.msg).join("; ")
                : resultado.detail || `Error HTTP ${respuesta.status}`
        );
    }

    return respuesta;
}

function agregarCodigos(valores) {

    if (ocupado) return;

    const nuevos = [...new Set(
        valores.map(v => v.trim()).filter(Boolean)
    )].filter(v => !codigos.has(v));

    if (nuevos.some(v => v.length > 128)) {
        notificar("Código demasiado largo.", true);
        return;
    }

    if (codigos.size + nuevos.length > MAXIMO) {

        notificar(
            `El máximo es de ${MAXIMO} ejemplares por lote.`,
            true
        );

        return;
    }

    for (const codigo of nuevos) {
        codigos.set(codigo, {
            estado: "pendiente"
        });
    }

    renderizar();

    notificar(`${nuevos.length} código(s) agregado(s).`);
}

function agregarIndividual() {

    const entrada = obtener("codigo-lote");

    agregarCodigos([entrada.value]);

    entrada.value = "";
    entrada.focus();
}

function agregarVarios() {

    const entrada = obtener("codigos-lote");

    agregarCodigos(
        entrada.value.split(/[,;\n\r]+/)
    );

    entrada.value = "";
}

function agregarRango() {

    const desde = obtener("rango-desde").value.trim();
    const hasta = obtener("rango-hasta").value.trim();

    if (!/^\d+$/.test(desde) || !/^\d+$/.test(hasta)) {

        notificar("Introduce un rango numérico válido.", true);
        return;
    }

    const inicio = Number(desde);
    const fin = Number(hasta);

    if (
        !Number.isSafeInteger(inicio) ||
        !Number.isSafeInteger(fin) ||
        inicio > fin ||
        fin - inicio + 1 > MAXIMO
    ) {

        notificar(
            "El rango debe contener entre 1 y 500 códigos.",
            true
        );

        return;
    }

    const conservarCeros =
        /^0\d/.test(desde) || /^0\d/.test(hasta);

    if (conservarCeros && desde.length !== hasta.length) {

        notificar(
            "Los extremos con ceros iniciales deben tener la misma longitud.",
            true
        );

        return;
    }

    const valores = Array.from(
        { length: fin - inicio + 1 },
        (_, i) => {

            const codigo = String(inicio + i);

            return conservarCeros
                ? codigo.padStart(desde.length, "0")
                : codigo;
        }
    );

    agregarCodigos(valores);
}

function plantillaSeleccionada() {

    return plantillas.find(
        p => p.id === Number(selector.value)
    );
}

function esImprimible(datos) {

    if (datos.estado !== "encontrado") {
        return false;
    }

    if (tipo.value === "dewey") {

        return Boolean(datos.signatura?.trim()) &&
            (
                !datos.clasificacion ||
                datos.clasificacion === "ddc"
            );
    }

    return true;
}

function actualizarResumen() {

    const valores = [...codigos.values()];

    const encontrados = valores.filter(
        v => v.estado === "encontrado"
    ).length;

    const inexistentes = valores.filter(
        v => v.estado === "inexistente"
    ).length;

    const pendientes = valores.filter(
        v => v.estado === "pendiente"
    ).length;

    const imprimibles = valores.filter(
        esImprimible
    ).length;

    obtener("resumen-lote").textContent =
        `Total: ${codigos.size} | ` +
        `Encontrados: ${encontrados} | ` +
        `Inexistentes: ${inexistentes} | ` +
        `Pendientes: ${pendientes}`;

    const p = plantillaSeleccionada();

    const capacidad = p
        ? p.columnas * p.filas
        : 0;

    const inicio = Number(posicion.value || 1);

    const hojas = capacidad && imprimibles
        ? Math.ceil(
            (imprimibles + inicio - 1) / capacidad
        )
        : 0;

    obtener("lote-hojas").textContent =
        `Ejemplares imprimibles: ${imprimibles} | ` +
        `Hojas necesarias: ${hojas}`;

    obtener("generar-lote").disabled =
        ocupado ||
        !p ||
        !codigos.size ||
        imprimibles !== codigos.size;

    obtener("validar-lote").disabled =
        ocupado || !codigos.size;

    for (const id of [
        "agregar-codigo",
        "agregar-varios",
        "agregar-rango",
        "limpiar-lote"
    ]) {
        obtener(id).disabled = ocupado;
    }

    tipo.disabled = ocupado;
    selector.disabled = ocupado || !p;
    posicion.disabled = ocupado || !p;
    guias.disabled = ocupado;
    obtener("vista-lote").disabled = obtener("generar-lote").disabled;
    const dibujo = obtener("lote-distribucion");
    dibujo.replaceChildren();
    if (p) {
        dibujo.style.gridTemplateColumns = `repeat(${p.columnas}, minmax(0,1fr))`;
        for(let i=1;i<=capacidad;i++) {
            const b=document.createElement("button"); b.type="button"; b.textContent=i;
            b.style.aspectRatio=`${p.ancho}/${p.alto}`;
            b.style.background=i<inicio?"#ddd":i<inicio+imprimibles?"#bfdbfe":"white";
            b.style.color="#172b45"; b.style.border=i===inicio?"2px solid #24466b":"1px solid #aaa";
            b.disabled=ocupado; b.onclick=()=>{posicion.value=String(i);actualizarResumen();}; dibujo.append(b);
        }
    }
}

function renderizar() {

    const tabla = obtener("lista-lote");

    tabla.replaceChildren();

    for (const [codigo, datos] of codigos) {

        const fila = document.createElement("tr");

        let estado = {
            pendiente: "Pendiente",
            encontrado: "Encontrado",
            inexistente: "No encontrado"
        }[datos.estado];

        if (
            datos.estado === "encontrado" &&
            !esImprimible(datos)
        ) {
            estado = "No compatible con Dewey";
        }

        for (const valor of [
            codigo,
            datos.colegio || "—",
            datos.ubicacion || "—",
            datos.signatura || "—",
            estado + (datos.historial?.[tipo.value] ? ` · ${datos.historial[tipo.value].estado} (${datos.historial[tipo.value].folio})` : "")
        ]) {

            const celda = document.createElement("td");

            celda.textContent = valor;
            fila.appendChild(celda);
        }

        const acciones = document.createElement("td");
        const boton = document.createElement("button");

        boton.type = "button";
        boton.className = "btn-secundario";
        boton.textContent = "Quitar";
        boton.disabled = ocupado;

        boton.addEventListener("click", () => {
            if (ocupado) return;

            codigos.delete(codigo);
            renderizar();
        });

        acciones.appendChild(boton);
        fila.appendChild(acciones);
        tabla.appendChild(fila);
    }

    actualizarResumen();
}

async function validarLote() {

    if (ocupado || !codigos.size) return;

    ocupado = true;
    renderizar();

    notificar("Consultando ejemplares en Koha...");

    try {

        const respuesta = await solicitar(
            "/api/v1/etiquetas/lote/validar",
            {
                barcodes: [...codigos.keys()]
            }
        );

        const datos = await respuesta.json();
        const historial = await (await solicitar("/api/v1/etiquetas/lote/antecedentes", {barcodes:[...codigos.keys()]})).json();

        for (const item of datos.encontrados) {

            if (!codigos.has(item.barcode)) continue;

            codigos.set(item.barcode, {
                ...item,
                historial: historial[item.barcode] || {},
                estado: "encontrado"
            });
        }

        for (const codigo of datos.inexistentes) {

            codigos.set(codigo, {
                estado: "inexistente"
            });
        }

        notificar(
            `Validación terminada: ` +
            `${datos.total_encontrados} encontrados, ` +
            `${datos.total_inexistentes} inexistentes.`
        );

    } catch (error) {

        notificar(error.message, true);

    } finally {

        ocupado = false;
        renderizar();
    }
}

function actualizarPosiciones() {

    const p = plantillaSeleccionada();

    posicion.replaceChildren();

    if (p) {

        const capacidad = p.columnas * p.filas;

        for (let i = 1; i <= capacidad; i++) {

            posicion.add(
                new Option(
                    `Posición ${i}`,
                    String(i)
                )
            );
        }

        guias.checked = p.mostrar_guias;
    }

    actualizarResumen();
}

function actualizarPlantillas() {

    selector.replaceChildren();

    const disponibles = plantillas.filter(
        p => p.activa && p.tipo === tipo.value
    );

    for (const p of disponibles) {

        selector.add(
            new Option(
                p.nombre +
                (p.predeterminada ? " (Predeterminada)" : ""),
                String(p.id)
            )
        );
    }

    const predeterminada = disponibles.find(
        p => p.predeterminada
    );

    if (predeterminada) {
        selector.value = String(predeterminada.id);
    }

    actualizarPosiciones();
    renderizar();
}

async function cargarPlantillas() {

    try {

        const respuesta = await solicitar(
            "/api/v1/plantillas"
        );

        plantillas = await respuesta.json();

        actualizarPlantillas();

    } catch (error) {

        notificar(error.message, true);
    }
}

async function generarLote(previsualizar = false) {

    const p = plantillaSeleccionada();

    if (
        ocupado ||
        !p ||
        !codigos.size ||
        ![...codigos.values()].every(esImprimible)
    ) return;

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
        "Generando PDF del lote. Espera un momento...";

    ocupado = true;
    renderizar();

    notificar("Generando etiquetas...");

    try {

        const respuesta = await solicitar(
            previsualizar ? "/api/v1/etiquetas/lote/vista-previa" : "/api/v1/etiquetas/lote/pdf",
            {
                barcodes: [...codigos.keys()],
                tipo: tipo.value,
                plantilla_id: p.id,
                posicion: Number(posicion.value),
                guias: guias.checked
            }
        );

        const archivo = await respuesta.blob();
        const url = URL.createObjectURL(archivo);

        if (ventana.closed) {

            URL.revokeObjectURL(url);
            return;
        }

        ventana.location.href = url;

        const liberar = setInterval(() => {

            if (ventana.closed) {

                URL.revokeObjectURL(url);
                clearInterval(liberar);
            }

        }, 2000);

        notificar(
            "PDF del lote generado correctamente."
        );

    } catch (error) {

        ventana.close();
        notificar(error.message, true);

    } finally {

        ocupado = false;
        renderizar();
    }
}

obtener("agregar-codigo").addEventListener(
    "click", agregarIndividual
);

obtener("codigo-lote").addEventListener(
    "keydown", evento => {

        if (evento.key === "Enter") {

            evento.preventDefault();
            agregarIndividual();
        }
    }
);

obtener("agregar-varios").addEventListener(
    "click", agregarVarios
);

obtener("agregar-rango").addEventListener(
    "click", agregarRango
);

obtener("validar-lote").addEventListener(
    "click", validarLote
);

obtener("limpiar-lote").addEventListener(
    "click", () => {

        if (ocupado) return;

        if (window.confirm("¿Limpiar toda la lista?")) {

            codigos.clear();
            renderizar();
        }
    }
);

obtener("generar-lote").addEventListener(
    "click", () => generarLote(false)
);

tipo.addEventListener(
    "change", actualizarPlantillas
);

selector.addEventListener(
    "change", actualizarPosiciones
);

posicion.addEventListener(
    "change", actualizarResumen
);

let paginaBusqueda=1, buscando=false, filtrosBusqueda={};
async function buscarPagina(pagina) {
    if(buscando || ocupado || pagina<1) return;
    buscando=true;
    try {
        const q=new URLSearchParams({...filtrosBusqueda,pagina:String(pagina),limite:"50"});
        const items=await (await solicitar("/api/v1/etiquetas/lote/buscar?"+q)).json();
        if(!items.length && pagina>1){notificar("No hay más resultados");return;}
        paginaBusqueda=pagina;
        const panel=obtener("buscar-resultados");panel.replaceChildren();
        for(const item of items){
            if(!item.external_id) continue;
            const l=document.createElement("label"), c=document.createElement("input");
            c.type="checkbox";c.value=item.external_id;c.checked=true;
            l.style.display="block";l.append(c,document.createTextNode(` ${item.external_id} | ${item.collection_code||""} | ${item.location||""} | ${item.callnumber||""}`));panel.append(l);
        }
        obtener("buscar-pagina").textContent=`Página ${pagina}: ${items.length} resultados`;
        obtener("buscar-siguiente").disabled=items.length<50;
        obtener("buscar-anterior").disabled=pagina===1;
    } catch(e){notificar(e.message,true);} finally{buscando=false;}
}
obtener("buscar-lote").onclick=()=>{if(buscando||ocupado)return;filtrosBusqueda={colegio:obtener("buscar-colegio").value,ubicacion:obtener("buscar-ubicacion").value};buscarPagina(1);};
obtener("buscar-anterior").onclick=()=>buscarPagina(paginaBusqueda-1);
obtener("buscar-siguiente").onclick=()=>buscarPagina(paginaBusqueda+1);
obtener("buscar-agregar").onclick=()=>agregarCodigos([...obtener("buscar-resultados").querySelectorAll("input:checked")].map(c=>c.value));
obtener("vista-lote").onclick=()=>generarLote(true);
renderizar();
cargarPlantillas();


// UBICACIONES INSTITUCIONALES
function actualizarUbicacionesColegio() {
    const colegio = obtener("buscar-colegio");
    const ubicacion = obtener("buscar-ubicacion");
    const anterior = ubicacion.value;

    ubicacion.replaceChildren();

    if (colegio.value === "CSF") {
        ubicacion.add(new Option("High School (HS)", "HS"));
        ubicacion.value = "HS";
        ubicacion.disabled = true;
    } else {
        ubicacion.disabled = false;
        ubicacion.add(new Option("Todas", ""));
        ubicacion.add(new Option("Preescolar (PRE)", "PRE"));
        ubicacion.add(new Option("Elementary (ELE)", "ELE"));
        ubicacion.add(new Option("High School (HS)", "HS"));
        ubicacion.value = anterior;
    }
}

obtener("buscar-colegio").addEventListener(
    "change", actualizarUbicacionesColegio
);

actualizarUbicacionesColegio();
