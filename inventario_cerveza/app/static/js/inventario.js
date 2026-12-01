(() => {
  "use strict";

  const jsonHeaders = { "Content-Type": "application/json" };

  async function requestJson(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: { ...jsonHeaders, ...(options.headers || {}) },
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = payload.detail;
      const message = Array.isArray(detail)
        ? detail.map((error) => error.msg).join("\n")
        : detail || "No fue posible completar la operación.";
      throw new Error(message);
    }
    return payload;
  }

  function showError(error) {
    Swal.fire({
      icon: "error",
      title: "No se pudo completar",
      text: error.message || "Ocurrió un error inesperado.",
    });
  }

  function valueOrDefault(value, fallback) {
    return value === undefined || value === null ? fallback : value;
  }

  function escapeAttribute(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll('"', "&quot;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  }

  function buildOptions(items, selectedId, emptyLabel = "— Sin asignar —") {
    const emptyOpt = `<option value="">${emptyLabel}</option>`;
    const opts = items.map(
      (item) =>
        `<option value="${item.id}" ${Number(selectedId) === item.id ? "selected" : ""}>${escapeAttribute(item.nombre)}</option>`
    );
    return [emptyOpt, ...opts].join("");
  }

  // ==================== PRODUCTOS Y CATÁLOGOS ====================
  function productFields(product = {}, categorias = [], proveedores = []) {
    return `
      <div class="swal-form-grid">
        <label>Código
          <input id="swal-codigo" class="swal2-input" maxlength="50" value="${escapeAttribute(product.codigo)}" required>
        </label>
        <label>Nombre
          <input id="swal-nombre" class="swal2-input" maxlength="150" value="${escapeAttribute(product.nombre)}" required>
        </label>
        <label>Marca
          <input id="swal-marca" class="swal2-input" maxlength="100" value="${escapeAttribute(product.marca)}" required>
        </label>
        <label>Presentación
          <input id="swal-presentacion" class="swal2-input" maxlength="120" placeholder="Caja x 12 botellas" value="${escapeAttribute(product.presentacion)}" required>
        </label>
        <label>Categoría
          <select id="swal-categoria" class="swal2-select">${buildOptions(categorias, product.categoria_id)}</select>
        </label>
        <label>Proveedor
          <select id="swal-proveedor" class="swal2-select">${buildOptions(proveedores, product.proveedor_id)}</select>
        </label>
        <label>Precio por caja (Bs)
          <input id="swal-precio" class="swal2-input" type="number" min="0" step="0.01" value="${valueOrDefault(product.precio_caja, 0)}" required>
        </label>
        <label>Stock inicial (cajas)
          <input id="swal-stock" class="swal2-input" type="number" min="0" step="1" value="${valueOrDefault(product.stock_cajas, 0)}" required>
        </label>
        <label>Stock mínimo
          <input id="swal-minimo" class="swal2-input" type="number" min="0" step="1" value="${valueOrDefault(product.stock_minimo, 10)}" required>
        </label>
        <label>Envases vacíos en bodega
          <input id="swal-envases" class="swal2-input" type="number" min="0" step="1" value="${valueOrDefault(product.envases_retornables, 0)}" required>
        </label>
        <label class="full-width">Botellas retornables por caja
          <input id="swal-unidades-caja" class="swal2-input" type="number" min="0" step="1" value="${valueOrDefault(product.unidades_por_caja, 0)}" required>
          <small class="text-muted">Usa 0 para productos sin envase retornable (latas o barriles).</small>
        </label>
      </div>`;
  }

  function readProductForm() {
    const catVal = document.getElementById("swal-categoria").value;
    const provVal = document.getElementById("swal-proveedor").value;
    return {
      codigo: document.getElementById("swal-codigo").value.trim(),
      nombre: document.getElementById("swal-nombre").value.trim(),
      marca: document.getElementById("swal-marca").value.trim(),
      presentacion: document.getElementById("swal-presentacion").value.trim(),
      categoria_id: catVal ? Number(catVal) : null,
      proveedor_id: provVal ? Number(provVal) : null,
      precio_caja: Number(document.getElementById("swal-precio").value),
      stock_cajas: Number(document.getElementById("swal-stock").value),
      stock_minimo: Number(document.getElementById("swal-minimo").value),
      envases_retornables: Number(document.getElementById("swal-envases").value),
      unidades_por_caja: Number(document.getElementById("swal-unidades-caja").value),
    };
  }

  async function openProductForm(product = null) {
    const [categorias, proveedores] = await Promise.all([
      requestJson("/api/categorias"),
      requestJson("/api/proveedores"),
    ]);
    const result = await Swal.fire({
      title: product ? "Editar producto" : "Registrar producto",
      html: productFields(product || {}, categorias, proveedores),
      width: 740,
      focusConfirm: false,
      showCancelButton: true,
      confirmButtonText: product ? "Guardar cambios" : "Registrar producto",
      cancelButtonText: "Cancelar",
      preConfirm: () => {
        const values = readProductForm();
        if (!values.codigo || !values.nombre || !values.marca || !values.presentacion) {
          Swal.showValidationMessage("Completa código, nombre, marca y presentación.");
          return false;
        }
        return values;
      },
    });
    if (!result.isConfirmed) return;

    try {
      const url = product ? `/api/productos/${product.id}` : "/api/productos";
      const method = product ? "PUT" : "POST";
      await requestJson(url, { method, body: JSON.stringify(result.value) });
      await Swal.fire("Listo", "Producto guardado correctamente.", "success");
      window.location.reload();
    } catch (error) {
      showError(error);
    }
  }

  async function openCatalogsModal() {
    try {
      const [categorias, proveedores] = await Promise.all([
        requestJson("/api/categorias"),
        requestJson("/api/proveedores"),
      ]);
      const catList = categorias.map((c) => `<li>${escapeAttribute(c.nombre)}</li>`).join("");
      const provList = proveedores.map((p) => `<li>${escapeAttribute(p.nombre)}</li>`).join("");

      const choice = await Swal.fire({
        title: "Categorías y Proveedores",
        html: `
          <div class="text-left">
            <p><strong>Categorías actuales:</strong></p>
            <ul>${catList || "<li>Ninguna</li>"}</ul>
            <p><strong>Proveedores actuales:</strong></p>
            <ul>${provList || "<li>Ninguno</li>"}</ul>
            <hr>
            <label>¿Qué deseas agregar?</label>
            <select id="cat-tipo" class="swal2-select">
              <option value="categoria">Nueva Categoría</option>
              <option value="proveedor">Nuevo Proveedor</option>
            </select>
            <input id="cat-nombre" class="swal2-input" placeholder="Nombre" required>
            <input id="cat-extra" class="swal2-input" placeholder="Descripción (cat.) o Teléfono (prov.)">
          </div>`,
        showCancelButton: true,
        confirmButtonText: "Guardar",
        cancelButtonText: "Cerrar",
        preConfirm: () => {
          const tipo = document.getElementById("cat-tipo").value;
          const nombre = document.getElementById("cat-nombre").value.trim();
          const extra = document.getElementById("cat-extra").value.trim();
          if (!nombre) {
            Swal.showValidationMessage("Ingresa un nombre.");
            return false;
          }
          return { tipo, nombre, extra };
        },
      });
      if (!choice.isConfirmed) return;
      if (choice.value.tipo === "categoria") {
        await requestJson("/api/categorias", {
          method: "POST",
          body: JSON.stringify({ nombre: choice.value.nombre, descripcion: choice.value.extra || null }),
        });
      } else {
        await requestJson("/api/proveedores", {
          method: "POST",
          body: JSON.stringify({ nombre: choice.value.nombre, telefono: choice.value.extra || null }),
        });
      }
      await Swal.fire("Listo", "Catálogo actualizado.", "success");
    } catch (error) {
      showError(error);
    }
  }

  // ==================== INGRESOS, VENTAS Y DEVOLUCIONES ====================
  async function openIngresoForm(selectedId = null) {
    try {
      const products = await requestJson("/api/productos");
      if (!products.length) {
        Swal.fire("Sin productos", "Primero registra al menos un producto.", "info");
        return;
      }
      const options = products
        .map(
          (p) =>
            `<option value="${p.id}" ${Number(selectedId) === p.id ? "selected" : ""}>${escapeAttribute(p.nombre)} (Stock: ${p.stock_cajas})</option>`
        )
        .join("");
      const result = await Swal.fire({
        title: "Registrar ingreso de stock",
        html: `
          <div class="swal-form-grid">
            <label class="full-width">Producto
              <select id="swal-ing-prod" class="swal2-select">${options}</select>
            </label>
            <label class="full-width">Cantidad de cajas
              <input id="swal-ing-cant" class="swal2-input" type="number" min="1" step="1" value="1">
            </label>
            <label class="full-width">Observación
              <input id="swal-ing-obs" class="swal2-input" placeholder="Ej: Reposición de fábrica">
            </label>
          </div>`,
        showCancelButton: true,
        confirmButtonText: "Registrar ingreso",
        cancelButtonText: "Cancelar",
        preConfirm: () => {
          const producto_id = Number(document.getElementById("swal-ing-prod").value);
          const cantidad_cajas = Number(document.getElementById("swal-ing-cant").value);
          const observacion = document.getElementById("swal-ing-obs").value.trim() || null;
          if (!Number.isInteger(cantidad_cajas) || cantidad_cajas <= 0) {
            Swal.showValidationMessage("Ingresa una cantidad válida de cajas.");
            return false;
          }
          return { producto_id, cantidad_cajas, observacion };
        },
      });
      if (!result.isConfirmed) return;
      await requestJson("/api/ingresos", { method: "POST", body: JSON.stringify(result.value) });
      await Swal.fire("Listo", "Ingreso registrado correctamente.", "success");
      window.location.reload();
    } catch (error) {
      showError(error);
    }
  }

  async function openVentaForm(selectedId = null) {
    try {
      const [products, clientes] = await Promise.all([
        requestJson("/api/productos"),
        requestJson("/api/clientes"),
      ]);
      if (!products.length) {
        Swal.fire("Sin productos", "Primero registra al menos un producto.", "info");
        return;
      }
      const prodOptions = products
        .map(
          (p) =>
            `<option value="${p.id}" data-precio="${p.precio_caja}" data-unidades="${p.unidades_por_caja}" ${Number(selectedId) === p.id ? "selected" : ""}>${escapeAttribute(p.nombre)} — ${p.precio_caja.toFixed(2)} Bs (Stock: ${p.stock_cajas})</option>`
        )
        .join("");
      const cliOptions = clientes
        .map(
          (c) =>
            `<option value="${c.id}">${escapeAttribute(c.nombre)} (${escapeAttribute(c.tipo_cliente)}) — Deuda: ${c.deuda_dinero_bs.toFixed(2)} Bs</option>`
        )
        .join("");

      const result = await Swal.fire({
        title: "Registrar venta",
        width: 680,
        html: `
          <div class="swal-form-grid">
            <label class="full-width">Producto
              <select id="swal-v-prod" class="swal2-select">${prodOptions}</select>
            </label>
            <label class="full-width">Cliente registrado
              <select id="swal-v-cli" class="swal2-select">
                <option value="">— Seleccionar cliente —</option>
                ${cliOptions}
              </select>
            </label>
            <label>Cantidad de cajas
              <input id="swal-v-cant" class="swal2-input" type="number" min="1" step="1" value="1">
            </label>
            <label>Total calculado (Bs)
              <input id="swal-v-total" class="swal2-input" type="text" readonly>
            </label>
            <label>Monto pagado ahora (Bs)
              <input id="swal-v-pagado" class="swal2-input" type="number" min="0" step="0.01" value="0">
              <small class="text-muted">Deja 0 para venta fiada/crédito, o el total para contado.</small>
            </label>
            <label>Envases devueltos en el acto
              <input id="swal-v-env" class="swal2-input" type="number" min="0" step="1" value="0">
            </label>
            <label class="full-width">Observación
              <input id="swal-v-obs" class="swal2-input" placeholder="Ej: Entrega en tienda">
            </label>
          </div>`,
        didOpen: () => {
          const prodEl = document.getElementById("swal-v-prod");
          const cantEl = document.getElementById("swal-v-cant");
          const totalEl = document.getElementById("swal-v-total");
          const pagadoEl = document.getElementById("swal-v-pagado");
          const updateTotals = () => {
            const opt = prodEl.options[prodEl.selectedIndex];
            const precio = Number(opt?.dataset?.precio || 0);
            const cant = Math.max(0, Number(cantEl.value || 0));
            const total = (precio * cant).toFixed(2);
            totalEl.value = `${total} Bs`;
            pagadoEl.value = total;
          };
          prodEl.addEventListener("change", updateTotals);
          cantEl.addEventListener("input", updateTotals);
          updateTotals();
        },
        showCancelButton: true,
        confirmButtonText: "Registrar venta",
        cancelButtonText: "Cancelar",
        preConfirm: () => {
          const producto_id = Number(document.getElementById("swal-v-prod").value);
          const cliVal = document.getElementById("swal-v-cli").value;
          const cantidad_cajas = Number(document.getElementById("swal-v-cant").value);
          const monto_pagado = Number(document.getElementById("swal-v-pagado").value);
          const envases_devueltos = Number(document.getElementById("swal-v-env").value);
          const observacion = document.getElementById("swal-v-obs").value.trim() || null;

          if (!cliVal) {
            Swal.showValidationMessage("Selecciona un cliente registrado.");
            return false;
          }
          if (!Number.isInteger(cantidad_cajas) || cantidad_cajas <= 0) {
            Swal.showValidationMessage("La cantidad de cajas debe ser mayor a 0.");
            return false;
          }
          return {
            producto_id,
            cliente_id: Number(cliVal),
            cantidad_cajas,
            monto_pagado,
            envases_devueltos,
            observacion,
          };
        },
      });
      if (!result.isConfirmed) return;
      await requestJson("/api/ventas", { method: "POST", body: JSON.stringify(result.value) });
      await Swal.fire("Listo", "Venta registrada correctamente.", "success");
      window.location.reload();
    } catch (error) {
      showError(error);
    }
  }

  async function openDevolucionForm(selectedProdId = null, prefillCliente = "", prefillMax = null) {
    try {
      const pendientes = await requestJson("/api/envases/pendientes");
      if (!pendientes.length) {
        Swal.fire("Sin pendientes", "No hay envases pendientes de devolución.", "info");
        return;
      }
      const options = pendientes
        .map((item) => {
          const isMatch =
            (selectedProdId && item.producto_id === Number(selectedProdId) && (!prefillCliente || item.cliente === prefillCliente));
          return `<option value="${item.producto_id}" data-cliente="${escapeAttribute(item.cliente)}" data-cliente-id="${item.cliente_id || ""}" data-max="${item.cantidad}" ${isMatch ? "selected" : ""}>${escapeAttribute(item.cliente)} — ${escapeAttribute(item.producto)} (Pendientes: ${item.cantidad})</option>`;
        })
        .join("");

      const result = await Swal.fire({
        title: "Registrar devolución de envases",
        html: `
          <div class="swal-form-grid">
            <label class="full-width">Cliente y producto pendiente
              <select id="swal-dev-item" class="swal2-select">${options}</select>
            </label>
            <label class="full-width">Cantidad de envases devueltos
              <input id="swal-dev-cant" class="swal2-input" type="number" min="1" step="1" value="${prefillMax || 1}">
            </label>
            <label class="full-width">Observación
              <input id="swal-dev-obs" class="swal2-input" placeholder="Ej: Cajas completas">
            </label>
          </div>`,
        showCancelButton: true,
        confirmButtonText: "Registrar devolución",
        cancelButtonText: "Cancelar",
        preConfirm: () => {
          const sel = document.getElementById("swal-dev-item");
          const opt = sel.options[sel.selectedIndex];
          const producto_id = Number(sel.value);
          const cliente = opt.dataset.cliente;
          const cliente_id = opt.dataset.clienteId ? Number(opt.dataset.clienteId) : null;
          const cantidad_envases = Number(document.getElementById("swal-dev-cant").value);
          const observacion = document.getElementById("swal-dev-obs").value.trim() || null;
          if (!Number.isInteger(cantidad_envases) || cantidad_envases <= 0) {
            Swal.showValidationMessage("Ingresa una cantidad válida.");
            return false;
          }
          return { producto_id, cliente_id, cliente, cantidad_envases, observacion };
        },
      });
      if (!result.isConfirmed) return;
      await requestJson("/api/devoluciones", { method: "POST", body: JSON.stringify(result.value) });
      await Swal.fire("Listo", "Devolución registrada correctamente.", "success");
      window.location.reload();
    } catch (error) {
      showError(error);
    }
  }

  // ==================== CLIENTES Y DEUDAS ====================
  async function openClienteForm(cliente = null) {
    const result = await Swal.fire({
      title: cliente ? "Editar cliente" : "Registrar nuevo cliente",
      width: 680,
      html: `
        <div class="swal-form-grid">
          <label>Código
            <input id="cli-codigo" class="swal2-input" value="${escapeAttribute(cliente?.codigo || "")}" placeholder="CLI-004" required>
          </label>
          <label>Nombre / Razón Social
            <input id="cli-nombre" class="swal2-input" value="${escapeAttribute(cliente?.nombre || "")}" required>
          </label>
          <label>CI / NIT
            <input id="cli-ci" class="swal2-input" value="${escapeAttribute(cliente?.ci_nit || "")}">
          </label>
          <label>Teléfono
            <input id="cli-tel" class="swal2-input" value="${escapeAttribute(cliente?.telefono || "")}">
          </label>
          <label>Tipo de cliente
            <select id="cli-tipo" class="swal2-select">
              ${["Tienda", "Licorería", "Bar", "Mayorista", "Particular"]
                .map((t) => `<option value="${t}" ${cliente?.tipo_cliente === t ? "selected" : ""}>${t}</option>`)
                .join("")}
            </select>
          </label>
          <label>Límite de crédito (Bs)
            <input id="cli-limite" class="swal2-input" type="number" min="0" step="0.01" value="${valueOrDefault(cliente?.limite_credito, 1000)}">
          </label>
          <label class="full-width">Dirección
            <input id="cli-dir" class="swal2-input" value="${escapeAttribute(cliente?.direccion || "")}">
          </label>
        </div>`,
      showCancelButton: true,
      confirmButtonText: cliente ? "Guardar cambios" : "Registrar cliente",
      cancelButtonText: "Cancelar",
      preConfirm: () => {
        const codigo = document.getElementById("cli-codigo").value.trim();
        const nombre = document.getElementById("cli-nombre").value.trim();
        if (!codigo || !nombre) {
          Swal.showValidationMessage("Código y nombre son obligatorios.");
          return false;
        }
        return {
          codigo,
          nombre,
          ci_nit: document.getElementById("cli-ci").value.trim() || null,
          telefono: document.getElementById("cli-tel").value.trim() || null,
          tipo_cliente: document.getElementById("cli-tipo").value,
          limite_credito: Number(document.getElementById("cli-limite").value || 0),
          direccion: document.getElementById("cli-dir").value.trim() || null,
          activo: true,
        };
      },
    });
    if (!result.isConfirmed) return;
    try {
      const url = cliente ? `/api/clientes/${cliente.id}` : "/api/clientes";
      const method = cliente ? "PUT" : "POST";
      await requestJson(url, { method, body: JSON.stringify(result.value) });
      await Swal.fire("Listo", "Cliente guardado correctamente.", "success");
      window.location.reload();
    } catch (error) {
      showError(error);
    }
  }

  async function openPagoDeudaModal(clienteId, nombre, deudaMax) {
    const result = await Swal.fire({
      title: `Cobrar deuda — ${nombre}`,
      html: `
        <div class="swal-form-grid">
          <p class="full-width text-left mb-1">Deuda pendiente actual: <strong>${Number(deudaMax).toFixed(2)} Bs</strong></p>
          <label>Monto a pagar (Bs)
            <input id="pago-monto" class="swal2-input" type="number" min="0.01" max="${deudaMax}" step="0.01" value="${Number(deudaMax).toFixed(2)}">
          </label>
          <label>Método de pago
            <select id="pago-metodo" class="swal2-select">
              <option value="Efectivo">Efectivo</option>
              <option value="QR">QR</option>
              <option value="Transferencia">Transferencia</option>
            </select>
          </label>
          <label class="full-width">Observación
            <input id="pago-obs" class="swal2-input" placeholder="Ej: Abono parcial / Cancelación total">
          </label>
        </div>`,
      showCancelButton: true,
      confirmButtonText: "Registrar pago",
      cancelButtonText: "Cancelar",
      preConfirm: () => {
        const monto_bs = Number(document.getElementById("pago-monto").value);
        const metodo_pago = document.getElementById("pago-metodo").value;
        const observacion = document.getElementById("pago-obs").value.trim() || null;
        if (!monto_bs || monto_bs <= 0) {
          Swal.showValidationMessage("Ingresa un monto válido mayor a 0.");
          return false;
        }
        return { cliente_id: Number(clienteId), monto_bs, metodo_pago, observacion };
      },
    });
    if (!result.isConfirmed) return;
    try {
      await requestJson("/api/pagos", { method: "POST", body: JSON.stringify(result.value) });
      await Swal.fire("Listo", "Pago registrado correctamente.", "success");
      window.location.reload();
    } catch (error) {
      showError(error);
    }
  }

  async function openEstadoCuentaModal(clienteId) {
    try {
      const data = await requestJson(`/api/clientes/${clienteId}/estado-cuenta`);
      const ventasRows = data.ventas
        .map(
          (v) =>
            `<tr>
              <td>${v.fecha}</td>
              <td>${escapeAttribute(v.producto)} (${v.cantidad_cajas}c)</td>
              <td>${v.total_bs.toFixed(2)} Bs</td>
              <td>${v.saldo_pendiente_bs.toFixed(2)} Bs</td>
              <td>${v.envases_pendientes}</td>
            </tr>`
        )
        .join("");
      await Swal.fire({
        title: `Estado de cuenta: ${data.cliente.nombre}`,
        width: 760,
        html: `
          <div class="text-left">
            <p>
              <strong>Deuda en dinero:</strong> <span class="badge badge-danger">${data.deuda_dinero_bs.toFixed(2)} Bs</span> &nbsp;|&nbsp;
              <strong>Envases pendientes:</strong> <span class="badge badge-warning">${data.deuda_envases}</span> &nbsp;|&nbsp;
              <strong>Límite crédito:</strong> ${data.cliente.limite_credito.toFixed(2)} Bs
            </p>
            <div style="max-height:260px;overflow:auto;">
              <table class="table table-sm table-bordered">
                <thead><tr><th>Fecha</th><th>Producto</th><th>Total</th><th>Saldo Bs</th><th>Envases pend.</th></tr></thead>
                <tbody>${ventasRows || '<tr><td colspan="5" class="text-center">Sin ventas registradas</td></tr>'}</tbody>
              </table>
            </div>
          </div>`,
      });
    } catch (error) {
      showError(error);
    }
  }

  // ==================== USUARIOS Y ROLES ====================
  async function openUsuarioForm(user = null) {
    try {
      const roles = await requestJson("/api/roles");
      const roleOpts = roles
        .map(
          (r) =>
            `<option value="${r.id}" ${user && user.rol_id === r.id ? "selected" : ""}>${escapeAttribute(r.nombre.toUpperCase())}</option>`
        )
        .join("");
      const result = await Swal.fire({
        title: user ? `Editar usuario: ${user.username}` : "Nuevo usuario",
        width: 640,
        html: `
          <div class="swal-form-grid">
            ${
              user
                ? ""
                : `<label>Usuario<input id="usr-username" class="swal2-input" minlength="3" required></label>`
            }
            <label>Nombre completo
              <input id="usr-nombre" class="swal2-input" value="${escapeAttribute(user?.nombre_completo || "")}" required>
            </label>
            <label>Correo electrónico
              <input id="usr-email" class="swal2-input" type="email" value="${escapeAttribute(user?.email || "")}" required>
            </label>
            <label>Rol
              <select id="usr-rol" class="swal2-select">${roleOpts}</select>
            </label>
            <label>Estado
              <select id="usr-activo" class="swal2-select">
                <option value="true" ${user?.activo !== false ? "selected" : ""}>Activo</option>
                <option value="false" ${user?.activo === false ? "selected" : ""}>Inactivo</option>
              </select>
            </label>
            <label class="full-width">${user ? "Nueva contraseña (opcional)" : "Contraseña"}
              <input id="usr-pass" class="swal2-input" type="password" placeholder="${user ? "Dejar vacío para mantener" : "Mínimo 4 caracteres"}">
            </label>
          </div>`,
        showCancelButton: true,
        confirmButtonText: user ? "Guardar cambios" : "Crear usuario",
        cancelButtonText: "Cancelar",
        preConfirm: () => {
          const nombre_completo = document.getElementById("usr-nombre").value.trim();
          const email = document.getElementById("usr-email").value.trim();
          const rol_id = Number(document.getElementById("usr-rol").value);
          const activo = document.getElementById("usr-activo").value === "true";
          const password = document.getElementById("usr-pass").value;
          if (!nombre_completo || !email) {
            Swal.showValidationMessage("Nombre completo y correo son obligatorios.");
            return false;
          }
          if (!user) {
            const username = document.getElementById("usr-username").value.trim();
            if (username.length < 3 || password.length < 4) {
              Swal.showValidationMessage("Usuario (mín 3) y contraseña (mín 4) son obligatorios.");
              return false;
            }
            return { username, nombre_completo, email, rol_id, activo, password };
          }
          return { nombre_completo, email, rol_id, activo, password: password || null };
        },
      });
      if (!result.isConfirmed) return;
      const url = user ? `/api/usuarios/${user.id}` : "/api/usuarios";
      const method = user ? "PUT" : "POST";
      await requestJson(url, { method, body: JSON.stringify(result.value) });
      await Swal.fire("Listo", "Usuario guardado correctamente.", "success");
      window.location.reload();
    } catch (error) {
      showError(error);
    }
  }

  // ==================== EVENT BINDINGS ====================
  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("btn-nuevo-producto")?.addEventListener("click", () => openProductForm());
    document.getElementById("btn-catalogos")?.addEventListener("click", () => openCatalogsModal());
    document.getElementById("btn-ingreso")?.addEventListener("click", () => openIngresoForm());
    document.getElementById("btn-venta")?.addEventListener("click", () => openVentaForm());
    document.getElementById("btn-devolucion")?.addEventListener("click", () => openDevolucionForm());
    document.getElementById("btn-devolucion-envases-page")?.addEventListener("click", () => openDevolucionForm());
    document.getElementById("btn-nuevo-cliente")?.addEventListener("click", () => openClienteForm());
    document.getElementById("btn-nuevo-usuario")?.addEventListener("click", () => openUsuarioForm());

    const attachFilter = (inputId, tableId) => {
      const input = document.getElementById(inputId);
      const table = document.getElementById(tableId);
      if (!input || !table) return;
      input.addEventListener("input", () => {
        const term = input.value.trim().toLowerCase();
        table.querySelectorAll("tbody tr").forEach((row) => {
          row.style.display = row.textContent.toLowerCase().includes(term) ? "" : "none";
        });
      });
    };
    attachFilter("filtro-productos", "tabla-productos");
    attachFilter("filtro-clientes", "tabla-clientes");

    document.getElementById("tabla-productos")?.addEventListener("click", async (event) => {
      const btn = event.target.closest("button[data-action]");
      if (!btn) return;
      const id = Number(btn.dataset.id);
      const action = btn.dataset.action;
      if (action === "ingreso") return openIngresoForm(id);
      if (action === "venta") return openVentaForm(id);
      if (action === "devolucion") return openDevolucionForm(id);
      if (action === "edit") {
        try {
          const prod = await requestJson(`/api/productos/${id}`);
          return openProductForm(prod);
        } catch (error) {
          return showError(error);
        }
      }
      if (action === "delete") {
        const confirm = await Swal.fire({
          title: "¿Eliminar producto?",
          text: "Esta acción no se puede deshacer.",
          icon: "warning",
          showCancelButton: true,
          confirmButtonText: "Sí, eliminar",
          cancelButtonText: "Cancelar",
        });
        if (!confirm.isConfirmed) return;
        try {
          await requestJson(`/api/productos/${id}`, { method: "DELETE" });
          window.location.reload();
        } catch (error) {
          showError(error);
        }
      }
    });

    document.getElementById("tabla-clientes")?.addEventListener("click", async (event) => {
      const btn = event.target.closest("button[data-client-action]");
      if (!btn) return;
      const id = Number(btn.dataset.id);
      const action = btn.dataset.clientAction;
      if (action === "estado") return openEstadoCuentaModal(id);
      if (action === "pagar") return openPagoDeudaModal(id, btn.dataset.nombre, btn.dataset.deuda);
      if (action === "edit") {
        try {
          const cliente = await requestJson(`/api/clientes/${id}`);
          return openClienteForm(cliente);
        } catch (error) {
          return showError(error);
        }
      }
      if (action === "delete") {
        const confirm = await Swal.fire({
          title: "¿Eliminar cliente?",
          icon: "warning",
          showCancelButton: true,
          confirmButtonText: "Sí, eliminar",
          cancelButtonText: "Cancelar",
        });
        if (!confirm.isConfirmed) return;
        try {
          await requestJson(`/api/clientes/${id}`, { method: "DELETE" });
          window.location.reload();
        } catch (error) {
          showError(error);
        }
      }
    });

    document.querySelectorAll("button[data-devolucion-rapida]").forEach((btn) => {
      btn.addEventListener("click", () => {
        openDevolucionForm(
          Number(btn.dataset.productoId),
          btn.dataset.cliente,
          Number(btn.dataset.pendientes)
        );
      });
    });

    document.getElementById("tabla-usuarios")?.addEventListener("click", async (event) => {
      const btn = event.target.closest("button[data-user-action]");
      if (!btn) return;
      const id = Number(btn.dataset.id);
      const action = btn.dataset.userAction;
      if (action === "edit") {
        try {
          const user = await requestJson(`/api/usuarios/${id}`);
          return openUsuarioForm(user);
        } catch (error) {
          return showError(error);
        }
      }
      if (action === "delete") {
        const confirm = await Swal.fire({
          title: "¿Eliminar usuario?",
          icon: "warning",
          showCancelButton: true,
          confirmButtonText: "Sí, eliminar",
          cancelButtonText: "Cancelar",
        });
        if (!confirm.isConfirmed) return;
        try {
          await requestJson(`/api/usuarios/${id}`, { method: "DELETE" });
          window.location.reload();
        } catch (error) {
          showError(error);
        }
      }
    });
  });
})();
