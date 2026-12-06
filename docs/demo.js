const clave = "demo-inventario-postgresql-s12";
const formulario = document.querySelector("#producto");
const rol = document.querySelector("#rol");
const buscar = document.querySelector("#buscar");
const filas = document.querySelector("#filas");
const vacio = document.querySelector("#vacio");
const estado = document.querySelector("#estado");
const titulo = document.querySelector("#titulo-form");
const cancelar = document.querySelector("#cancelar");
let codigoEditado = null;
let productos = cargar();

function avisar(texto) {
  estado.textContent = texto;
  estado.hidden = false;
}

function cargar() {
  try {
    const datos = localStorage.getItem(clave);
    if (datos) return JSON.parse(datos);
  } catch {
    avisar("No se pudieron leer los datos guardados.");
  }
  return [{ codigo: "CUA-001", nombre: "Cuaderno", stock: "3", precio: "1200.50" }];
}

function guardar(nuevaLista, mensaje) {
  try {
    localStorage.setItem(clave, JSON.stringify(nuevaLista));
  } catch {
    avisar("El navegador no pudo guardar el cambio.");
    return false;
  }
  productos = nuevaLista;
  mostrar();
  avisar(mensaje);
  return true;
}

function limpiarFormulario() {
  codigoEditado = null;
  formulario.reset();
  titulo.textContent = "Agregar producto";
  cancelar.hidden = true;
}

function editar(producto) {
  codigoEditado = producto.codigo;
  for (const [campo, valor] of Object.entries(producto)) formulario.elements[campo].value = valor;
  titulo.textContent = "Editar producto";
  cancelar.hidden = false;
  formulario.elements.nombre.focus();
}

function eliminar(producto) {
  if (rol.value === "admin" && window.confirm("¿Eliminar este producto?")) {
    if (guardar(productos.filter((p) => p.codigo !== producto.codigo), "Producto eliminado.") && codigoEditado === producto.codigo) {
      limpiarFormulario();
    }
  }
}

function boton(texto, clase, accion) {
  const elemento = document.createElement("button");
  elemento.type = "button";
  elemento.textContent = texto;
  elemento.className = clase;
  elemento.addEventListener("click", accion);
  return elemento;
}

function mostrar() {
  const filtro = buscar.value.trim().toLowerCase();
  filas.replaceChildren();
  for (const producto of productos) {
    if (![producto.codigo, producto.nombre].some((texto) => texto.toLowerCase().includes(filtro))) continue;
    const fila = filas.insertRow();
    for (const texto of [producto.codigo, producto.nombre, producto.stock, `$${producto.precio}`]) {
      fila.insertCell().textContent = texto;
    }
    const acciones = document.createElement("div");
    acciones.className = "acciones";
    acciones.append(boton("Editar", "secundario", () => editar(producto)));
    if (rol.value === "admin") acciones.append(boton("Eliminar", "peligro", () => eliminar(producto)));
    fila.insertCell().append(acciones);
  }
  vacio.hidden = filas.rows.length > 0;
}

formulario.addEventListener("submit", (evento) => {
  evento.preventDefault();
  const campos = new FormData(formulario);
  const producto = {
    codigo: campos.get("codigo").trim().toUpperCase(),
    nombre: campos.get("nombre").trim(),
    stock: campos.get("stock"),
    precio: campos.get("precio"),
  };
  if (!producto.codigo || !producto.nombre || !/^\d{1,10}$/.test(producto.stock) || !/^\d{1,10}(\.\d{1,2})?$/.test(producto.precio)) {
    avisar("Revisa el código, el nombre, el stock y el precio.");
    return;
  }
  if (productos.some((p) => p.codigo === producto.codigo && p.codigo !== codigoEditado)) {
    avisar("Ese código ya existe.");
    return;
  }
  const nuevaLista = codigoEditado
    ? productos.map((p) => p.codigo === codigoEditado ? producto : p)
    : [...productos, producto];
  if (guardar(nuevaLista, "Producto guardado.")) limpiarFormulario();
});

buscar.addEventListener("input", mostrar);
rol.addEventListener("change", mostrar);
cancelar.addEventListener("click", limpiarFormulario);
mostrar();
