"use client";

import { useState } from "react";

/**
 * Lo que ve alguien que llega al panel publicado sin haber entrado.
 *
 * Es cortesía, no seguridad: quien protege de verdad es `verificarPanel` en
 * el servidor, que rechaza toda ruta `/v1` sin la cookie. Saltear esta
 * pantalla no da acceso a nada.
 */
export function PantallaDeIngreso() {
  const [clave, setClave] = useState("");
  const [probando, setProbando] = useState(false);
  const [error, setError] = useState("");

  async function entrar() {
    if (!clave || probando) return;
    setProbando(true);
    setError("");
    try {
      const respuesta = await fetch("/v1/panel/entrar", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ clave }),
      });
      if (!respuesta.ok) {
        setError("Clave incorrecta.");
        return;
      }
      // La cookie la puso el servidor; recargar hace que el panel se arme ya
      // del lado de adentro.
      window.location.reload();
    } catch {
      setError("No se pudo verificar la clave.");
    } finally {
      setProbando(false);
    }
  }

  return (
    <div style={fondo}>
      <div style={caja}>
        <div style={{ fontSize: 34 }}>◆</div>
        <div style={{ fontSize: 19, fontWeight: 600, marginTop: 10 }}>QuantumCore</div>
        <div style={{ color: "var(--suave)", fontSize: 13, marginTop: 6, lineHeight: 1.6 }}>
          Centro operativo. Hace falta la clave para entrar.
        </div>

        <input
          type="password"
          value={clave}
          autoFocus
          onChange={(e) => setClave(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") entrar(); }}
          placeholder="Clave"
          style={campo}
        />

        <button onClick={entrar} disabled={probando || !clave} style={{
          ...boton, opacity: probando || !clave ? 0.45 : 1,
        }}>
          {probando ? "Verificando…" : "Entrar"}
        </button>

        {error && <div style={{ color: "#e8b967", fontSize: 13, marginTop: 12 }}>{error}</div>}
      </div>
    </div>
  );
}

const fondo: React.CSSProperties = {
  minHeight: "100vh", display: "flex", alignItems: "center",
  justifyContent: "center", padding: 24,
};

const caja: React.CSSProperties = {
  background: "var(--panel)", border: "1px solid var(--borde)", borderRadius: 18,
  padding: "34px 28px", width: "100%", maxWidth: 360, textAlign: "center",
};

const campo: React.CSSProperties = {
  width: "100%", background: "var(--panel-claro)", border: "1px solid var(--borde)",
  borderRadius: 11, padding: "13px 14px", color: "var(--texto)", outline: "none",
  margin: "22px 0 12px", fontSize: 16,
};

const boton: React.CSSProperties = {
  width: "100%", background: "var(--violeta)", border: "none", borderRadius: 11,
  padding: "13px 18px", color: "var(--texto)", cursor: "pointer", fontSize: 15,
};
