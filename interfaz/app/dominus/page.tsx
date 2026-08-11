"use client";

import { useEffect, useRef, useState } from "react";
import { Navegacion } from "../Navegacion";

type Turno = { rol: "usuario" | "asistente"; contenido: string; cerebro?: string; modelo?: string };
type Cerebro = {
  codigo: string;
  nombre: string;
  modelos: string[];
  notas: string;
  disponible: boolean;
  variable_clave: string;
};

export default function PaginaDominus() {
  const [cerebros, setCerebros] = useState<Cerebro[]>([]);
  const [cerebro, setCerebro] = useState("");
  const [modelo, setModelo] = useState("");
  const [turnos, setTurnos] = useState<Turno[]>([]);
  const [entrada, setEntrada] = useState("");
  const [pensando, setPensando] = useState(false);
  const [error, setError] = useState("");
  const final = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch("/v1/cerebros")
      .then((r) => r.json())
      .then((d) => {
        const lista: Cerebro[] = d.cerebros ?? [];
        setCerebros(lista);
        const primero = lista.find((c) => c.disponible);
        if (primero) {
          setCerebro(primero.codigo);
          setModelo(primero.modelos[0] ?? "");
        }
      })
      .catch(() => setError("No pude leer los cerebros disponibles."));
  }, []);

  useEffect(() => {
    final.current?.scrollIntoView({ behavior: "smooth" });
  }, [turnos, pensando]);

  const activo = cerebros.find((c) => c.codigo === cerebro);
  const disponibles = cerebros.filter((c) => c.disponible);

  async function enviar() {
    const texto = entrada.trim();
    if (!texto || pensando) return;

    const siguientes: Turno[] = [...turnos, { rol: "usuario", contenido: texto }];
    setTurnos(siguientes);
    setEntrada("");
    setPensando(true);
    setError("");

    try {
      const respuesta = await fetch("/v1/dominus/conversar", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          mensajes: siguientes.map((t) => ({ rol: t.rol, contenido: t.contenido })),
          cerebro: cerebro || null,
          modelo: modelo || null,
        }),
      });
      const datos = await respuesta.json();
      if (!respuesta.ok) throw new Error(datos.error ?? "error");

      setTurnos([
        ...siguientes,
        { rol: "asistente", contenido: datos.texto, cerebro: datos.proveedor, modelo: datos.modelo },
      ]);
      if (datos.alternativas_usadas?.length) {
        setError(`El cerebro elegido falló y se usó una alternativa: ${datos.alternativas_usadas[0]}`);
      }
    } catch (fallo) {
      setError(fallo instanceof Error ? fallo.message : "Falló la conversación.");
      setTurnos(siguientes);
    } finally {
      setPensando(false);
    }
  }

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <Navegacion actual="dominus" />

      <div style={{ flex: 1, display: "flex", flexDirection: "column", maxWidth: 880, width: "100%", margin: "0 auto", padding: "0 24px 24px" }}>
        <div style={{ display: "flex", gap: 12, alignItems: "center", padding: "18px 0", flexWrap: "wrap" }}>
          <span style={{ color: "var(--suave)", fontSize: 13 }}>Cerebro</span>
          <select
            value={cerebro}
            onChange={(e) => {
              setCerebro(e.target.value);
              const nuevo = cerebros.find((c) => c.codigo === e.target.value);
              setModelo(nuevo?.modelos[0] ?? "");
            }}
            style={selector}
          >
            {disponibles.length === 0 && <option value="">sin cerebros configurados</option>}
            {disponibles.map((c) => (
              <option key={c.codigo} value={c.codigo}>{c.nombre}</option>
            ))}
          </select>

          {activo && activo.modelos.length > 0 && (
            <select value={modelo} onChange={(e) => setModelo(e.target.value)} style={selector}>
              {activo.modelos.map((m) => <option key={m} value={m}>{m}</option>)}
            </select>
          )}

          {turnos.length > 0 && (
            <button onClick={() => { setTurnos([]); setError(""); }} style={{ ...boton, marginLeft: "auto" }}>
              Limpiar
            </button>
          )}
        </div>

        {disponibles.length === 0 && cerebros.length > 0 && (
          <div style={aviso}>
            Ningún cerebro tiene credencial. Poné al menos una en <code>.env.local</code>:{" "}
            {cerebros.map((c) => c.variable_clave).join(", ")}.
          </div>
        )}

        <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: 14, padding: "8px 0" }}>
          {turnos.length === 0 && (
            <div style={{ color: "var(--suave)", textAlign: "center", marginTop: 80, lineHeight: 1.7 }}>
              <div style={{ fontSize: 40, marginBottom: 12 }}>◆</div>
              Soy Dominus, el CEO general.<br />
              Contame qué necesitás y lo derivo al departamento que corresponda.
            </div>
          )}

          {turnos.map((turno, indice) => (
            <div key={indice} style={{ alignSelf: turno.rol === "usuario" ? "flex-end" : "flex-start", maxWidth: "82%" }}>
              <div style={{
                background: turno.rol === "usuario" ? "var(--violeta)" : "var(--panel)",
                border: turno.rol === "usuario" ? "none" : "1px solid var(--borde)",
                borderRadius: 14, padding: "11px 15px", whiteSpace: "pre-wrap", lineHeight: 1.6,
              }}>
                {turno.contenido}
              </div>
              {turno.cerebro && (
                <div style={{ color: "var(--suave)", fontSize: 11, marginTop: 5 }}>
                  {turno.cerebro} · {turno.modelo}
                </div>
              )}
            </div>
          ))}

          {pensando && <div style={{ color: "var(--suave)", fontSize: 13 }}>Dominus está pensando…</div>}
          <div ref={final} />
        </div>

        {error && <div style={{ ...aviso, borderColor: "rgba(232,185,103,.4)" }}>{error}</div>}

        <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
          <textarea
            value={entrada}
            onChange={(e) => setEntrada(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); enviar(); }
            }}
            placeholder="Escribí acá. Enter envía, Shift+Enter hace salto de línea."
            rows={2}
            style={{
              flex: 1, background: "var(--panel)", border: "1px solid var(--borde)",
              borderRadius: 12, padding: "12px 14px", color: "var(--texto)", resize: "none", outline: "none",
            }}
          />
          <button
            onClick={enviar}
            disabled={pensando || !entrada.trim() || disponibles.length === 0}
            style={{
              ...boton, background: "var(--violeta)", border: "none", padding: "0 22px",
              opacity: pensando || !entrada.trim() || disponibles.length === 0 ? 0.45 : 1,
            }}
          >
            Enviar
          </button>
        </div>
      </div>
    </div>
  );
}

const selector: React.CSSProperties = {
  background: "var(--panel)", border: "1px solid var(--borde)", borderRadius: 9,
  padding: "7px 11px", color: "var(--texto)", outline: "none",
};

const boton: React.CSSProperties = {
  background: "var(--panel-claro)", border: "1px solid var(--borde)", borderRadius: 10,
  padding: "8px 14px", cursor: "pointer",
};

const aviso: React.CSSProperties = {
  background: "var(--panel)", border: "1px solid var(--borde)", borderRadius: 10,
  padding: "11px 14px", color: "var(--suave)", fontSize: 13, marginBottom: 10,
};
