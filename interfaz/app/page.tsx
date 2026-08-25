"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

import { DepartamentosPanel } from "./DepartamentosPanel";
import { DominusChat } from "./DominusChat";
import { ProveedoresPanel } from "./ProveedoresPanel";
import type { TrabajoDelPanel } from "./v1/trabajos/route";

type Area =
  | "Centro"
  | "Proyectos"
  | "Conversación"
  | "Trabajos"
  | "Memoria"
  | "Conexiones";

type EstadoDeTrabajo = "En curso" | "En espera" | "Completado" | "Fallido" | "Cancelado";

type Trabajo = {
  id: string;
  titulo: string;
  proyecto: string;
  estado: EstadoDeTrabajo;
  hora: string;
};

const estadosDeBase: Record<TrabajoDelPanel["estado"], EstadoDeTrabajo> = {
  pendiente: "En espera",
  reservado: "En curso",
  en_ejecucion: "En curso",
  en_revision: "En curso",
  esperando_aprobacion: "En espera",
  completado: "Completado",
  fallido: "Fallido",
  cancelado: "Cancelado",
  vencido: "Fallido",
};

function desdeLaBase(trabajo: TrabajoDelPanel): Trabajo {
  return {
    id: trabajo.id,
    titulo: trabajo.titulo,
    proyecto: trabajo.departamento_nombre,
    estado: estadosDeBase[trabajo.estado],
    hora: new Intl.DateTimeFormat("es-AR", { hour: "2-digit", minute: "2-digit", hour12: false }).format(
      new Date(trabajo.actualizado_en),
    ),
  };
}

type Departamento = {
  departamento_id: string;
  codigo: string;
  nombre: string;
  estado: string;
  ceo_agente_id: string | null;
  conexion_estado: string | null;
};

const areas: { nombre: Area; simbolo: string }[] = [
  { nombre: "Centro", simbolo: "⌂" },
  { nombre: "Proyectos", simbolo: "◇" },
  { nombre: "Conversación", simbolo: "◌" },
  { nombre: "Trabajos", simbolo: "✓" },
  { nombre: "Memoria", simbolo: "◎" },
  { nombre: "Conexiones", simbolo: "⌁" },
];

function tonoDeDepartamento(d: Departamento | undefined): "verde" | "ambar" {
  return d && d.estado === "activo" && d.conexion_estado === "saludable" ? "verde" : "ambar";
}

const memorias = [
  {
    titulo: "Arquitectura central simplificada",
    detalle: "QuantumCore conserva orquestación, memoria y enrutamiento. Los dominios viven afuera.",
    tiempo: "Hoy · Decisión",
  },
  {
    titulo: "Un grafo por proyecto",
    detalle: "Cada proyecto mantiene su propio grafo limpio y consultable mediante un adaptador.",
    tiempo: "Hoy · Arquitectura",
  },
  {
    titulo: "Supabase como plano de control",
    detalle: "Comparte identidad, catálogo, trabajos y eventos; no reemplaza las bases de cada dominio.",
    tiempo: "Hoy · Infraestructura",
  },
];

const trabajosIniciales: Trabajo[] = [];

function Estado({ valor }: { valor: EstadoDeTrabajo }) {
  return <span className={`estado estado-${valor.toLowerCase().replace(" ", "-")}`}>{valor}</span>;
}

export default function Inicio() {
  const [areaActiva, setAreaActiva] = useState<Area>("Centro");
  const [departamentos, setDepartamentos] = useState<Departamento[]>([]);
  const [departamentoActivo, setDepartamentoActivo] = useState("");
  const [entrada, setEntrada] = useState("");
  const [trabajos, setTrabajos] = useState(trabajosIniciales);
  const [menuAbierto, setMenuAbierto] = useState(false);
  const [conexionesActivas, setConexionesActivas] = useState<number | null>(null);

  useEffect(() => {
    fetch("/v1/proveedores")
      .then((r) => r.json())
      .then((d) => setConexionesActivas(Array.isArray(d.proveedores) ? d.proveedores.length : 0))
      .catch(() => setConexionesActivas(0));

    // Un solo lugar donde el panel aprende qué departamentos existen: el
    // selector de arriba y el de Dominus leen de acá, así nunca muestran
    // cosas distintas.
    fetch("/v1/departamentos")
      .then((r) => r.json())
      .then((d) => {
        const lista: Departamento[] = (d.departamentos ?? []).filter(
          (item: Departamento) => item.estado === "activo",
        );
        setDepartamentos(lista);
        setDepartamentoActivo((actual) => actual || lista[0]?.codigo || "");
      })
      .catch(() => undefined);

    // Los trabajos son los de verdad, no una muestra fija: el área Trabajos
    // y la métrica de la portada leen de la base.
    cargarTrabajos();
  }, []);

  function cargarTrabajos() {
    fetch("/v1/trabajos")
      .then((r) => r.json())
      .then((d) => setTrabajos(Array.isArray(d.trabajos) ? d.trabajos.map(desdeLaBase) : []))
      .catch(() => undefined);
  }

  const proyecto = useMemo(
    () => departamentos.find((item) => item.codigo === departamentoActivo) ?? departamentos[0],
    [departamentos, departamentoActivo],
  );

  function navegar(area: Area) {
    setAreaActiva(area);
    setMenuAbierto(false);
  }

  function crearTrabajo(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const titulo = entrada.trim();
    if (!titulo || !proyecto) return;

    // La orden rápida delega a un departamento real, como el botón de
    // aprobación que sale en el chat: el título dice qué dejar hecho.
    fetch("/v1/dominus/delegar", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        departamento_codigo: proyecto.codigo,
        titulo,
        resultado_esperado: titulo,
        descripcion: "",
      }),
    })
      .then((r) => (r.ok ? cargarTrabajos() : Promise.reject()))
      .then(() => setEntrada(""))
      .then(() => setAreaActiva("Trabajos"))
      .catch(() => undefined);
  }

  return (
    <main className="aplicacion">
      <aside className={`barra-lateral ${menuAbierto ? "barra-lateral-abierta" : ""}`}>
        <div className="marca">
          <span className="marca-simbolo" aria-hidden="true"><i /><i /><i /></span>
          <span><b>Quantum</b>Core</span>
        </div>

        <nav className="navegacion" aria-label="Áreas de QuantumCore">
          <p className="etiqueta-menu">Sistema</p>
          {areas.map((area) => (
            <button
              className={areaActiva === area.nombre ? "activo" : ""}
              key={area.nombre}
              onClick={() => navegar(area.nombre)}
              type="button"
            >
              <span className="icono-menu" aria-hidden="true">{area.simbolo}</span>
              {area.nombre}
              {area.nombre === "Trabajos" && <span className="contador-menu">{trabajos.length}</span>}
            </button>
          ))}
        </nav>

        <div className="estado-sistema">
          <div className="estado-sistema-cabecera">
            <span className="pulso" />
            <b>Modo demostración</b>
          </div>
          <p>Interfaz local sin servicios ni credenciales conectadas.</p>
        </div>

        <div className="perfil">
          <span className="avatar">SP</span>
          <span><b>Sergio</b><small>Propietario</small></span>
          <button type="button" aria-label="Opciones del perfil">•••</button>
        </div>
      </aside>

      {menuAbierto && <button className="velo" aria-label="Cerrar menú" onClick={() => setMenuAbierto(false)} />}

      <section className="contenido">
        <header className="barra-superior">
          <button className="boton-menu" type="button" onClick={() => setMenuAbierto(true)} aria-label="Abrir menú">☰</button>
          <div>
            <p className="ruta">QuantumCore <span>/</span> {areaActiva}</p>
            <h1>{areaActiva}</h1>
          </div>
          <div className="acciones-superiores">
            <label className="selector-proyecto">
              <span className={`punto-proyecto punto-${tonoDeDepartamento(proyecto)}`} />
              <span><small>Departamento activo</small><b>{proyecto?.nombre ?? "sin conectar"}</b></span>
              <select
                value={departamentoActivo}
                onChange={(evento) => setDepartamentoActivo(evento.target.value)}
                aria-label="Departamento activo"
                disabled={departamentos.length === 0}
              >
                {departamentos.length === 0 && <option value="">sin departamentos conectados</option>}
                {departamentos.map((item) => <option key={item.codigo} value={item.codigo}>{item.nombre}</option>)}
              </select>
            </label>
            <button className="boton-icono" type="button" aria-label="Notificaciones">○<span className="aviso" /></button>
          </div>
        </header>

        <div className="lienzo">
          {areaActiva === "Centro" && (
            <>
              <section className="bienvenida">
                <div>
                  <p className="sobretitulo"><span /> Centro operativo unificado</p>
                  <h2>Todos tus proyectos.<br /><em>Una sola memoria.</em></h2>
                  <p className="descripcion">Pedí, coordiná y seguí trabajo sin mezclar el conocimiento de cada proyecto.</p>
                </div>
                <div className="orbita" aria-hidden="true">
                  <span className="nucleo">Q</span>
                  <i className="orbita-uno" /><i className="orbita-dos" /><i className="orbita-tres" />
                </div>
              </section>

              <form className="orden-rapida" onSubmit={crearTrabajo}>
                <span className="orden-simbolo">↗</span>
                <label>
                  <span className="solo-lectores">Nueva instrucción</span>
                  <input
                    value={entrada}
                    onChange={(evento) => setEntrada(evento.target.value)}
                    placeholder={`¿Qué querés hacer en ${proyecto?.nombre ?? "tu departamento"}?`}
                    aria-label="Nueva instrucción"
                  />
                </label>
                <kbd>Enter</kbd>
                <button type="submit">Crear trabajo</button>
              </form>

              <div className="resumen-grid">
                <article className="tarjeta-metrica">
                  <div className="metrica-icono violeta">◇</div>
                  <div>
                    <small>Departamentos conectados</small>
                    <strong>{departamentos.length}</strong>
                    <p>
                      <span className="positivo">{departamentos.filter((d) => d.ceo_agente_id).length}</span>
                      {" "}con CEO asignado
                    </p>
                  </div>
                </article>
                <article className="tarjeta-metrica">
                  <div className="metrica-icono cian">✓</div>
                  <div>
                    <small>Trabajos abiertos</small>
                    <strong>{trabajos.filter((item) => item.estado !== "Completado").length}</strong>
                    <p>{trabajos.filter((item) => item.estado === "En curso").length} en curso · {trabajos.filter((item) => item.estado === "En espera").length} en espera</p>
                  </div>
                </article>
                <article className="tarjeta-metrica">
                  <div className="metrica-icono verde">◎</div>
                  <div><small>Memorias recientes</small><strong>3</strong><p>Decisiones y contexto estructurado</p></div>
                </article>
                <article className="tarjeta-metrica">
                  <div className="metrica-icono ambar">⌁</div>
                  <div>
                    <small>Cuentas en el inventario</small>
                    <strong>{conexionesActivas ?? "—"}</strong>
                    <p>{conexionesActivas ? "cargadas de verdad" : "todavía ninguna cargada"}</p>
                  </div>
                </article>
              </div>

              <div className="paneles-grid">
                <section className="panel panel-trabajos">
                  <CabeceraPanel titulo="Actividad reciente" enlace="Ver trabajos" alPulsar={() => navegar("Trabajos")} />
                  <div className="tabla-trabajos">
                    {trabajos.length === 0 && (
                      <p style={{ color: "var(--suave)", fontSize: 12, padding: 14 }}>
                        Todavía no hay trabajos. Pedí algo desde el centro.
                      </p>
                    )}
                    {trabajos.slice(0, 3).map((trabajo) => (
                      <div className="fila-trabajo" key={trabajo.id}>
                        <span className="indicador-trabajo" />
                        <span className="datos-trabajo"><b>{trabajo.titulo}</b><small>{trabajo.proyecto} · {trabajo.hora}</small></span>
                        <Estado valor={trabajo.estado} />
                      </div>
                    ))}
                  </div>
                </section>

                <section className="panel panel-memoria">
                  <CabeceraPanel titulo="Memoria compartida" enlace="Abrir memoria" alPulsar={() => navegar("Memoria")} />
                  {memorias.slice(0, 2).map((memoria) => (
                    <article className="memoria-breve" key={memoria.titulo}>
                      <span>◎</span><div><b>{memoria.titulo}</b><p>{memoria.detalle}</p><small>{memoria.tiempo}</small></div>
                    </article>
                  ))}
                </section>
              </div>
            </>
          )}

          {areaActiva === "Proyectos" && (
            <Seccion titulo="Proyectos aislados, coordinación central" bajada="QuantumCore conoce cómo consultar cada proyecto sin absorber su código ni sus datos de dominio.">
              {departamentos.length === 0 ? (
                <p style={{ color: "var(--suave)" }}>
                  Todavía no hay ningún departamento conectado. Andá a Conexiones para dar de alta el primero.
                </p>
              ) : (
                <div className="tarjetas-proyectos">
                  {departamentos.map((item) => {
                    const tono = tonoDeDepartamento(item);
                    return (
                      <article className="tarjeta-proyecto" key={item.codigo}>
                        <div className={`insignia-proyecto ${tono}`}>{item.nombre.slice(0, 2).toUpperCase()}</div>
                        <span className={`estado-proyecto estado-${tono}`}>
                          {item.conexion_estado ?? "sin conexión declarada"}
                        </span>
                        <h3>{item.nombre}</h3><p>{item.codigo}</p>
                        <dl>
                          <div><dt>CEO</dt><dd>{item.ceo_agente_id ? "Asignado" : "Sin asignar"}</dd></div>
                          <div><dt>Acceso</dt><dd>Adaptador</dd></div>
                        </dl>
                        <button type="button" onClick={() => { setDepartamentoActivo(item.codigo); navegar("Conversación"); }}>
                          Consultar departamento <span>→</span>
                        </button>
                      </article>
                    );
                  })}
                </div>
              )}
            </Seccion>
          )}

          <div hidden={areaActiva !== "Conversación"}>
            <Seccion titulo="Dominus" bajada="El CEO general. Elegí con qué cerebro razona; la conversación sale al proveedor de verdad.">
              <DominusChat
                departamentos={departamentos}
                departamento={departamentoActivo}
                onCambiarDepartamento={setDepartamentoActivo}
              />
            </Seccion>
          </div>

          {areaActiva === "Trabajos" && (
            <Seccion titulo="Trabajos orquestados" bajada="Cada pedido se convierte en un trabajo trazable. Desde acá se ve qué proyecto actúa, qué estado tiene y cuándo cambió.">
              <div className="lista-completa">
                <div className="cabecera-lista"><span>Trabajo</span><span>Proyecto</span><span>Estado</span><span>Hora</span></div>
                {trabajos.length === 0 && (
                  <p style={{ color: "var(--suave)", fontSize: 13, padding: 18 }}>
                    Todavía no hay trabajos. Pedí algo desde el centro o en la conversación con Dominus.
                  </p>
                )}
                {trabajos.map((trabajo) => (
                  <article key={trabajo.id}><span className="trabajo-titulo"><i />{trabajo.titulo}</span><span>{trabajo.proyecto}</span><Estado valor={trabajo.estado} /><time>{trabajo.hora}</time></article>
                ))}
              </div>
            </Seccion>
          )}

          {areaActiva === "Memoria" && (
            <Seccion titulo="Memoria unificada" bajada="Una capa común para decisiones, contexto y resultados. Cada registro conserva su proyecto de origen y sus permisos.">
              <div className="memoria-layout">
                <aside className="filtros-memoria"><b>Tipos de memoria</b><button className="seleccionado">Todas <span>3</span></button><button>Decisiones <span>1</span></button><button>Arquitectura <span>1</span></button><button>Infraestructura <span>1</span></button></aside>
                <div className="linea-memoria">
                  {memorias.map((memoria) => <article key={memoria.titulo}><span className="nodo-memoria" /><small>{memoria.tiempo}</small><h3>{memoria.titulo}</h3><p>{memoria.detalle}</p><footer><span>QuantumCore</span><button type="button">Ver detalle →</button></footer></article>)}
                </div>
              </div>
            </Seccion>
          )}

          {areaActiva === "Conexiones" && (
            <Seccion titulo="Departamentos y proveedores" bajada="Cada departamento tiene su repositorio, su CEO y su conexión. Dominus delega acá, nunca directamente a un subagente.">
              <DepartamentosPanel />
              <h2 style={{ fontSize: 15, margin: "36px 0 4px" }}>Cuentas, suscripciones y cerebros</h2>
              <p style={{ fontSize: 13, color: "var(--suave)", margin: "0 0 20px" }}>
                El inventario real de todo lo contratado. Dominus lo va a leer desde acá para saber qué cerebro le
                toca a cada agente; hoy sólo lo guarda y lo muestra.
              </p>
              <ProveedoresPanel />
              <div className="aviso-seguridad" style={{ marginTop: 32 }}><span>⌾</span><div><b>Credenciales protegidas desde el inicio</b><p>Acá se anota qué cuenta existe y para qué sirve, nunca la clave. La conexión real se habilita cuando exista el almacén de secretos y el registro de auditoría.</p></div></div>
            </Seccion>
          )}
        </div>
      </section>
    </main>
  );
}

function CabeceraPanel({ titulo, enlace, alPulsar }: { titulo: string; enlace: string; alPulsar: () => void }) {
  return <header className="cabecera-panel"><h3>{titulo}</h3><button type="button" onClick={alPulsar}>{enlace} <span>→</span></button></header>;
}

function Seccion({ titulo, bajada, children }: { titulo: string; bajada: string; children: React.ReactNode }) {
  return <section className="seccion-interior"><header className="introduccion-seccion"><p className="sobretitulo"><span /> QuantumCore</p><h2>{titulo}</h2><p>{bajada}</p></header>{children}</section>;
}
