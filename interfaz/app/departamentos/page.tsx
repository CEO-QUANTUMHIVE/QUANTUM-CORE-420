"use client";

import { useEffect, useState } from "react";
import { Navegacion } from "../Navegacion";

type Departamento = {
  departamento_id: string;
  codigo: string;
  nombre: string;
  estado: string;
  ceo_agente_id: string | null;
  conexion_estado: string | null;
};

type RepositorioGitHub = {
  id: number;
  nombre_completo: string;
  url: string;
  rama_principal: string;
  privado: boolean;
};

export default function PaginaDepartamentos() {
  const [departamentos, setDepartamentos] = useState<Departamento[]>([]);
  const [repositorios, setRepositorios] = useState<RepositorioGitHub[]>([]);
  const [nombre, setNombre] = useState("");
  const [repositorio, setRepositorio] = useState("");
  const [prefijo, setPrefijo] = useState("quantumcore/");
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState("");

  function cargar() {
    fetch("/v1/departamentos")
      .then((r) => r.json())
      .then((d) => setDepartamentos(d.departamentos ?? []))
      .catch(() => setError("No pude leer los departamentos."));
  }

  useEffect(() => {
    cargar();
    fetch("/v1/repositorios-github")
      .then((r) => r.json())
      .then((d) => {
        if (d.error) setError(`GitHub: ${d.error}`);
        else setRepositorios(d.repositorios ?? []);
      })
      .catch(() => setError("No pude leer los repositorios de GitHub."));
  }, []);

  const codigo = nombre
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");

  async function conectar() {
    const elegido = repositorios.find((r) => r.nombre_completo === repositorio);
    if (!nombre.trim() || !elegido) {
      setError("Poné un nombre y elegí un repositorio.");
      return;
    }
    setGuardando(true);
    setError("");
    setAviso("");
    try {
      const respuesta = await fetch("/v1/departamentos", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          codigo,
          nombre: nombre.trim(),
          descripcion: "",
          repositorio_url: elegido.url,
          repositorio_identificador: elegido.nombre_completo,
          prefijo_rama: prefijo.trim(),
        }),
      });
      const datos = await respuesta.json();
      if (!respuesta.ok) throw new Error(datos.error ?? "error");
      setAviso(`Departamento "${nombre}" conectado a ${elegido.nombre_completo}.`);
      setNombre("");
      setRepositorio("");
      cargar();
    } catch (fallo) {
      setError(fallo instanceof Error ? fallo.message : "No se pudo conectar.");
    } finally {
      setGuardando(false);
    }
  }

  return (
    <div style={{ minHeight: "100vh" }}>
      <Navegacion actual="departamentos" />

      <div style={{ maxWidth: 880, margin: "0 auto", padding: "26px 24px 60px" }}>
        <h1 style={{ fontSize: 21, margin: "0 0 6px" }}>Departamentos</h1>
        <p style={{ color: "var(--suave)", margin: "0 0 26px", lineHeight: 1.6 }}>
          Cada departamento tiene su repositorio, su CEO y su conexión. Dominus delega acá,
          nunca directamente a un subagente.
        </p>

        <div style={tarjeta}>
          <h2 style={{ fontSize: 15, margin: "0 0 16px" }}>Conectar uno nuevo</h2>

          <div style={{ display: "grid", gap: 13 }}>
            <label style={etiqueta}>
              Nombre
              <input
                value={nombre}
                onChange={(e) => setNombre(e.target.value)}
                placeholder="Motor de Voz"
                style={campo}
              />
              {codigo && <span style={pista}>código: {codigo}</span>}
            </label>

            <label style={etiqueta}>
              Repositorio
              <select value={repositorio} onChange={(e) => setRepositorio(e.target.value)} style={campo}>
                <option value="">
                  {repositorios.length === 0 ? "— sin repositorios visibles —" : "elegí uno"}
                </option>
                {repositorios.map((r) => (
                  <option key={r.id} value={r.nombre_completo}>
                    {r.nombre_completo}{r.privado ? " (privado)" : ""}
                  </option>
                ))}
              </select>
              <span style={pista}>Salen de la GitHub App. Si falta alguno, instalá la App ahí.</span>
            </label>

            <label style={etiqueta}>
              Prefijo de rama autorizado
              <input value={prefijo} onChange={(e) => setPrefijo(e.target.value)} style={campo} />
              <span style={pista}>Sólo se puede escribir en ramas con este prefijo. Nunca en main.</span>
            </label>

            <button
              onClick={conectar}
              disabled={guardando || !nombre.trim() || !repositorio}
              style={{
                ...campo, background: "var(--violeta)", border: "none", cursor: "pointer",
                opacity: guardando || !nombre.trim() || !repositorio ? 0.45 : 1, marginTop: 4,
              }}
            >
              {guardando ? "Conectando…" : "Conectar departamento"}
            </button>
          </div>

          {error && <div style={{ ...mensaje, color: "var(--ambar)" }}>{error}</div>}
          {aviso && <div style={{ ...mensaje, color: "var(--verde)" }}>{aviso}</div>}
        </div>

        <h2 style={{ fontSize: 15, margin: "32px 0 14px" }}>Conectados</h2>

        {departamentos.length === 0 ? (
          <div style={{ ...tarjeta, color: "var(--suave)" }}>Todavía no hay ninguno.</div>
        ) : (
          <div style={{ display: "grid", gap: 10 }}>
            {departamentos.map((d) => (
              <div key={d.departamento_id} style={{ ...tarjeta, display: "flex", alignItems: "center", gap: 14 }}>
                <div style={{
                  width: 8, height: 8, borderRadius: 8, flexShrink: 0,
                  background: d.estado === "activo" && d.conexion_estado === "saludable"
                    ? "var(--verde)" : "var(--ambar)",
                }} />
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 600 }}>{d.nombre}</div>
                  <div style={{ color: "var(--suave)", fontSize: 12, marginTop: 3 }}>
                    {d.codigo} · {d.estado} · conexión {d.conexion_estado ?? "sin declarar"}
                    {d.ceo_agente_id ? " · CEO asignado" : " · sin CEO"}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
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
