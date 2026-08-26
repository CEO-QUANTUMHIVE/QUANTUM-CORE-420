"use client";

import { useEffect, useRef, useState } from "react";

import {
  borrarConversacion,
  cargarConversacion,
  guardarTurno,
  type TurnoPersistido,
} from "@/lib/cliente/conversaciones";

type Propuesta = {
  departamento_codigo: string;
  departamento_nombre: string;
  titulo: string;
  descripcion: string;
  resultado_esperado: string;
  tipo_trabajo: "liviano" | "pesado" | "pruebas";
  tareas: Tarea[] | null;
};
type Tarea = {
  titulo: string;
  descripcion: string;
  resultado_esperado: string;
  tipo_trabajo: "liviano" | "pesado" | "pruebas";
};
type Delegado = { trabajo_id: string; rama: string; departamento_nombre: string };

/** Qué worker va a agarrarlo, dicho para alguien que no leyó el código. */
const QUIEN_LO_HACE = {
  liviano: "liviano · lo hace un modelo por API",
  pesado: "pesado · lo hace un agente con terminal",
  pruebas: "pruebas · lo hace un agente con terminal",
} as const;
type Turno = TurnoPersistido & {
  rol: "usuario" | "asistente";
  contenido: string;
  cerebro?: string;
  modelo?: string;
  propuesta?: Propuesta | null;
  delegado?: Delegado;
  descartada?: boolean;
};
type Cerebro = {
  codigo: string;
  nombre: string;
  modelos: string[];
  notas: string;
  disponible: boolean;
  variable_clave: string;
};

type Departamento = { departamento_id: string; codigo: string; nombre: string; estado: string };

type Props = {
  /** Un solo lugar arriba (Inicio) lee /v1/departamentos; acá sólo se muestra. */
  departamentos: Departamento[];
  departamento: string;
  onCambiarDepartamento: (codigo: string) => void;
};

export function DominusChat({ departamentos, departamento, onCambiarDepartamento }: Props) {
  const [cerebros, setCerebros] = useState<Cerebro[]>([]);
  const [cerebro, setCerebro] = useState("");
  const [modelo, setModelo] = useState("");
  const [turnos, setTurnos] = useState<Turno[]>([]);
  const [entrada, setEntrada] = useState("");
  const [pensando, setPensando] = useState(false);
  const [alcanceCargado, setAlcanceCargado] = useState<string | null>();
  const [limpiando, setLimpiando] = useState(false);
  const [delegando, setDelegando] = useState(-1);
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

  // El `departamento` que llega por props es un código; la conversación se
  // guarda por `departamento_id` (uuid), o null para «todos».
  const departamentoId = departamentos.find((d) => d.codigo === departamento)?.departamento_id ?? null;

  useEffect(() => {
    const controlador = new AbortController();
    cargarConversacion(departamentoId, controlador.signal)
      .then((guardados) => {
        setTurnos(guardados as Turno[]);
        setError("");
      })
      .catch((fallo) => {
        if (fallo instanceof DOMException && fallo.name === "AbortError") return;
        // Nunca reemplazar el historial visible por [] ante un 401/500.
        setError(fallo instanceof Error ? fallo.message : "No pude leer la conversación guardada.");
      })
      .finally(() => {
        if (!controlador.signal.aborted) setAlcanceCargado(departamentoId);
      });
    return () => controlador.abort();
  }, [departamentoId]);

  useEffect(() => {
    final.current?.scrollIntoView({ behavior: "smooth" });
  }, [turnos, pensando]);

  const activo = cerebros.find((c) => c.codigo === cerebro);
  const disponibles = cerebros.filter((c) => c.disponible);
  const cargando = alcanceCargado !== departamentoId;

  async function enviar() {
    const texto = entrada.trim();
    if (!texto || pensando) return;

    const turnoUsuario: Turno = { rol: "usuario", contenido: texto };
    const siguientes: Turno[] = [...turnos, turnoUsuario];
    setTurnos(siguientes);
    setEntrada("");
    setPensando(true);
    setError("");

    try {
      // El turno del usuario se confirma en Supabase antes de gastar tokens.
      const usuarioConfirmado = await guardarTurno(departamentoId, turnoUsuario);
      const conversacionConfirmada = usuarioConfirmado as Turno[];
      setTurnos(conversacionConfirmada);

      const respuesta = await fetch("/v1/dominus/conversar", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          mensajes: conversacionConfirmada.map((t) => ({ rol: t.rol, contenido: t.contenido })),
          cerebro: cerebro || null,
          modelo: modelo || null,
          departamento: departamento || null,
        }),
      });
      const datos = await respuesta.json();
      if (!respuesta.ok) throw new Error(datos.error ?? "error");

      const turnoAsistente: Turno = {
        rol: "asistente", contenido: datos.texto, cerebro: datos.proveedor,
        modelo: datos.modelo, propuesta: datos.propuesta ?? null,
      };
      const respuestaVisible = [...conversacionConfirmada, turnoAsistente];
      setTurnos(respuestaVisible);
      try {
        const todoConfirmado = await guardarTurno(departamentoId, turnoAsistente);
        setTurnos(todoConfirmado as Turno[]);
      } catch (falloGuardado) {
        setError(
          falloGuardado instanceof Error
            ? `${falloGuardado.message} La respuesta de Dominus sigue visible, pero aún no quedó guardada.`
            : "La respuesta de Dominus sigue visible, pero aún no quedó guardada.",
        );
        return;
      }
      if (datos.alternativas_usadas?.length) {
        setError(`El cerebro elegido falló y se usó una alternativa: ${datos.alternativas_usadas[0]}`);
      } else if (datos.aviso_propuesta) {
        setError(AVISOS[datos.aviso_propuesta] ?? `No pude leer la delegación: ${datos.aviso_propuesta}`);
      }
    } catch (fallo) {
      setError(fallo instanceof Error ? fallo.message : "Falló la conversación.");
    } finally {
      setPensando(false);
    }
  }

  /** Acá —y sólo acá— una conversación se vuelve trabajo real. */
  async function delegar(indice: number) {
    const propuesta = turnos[indice]?.propuesta;
    if (!propuesta || delegando >= 0) return;

    setDelegando(indice);
    setError("");
    try {
      const respuesta = await fetch("/v1/dominus/delegar", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          departamento_codigo: propuesta.departamento_codigo,
          titulo: propuesta.titulo,
          descripcion: propuesta.descripcion,
          resultado_esperado: propuesta.resultado_esperado,
          tipo_trabajo: propuesta.tipo_trabajo,
          tareas: propuesta.tareas,
        }),
      });
      const datos = await respuesta.json();
      if (!respuesta.ok) throw new Error(datos.error ?? "error");

      // Un plan devuelve una lista de tareas en vez de un trabajo suelto.
      const pasos = Array.isArray(datos.tareas) ? datos.tareas : null;
      setTurnos((previos) => previos.map((turno, i) => i === indice
        ? { ...turno, delegado: {
            trabajo_id: pasos ? `${pasos.length} trabajos` : datos.trabajo_id,
            rama: pasos
              ? pasos.map((paso: { rama: string }) => paso.rama).join(", ")
              : datos.rama,
            departamento_nombre: datos.departamento_nombre,
          } }
        : turno));
    } catch (fallo) {
      setError(fallo instanceof Error ? fallo.message : "No se pudo delegar.");
    } finally {
      setDelegando(-1);
    }
  }

  function descartar(indice: number) {
    setTurnos((previos) => previos.map((turno, i) =>
      i === indice ? { ...turno, descartada: true } : turno));
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "min(70vh, 640px)" }}>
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

          {departamentos.length > 0 && (
            <>
              <span style={{ color: "var(--suave)", fontSize: 13 }}>Hablamos de</span>
              <select
                value={departamento}
                onChange={(e) => onCambiarDepartamento(e.target.value)}
                style={selector}
                title="Dominus lee la memoria y los trabajos de este departamento"
              >
                <option value="">todos</option>
                {departamentos.map((d) => (
                  <option key={d.codigo} value={d.codigo}>{d.nombre}</option>
                ))}
              </select>
            </>
          )}

          {turnos.length > 0 && (
            <button
              onClick={async () => {
                if (limpiando) return;
                setLimpiando(true);
                setError("");
                try {
                  await borrarConversacion(departamentoId);
                  setTurnos([]);
                } catch (fallo) {
                  setError(fallo instanceof Error ? fallo.message : "No se pudo limpiar la conversación.");
                } finally {
                  setLimpiando(false);
                }
              }}
              disabled={limpiando}
              style={{ ...boton, marginLeft: "auto" }}
            >
              {limpiando ? "Limpiando…" : "Limpiar"}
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
          {cargando && turnos.length === 0 && (
            <div style={{ color: "var(--suave)", textAlign: "center", marginTop: 80 }}>
              Recuperando conversación…
            </div>
          )}
          {!cargando && turnos.length === 0 && (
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

              {turno.propuesta && !turno.descartada && (
                <div style={tarjeta}>
                  <div style={{ color: "var(--suave)", fontSize: 11, letterSpacing: ".08em" }}>
                    DELEGACIÓN PROPUESTA · {turno.propuesta.departamento_nombre.toUpperCase()}
                  </div>
                  <div style={{ color: "var(--suave)", fontSize: 12, marginTop: 4 }}>
                    {turno.propuesta.tareas
                      ? `plan de ${turno.propuesta.tareas.length} pasos · cada uno en su rama`
                      : QUIEN_LO_HACE[turno.propuesta.tipo_trabajo] ?? QUIEN_LO_HACE.liviano}
                  </div>
                  <div style={{ fontWeight: 600, marginTop: 8 }}>{turno.propuesta.titulo}</div>
                  {turno.propuesta.descripcion && (
                    <div style={{ color: "var(--suave)", fontSize: 13, marginTop: 6, whiteSpace: "pre-wrap" }}>
                      {turno.propuesta.descripcion}
                    </div>
                  )}
                  {turno.propuesta.tareas && (
                    <ol style={{ fontSize: 13, marginTop: 10, paddingLeft: 20, lineHeight: 1.7 }}>
                      {turno.propuesta.tareas.map((tarea, paso) => (
                        <li key={paso}>
                          {tarea.titulo}
                          <span style={{ color: "var(--suave)", fontSize: 12 }}>
                            {" — "}{QUIEN_LO_HACE[tarea.tipo_trabajo] ?? QUIEN_LO_HACE.liviano}
                          </span>
                        </li>
                      ))}
                    </ol>
                  )}
                  <div style={{ fontSize: 13, marginTop: 8 }}>
                    <span style={{ color: "var(--suave)" }}>Se da por hecho cuando: </span>
                    {turno.propuesta.resultado_esperado}
                  </div>

                  {turno.delegado ? (
                    <div style={{ fontSize: 13, marginTop: 12, lineHeight: 1.6 }}>
                      Delegado a {turno.delegado.departamento_nombre}. Lo toma su CEO
                      cuando esté corriendo.
                      <div style={{ color: "var(--suave)", fontSize: 12, marginTop: 4 }}>
                        trabajo {turno.delegado.trabajo_id} · rama {turno.delegado.rama}
                      </div>
                    </div>
                  ) : (
                    <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
                      <button
                        onClick={() => delegar(indice)}
                        disabled={delegando >= 0}
                        style={{ ...boton, background: "var(--violeta)", border: "none",
                                 opacity: delegando >= 0 ? 0.45 : 1 }}
                      >
                        {delegando === indice ? "Delegando…" : "Delegar"}
                      </button>
                      <button onClick={() => descartar(indice)} disabled={delegando >= 0} style={boton}>
                        Descartar
                      </button>
                    </div>
                  )}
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

const tarjeta: React.CSSProperties = {
  background: "var(--panel)", border: "1px solid var(--violeta)", borderRadius: 14,
  padding: "14px 16px", marginTop: 10,
};

// Dominus escribe la propuesta a mano, así que a veces sale mal. Se dice qué
// pasó en vez de tragárselo: el chat sigue, pero Sergio sabe que ese pedido
// no quedó delegado.
const AVISOS: Record<string, string> = {
  propuesta_ilegible: "Dominus intentó delegar pero el bloque no se entiende. Pedíselo de nuevo.",
  propuesta_incompleta: "Dominus propuso una delegación sin título o sin resultado esperado.",
  departamento_desconocido: "Dominus quiso delegar a un departamento que no está conectado.",
};

const aviso: React.CSSProperties = {
  background: "var(--panel)", border: "1px solid var(--borde)", borderRadius: 10,
  padding: "11px 14px", color: "var(--suave)", fontSize: 13, marginBottom: 10,
};
