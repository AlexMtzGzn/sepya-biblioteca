"use strict";
const H = id => document.getElementById("h-"+id), API = "/api/v1/impresiones";
let offset=0, busy=false;
const fecha=v=>v?new Date(v).toLocaleString("es-MX",{timeZone:"America/Mexico_City"}):"—";
async function req(url, data){
 const r=await fetch(url,data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
 if(!r.ok){const e=await r.json().catch(()=>({}));throw Error(typeof e.detail==="string"?e.detail:`Error HTTP ${r.status}`);}
 return r.json();
}
function msg(s){H("mensaje").textContent=s;}
function button(s,fn){const b=document.createElement("button");b.type="button";b.textContent=s;b.onclick=fn;return b;}
async function action(r,a){
 if(busy)return;
 if(!confirm(a==="confirmar"?`¿Se imprimió físicamente ${r.folio}?`:`¿${a} ${r.folio}?`))return;
 const observaciones=prompt(a==="reimprimir"?"Motivo obligatorio":"Observaciones opcionales","");
 if(observaciones===null)return;
 busy=true;
 try{const n=await req(`${API}/${r.id}/${a}`,{observaciones});await load();msg(`Operación registrada: ${n.folio}`);}catch(e){msg(e.message);}finally{busy=false;}
}
async function detail(id){try{const r=await req(`${API}/${id}`),p=H("detalle");p.replaceChildren();p.hidden=false;
 const add=s=>{const el=document.createElement("p");el.textContent=s;p.append(el);};
 add(`${r.folio} | ${r.plantilla} | ${r.modalidad}`);
 for(const d of r.ejemplares)add([d.barcode,d.colegio,d.ubicacion,d.signatura].join(" | "));
 for(const e of r.eventos)add(`${fecha(e.fecha)} | ${e.accion} | ${e.observaciones||""}`);
 p.append(button("Cerrar",()=>p.hidden=true));p.scrollIntoView();}catch(e){msg(e.message);}}
async function load(){
 const q=new URLSearchParams({limite:51,desplazamiento:offset});
 for(const k of ["tipo","estado","colegio","barcode","desde","hasta"]){const v=H(k).value.trim();if(v)q.set(k,v);}
 const resumen=new URLSearchParams(q);resumen.delete("estado");resumen.delete("limite");resumen.delete("desplazamiento");
 const [rows,totales]=await Promise.all([req(`${API}?${q}`),req(`${API}/resumen?${resumen}`)]),body=H("lista");body.replaceChildren();
 for(const estado of ["generado","impreso","cancelado"])H("total-"+estado).textContent=totales[estado];
 for(const r of rows.slice(0,50)){
 const tr=document.createElement("tr");for(const v of [r.folio,fecha(r.creada_en),r.colegio,r.tipo,r.cantidad,r.hojas,r.estado]){const td=document.createElement("td");td.textContent=({dewey:"Dewey",barcode:"Código de barras",generado:"Generado",impreso:"Impreso",cancelado:"Cancelado"})[v]??v; if(["generado","impreso","cancelado"].includes(v))td.className="h-estado-"+v;tr.append(td);}
 const td=document.createElement("td");td.className="historial-acciones";
 td.append(button("Detalle",()=>detail(r.id)),button("PDF",()=>window.open(`${API}/${r.id}/pdf`,"_blank","noopener")));
 if(r.estado!=="cancelado")td.append(button("Reimprimir",()=>action(r,"reimprimir")));
 if(r.estado==="generado")td.append(button("Confirmar",()=>action(r,"confirmar")),button("Cancelar",()=>action(r,"cancelar")));
 tr.append(td);body.append(tr);}
 H("prev").disabled=offset===0;H("next").disabled=rows.length<=50;msg(rows.length?`Mostrando ${offset+1} a ${offset+Math.min(rows.length,50)}`:"Sin registros");
}
const refresh=()=>load().catch(e=>msg(e.message));
H("limpiar").onclick=()=>{for(const k of ["tipo","estado","colegio","barcode","desde","hasta"])H(k).value="";offset=0;refresh();};
H("buscar").onclick=()=>{offset=0;refresh();};H("prev").onclick=()=>{offset=Math.max(0,offset-50);refresh();};H("next").onclick=()=>{offset+=50;refresh();};refresh();
