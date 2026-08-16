"use client";

import { useEffect, useState } from "react";

type Proveedor = {
  proveedor_id: string;
  codigo: string;
  nombre: string;
  tipo: string;
  capacidades: string[];
  estado: string;
  departamento_id: string | null;
  departamento_nombre: string | null;
  notas: string;
};

type Departamento = { departamento_id: string; nombre: string };

type Cerebro = {
  codigo: string;
  nombre: string;
  modelos: string[];
  disponible: boolean;
  variable_clave: string;
};

const TIPOS: { valor: string; etiqueta: string }[] = [
  { valor: "ia", etiqueta: "IA / modelos" },
  { valor: "nube", etiqueta: "Nube" },
  { valor: "repositorio", etiqueta: "Repositorio" },
  { valor: "base_datos", etiqueta: "Base de datos" },
  { valor: "mensajeria", etiqueta: "Mensajería" },
  { valor: "otro", etiqueta: "Otro" },
];

const ETIQUETA_TIPO = Object.fromEntries(TIPOS.map((t) => [t.valor, t.etiqueta]));

/**
 * El inventario real de todo lo que Sergio tiene contratado: qué cuenta, con
 * qué correo, para qué sirve. No guarda claves — sólo qué existe, así Dominus
 * y el panel dejan de mostrar nombres inventados.
 *
 * Los cerebros con clave activa en el entorno se muestran aparte: ésos ya
 * están vivos y funcionando, no hace falta darlos de alta a mano.
 */
export function ProveedoresPanel() {
  const [proveedores, setProveedores] = useState<Proveedor[]>([]);
  const [departamentos, setDepartamentos] = useState<Departamento[]>([]);
  const [cerebros, setCerebros] = useState<Cerebro[]>([]);

  const [nombre, setNombre] = useState("");
  const [tipo, setTipo] = useState("nube");
  const [capacidades, setCapacidades] = useState("");
  const [departamentoId, setDepartamentoId] = useState("");
  const [notas, setNotas] = useState("");

  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState("");

  function cargar() {
    fetch("/v1/proveedores")
      .then((r) => r.json())
      .then((d) => setProveedores(d.proveedores ?? []))
      .catch(() => setError("No pude leer el inventario."));
  }

  useEffect(() => {
    cargar();
    fetch("/v1/departamentos")
      .then((r) => r.json())
      .then((d) => setDepartamentos(d.departamentos ?? []))
      .catch(() => {});
    fetch("/v1/cerebros")
      .then((r) => r.json())
      .then((d) => setCerebros(d.cerebros ?? []))
      .catch(() => {});
  }, []);

  const codigo = nombre
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");

  async function agregar() {
    if (!nombre.trim()) {
      setError("Poné un nombre.");
      return;
    }
    setGuardando(true);
    setError("");
    setAviso("");
    try {
      const respuesta = await fetch("/v1/proveedores", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          codigo,
          nombre: nombre.trim(),
          tipo,
          capacidades: capacidades.split(",").map((c) => c.trim()).filter(Boolean),
          departamento_id: departamentoId || null,
          notas: notas.trim(),
        }),
      });
      const datos = await respuesta.json();
      if (!respuesta.ok) throw new Error(datos.error ?? "error");
      setAviso(`«${nombre}» agregado al inventario.`);
      setNombre("");
      setCapacidades("");
      setNotas("");
      setDepartamentoId("");
      cargar();
    } catch (fallo) {
      setError(fallo instanceof Error ? fallo.message : "No se pudo agregar.");
    } finally {
      setGuardando(false);
    }
  }

  const agrupados = TIPOS.map((t) => ({
    ...t,
    items: proveedores.filter((p) => p.tipo === t.valor),
  })).filter((grupo) => grupo.items.length > 0);

  return (
    <div>
      <div style={tarjeta}>
        <h2 style={{ fontSize: 15, margin: "0 0 4px" }}>Cerebros vivos ahora mismo</h2>
        <p style={{ ...pista, margin: "0 0 14px" }}>
          Salen solos de las claves que ya están puestas en el entorno del panel. No hace falta cargarlos acá.
        </p>
        {cerebros.length === 0 ? (
          <div style={{ color: "var(--suave)" }}>Cargando…</div>
        ) : (
          <div style={{ display: "grid", gap: 8 }}>
            {cerebros.map((c) => (
              <div key={c.codigo} style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <div style={{
                  width: 8, height: 8, borderRadius: 8, flexShrink: 0,
                  background: c.disponible ? "var(--verde)" : "var(--ambar)",
                }} />
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 600 }}>{c.nombre}</div>
                  <div style={{ color: "var(--suave)", fontSize: 12 }}>
                    {c.disponible ? `${c.modelos.length} modelo(s) disponibles` : `falta ${c.variable_clave}`}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div style={{ ...tarjeta, marginTop: 20 }}>
        <h2 style={{ fontSize: 15, margin: "0 0 16px" }}>Agregar cuenta o suscripción</h2>

        <div style={{ display: "grid", gap: 13 }}>
          <label style={etiqueta}>
            Nombre
            <input
              value={nombre}
              onChange={(e) => setNombre(e.target.value)}
              placeholder="GCP · bubbly-stone-502214-u7"
              style={campo}
            />
            {codigo && <span style={pista}>código: {codigo}</span>}
          </label>

          <label style={etiqueta}>
            Tipo
            <select value={tipo} onChange={(e) => setTipo(e.target.value)} style={campo}>
              {TIPOS.map((t) => <option key={t.valor} value={t.valor}>{t.etiqueta}</option>)}
            </select>
          </label>

          <label style={etiqueta}>
            Departamento (opcional)
            <select value={departamentoId} onChange={(e) => setDepartamentoId(e.target.value)} style={campo}>
              <option value="">— disponible para todos —</option>
              {departamentos.map((d) => (
                <option key={d.departamento_id} value={d.departamento_id}>{d.nombre}</option>
              ))}
            </select>
          </label>

          <label style={etiqueta}>
            Qué hace, separado por comas
            <input
              value={capacidades}
              onChange={(e) => setCapacidades(e.target.value)}
              placeholder="cómputo, hosting, base de datos"
              style={campo}
            />
          </label>

          <label style={etiqueta}>
            Notas — correo, para qué la usás, lo que ayude a acordarte
            <textarea
              value={notas}
              onChange={(e) => setNotas(e.target.value)}
              rows={2}
              style={{ ...campo, resize: "vertical", fontFamily: "inherit" }}
            />
          </label>

          <button
            onClick={agregar}
            disabled={guardando || !nombre.trim()}
            style={{
              ...campo, background: "var(--violeta)", border: "none", cursor: "pointer",
              opacity: guardando || !nombre.trim() ? 0.45 : 1, marginTop: 4,
            }}
          >
            {guardando ? "Agregando…" : "Agregar al inventario"}
          </button>
        </div>

        {error && <div style={{ ...mensaje, color: "var(--ambar)" }}>{error}</div>}
        {aviso && <div style={{ ...mensaje, color: "var(--verde)" }}>{aviso}</div>}
      </div>

      <h2 style={{ fontSize: 15, margin: "32px 0 14px" }}>Inventario</h2>

      {agrupados.length === 0 ? (
        <div style={{ ...tarjeta, color: "var(--suave)" }}>
          Todavía no cargaste nada acá. Empezá por lo que más te esté complicando: las cuentas de nube.
        </div>
      ) : (
        <div style={{ display: "grid", gap: 20 }}>
          {agrupados.map((grupo) => (
            <div key={grupo.valor}>
              <div style={{ fontSize: 12, color: "var(--suave)", marginBottom: 8, textTransform: "uppercase", letterSpacing: 0.5 }}>
                {ETIQUETA_TIPO[grupo.valor]} · {grupo.items.length}
              </div>
              <div style={{ display: "grid", gap: 10 }}>
                {grupo.items.map((p) => (
                  <div key={p.proveedor_id} style={{ ...tarjeta, display: "flex", alignItems: "center", gap: 14 }}>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontWeight: 600 }}>{p.nombre}</div>
                      <div style={{ color: "var(--suave)", fontSize: 12, marginTop: 3 }}>
                        {p.departamento_nombre ? `sólo ${p.departamento_nombre}` : "disponible para todos"}
                        {p.capacidades.length > 0 ? ` · ${p.capacidades.join(", ")}` : ""}
                      </div>
                      {p.notas && <div style={{ color: "var(--suave)", fontSize: 12, marginTop: 3 }}>{p.notas}</div>}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

const tarjeta: React.CSSProperties = {
  background: "var(--panel)", border: "1px solid var(--borde)", borderRadius: 13, padding: 20,
};

const etiqueta: React.CSSProperties = {
  display: "grid", gap: 6, fontSize: 13, color: "var(--suave)",
};

const campo: React.CSSProperties = {
  background: "var(--panel-claro)", border: "1px solid var(--borde)", borderRadius: 9,
  padding: "10px 12px", color: "var(--texto)", outline: "none", width: "100%",
};

const pista: React.CSSProperties = { fontSize: 11, color: "var(--suave)" };

const mensaje: React.CSSProperties = { marginTop: 14, fontSize: 13, lineHeight: 1.5 };
