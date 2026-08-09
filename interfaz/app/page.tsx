"use client";

import { FormEvent, useMemo, useState } from "react";

type Area =
  | "Centro"
  | "Proyectos"
  | "Conversación"
  | "Trabajos"
  | "Memoria"
  | "Conexiones";

type Trabajo = {
  id: number;
  titulo: string;
  proyecto: string;
  estado: "En curso" | "En espera" | "Completado";
  hora: string;
};

const areas: { nombre: Area; simbolo: string }[] = [
  { nombre: "Centro", simbolo: "⌂" },
  { nombre: "Proyectos", simbolo: "◇" },
  { nombre: "Conversación", simbolo: "◌" },
  { nombre: "Trabajos", simbolo: "✓" },
  { nombre: "Memoria", simbolo: "◎" },
  { nombre: "Conexiones", simbolo: "⌁" },
];

const proyectos = [
  { nombre: "QuantumCore", tipo: "Sistema central", estado: "En diseño", tono: "violeta" },
  { nombre: "Motor de Voz", tipo: "Módulo externo", estado: "Disponible", tono: "cian" },
  { nombre: "Fábrica Web", tipo: "Módulo externo", estado: "Disponible", tono: "verde" },
  { nombre: "Catálogo de Videos", tipo: "Módulo externo", estado: "Sin conectar", tono: "ambar" },
];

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

const conexiones = [
  { nombre: "OpenAI", clase: "Proveedor de IA", estado: "Por configurar", sigla: "OA" },
  { nombre: "Anthropic", clase: "Proveedor de IA", estado: "Por configurar", sigla: "AN" },
  { nombre: "Google", clase: "Proveedor de IA", estado: "Por configurar", sigla: "GO" },
  { nombre: "Supabase", clase: "Plano de control", estado: "Diseñado", sigla: "SB" },
  { nombre: "Vercel", clase: "Nube", estado: "Por configurar", sigla: "VE" },
  { nombre: "Render", clase: "Nube", estado: "Por configurar", sigla: "RE" },
];

const trabajosIniciales: Trabajo[] = [
  { id: 1, titulo: "Definir contrato del adaptador", proyecto: "Motor de Voz", estado: "En curso", hora: "12:42" },
  { id: 2, titulo: "Indexar decisiones de arquitectura", proyecto: "QuantumCore", estado: "Completado", hora: "11:18" },
  { id: 3, titulo: "Revisar grafo del proyecto", proyecto: "Fábrica Web", estado: "En espera", hora: "10:05" },
];

function Estado({ valor }: { valor: Trabajo["estado"] }) {
  return <span className={`estado estado-${valor.toLowerCase().replace(" ", "-")}`}>{valor}</span>;
}

export default function Inicio() {
  const [areaActiva, setAreaActiva] = useState<Area>("Centro");
  const [proyectoActivo, setProyectoActivo] = useState("QuantumCore");
  const [entrada, setEntrada] = useState("");
  const [trabajos, setTrabajos] = useState(trabajosIniciales);
  const [menuAbierto, setMenuAbierto] = useState(false);

  const proyecto = useMemo(
    () => proyectos.find((item) => item.nombre === proyectoActivo) ?? proyectos[0],
    [proyectoActivo],
  );

  function navegar(area: Area) {
    setAreaActiva(area);
    setMenuAbierto(false);
  }

  function crearTrabajo(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const titulo = entrada.trim();
    if (!titulo) return;

    setTrabajos((actuales) => [
      {
        id: Date.now(),
        titulo,
        proyecto: proyectoActivo,
        estado: "En espera",
        hora: new Intl.DateTimeFormat("es-AR", {
          hour: "2-digit",
          minute: "2-digit",
          hour12: false,
        }).format(new Date()),
      },
      ...actuales,
    ]);
    setEntrada("");
    setAreaActiva("Trabajos");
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
              <span className={`punto-proyecto punto-${proyecto.tono}`} />
              <span><small>Proyecto activo</small><b>{proyecto.nombre}</b></span>
              <select value={proyectoActivo} onChange={(evento) => setProyectoActivo(evento.target.value)} aria-label="Proyecto activo">
                {proyectos.map((item) => <option key={item.nombre}>{item.nombre}</option>)}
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
                    placeholder={`¿Qué querés hacer en ${proyectoActivo}?`}
                    aria-label="Nueva instrucción"
                  />
                </label>
                <kbd>Enter</kbd>
                <button type="submit">Crear trabajo</button>
              </form>

              <div className="resumen-grid">
                <article className="tarjeta-metrica">
                  <div className="metrica-icono violeta">◇</div>
                  <div><small>Proyectos registrados</small><strong>4</strong><p><span className="positivo">3</span> disponibles para consultar</p></div>
                </article>
                <article className="tarjeta-metrica">
                  <div className="metrica-icono cian">✓</div>
                  <div><small>Trabajos abiertos</small><strong>{trabajos.filter((item) => item.estado !== "Completado").length}</strong><p>1 en curso · {trabajos.filter((item) => item.estado === "En espera").length} en espera</p></div>
                </article>
                <article className="tarjeta-metrica">
                  <div className="metrica-icono verde">◎</div>
                  <div><small>Memorias recientes</small><strong>3</strong><p>Decisiones y contexto estructurado</p></div>
                </article>
                <article className="tarjeta-metrica">
                  <div className="metrica-icono ambar">⌁</div>
                  <div><small>Conexiones activas</small><strong>0</strong><p>6 integraciones planificadas</p></div>
                </article>
              </div>

              <div className="paneles-grid">
                <section className="panel panel-trabajos">
                  <CabeceraPanel titulo="Actividad reciente" enlace="Ver trabajos" alPulsar={() => navegar("Trabajos")} />
                  <div className="tabla-trabajos">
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
              <div className="tarjetas-proyectos">
                {proyectos.map((item) => (
                  <article className="tarjeta-proyecto" key={item.nombre}>
                    <div className={`insignia-proyecto ${item.tono}`}>{item.nombre.slice(0, 2).toUpperCase()}</div>
                    <span className={`estado-proyecto estado-${item.tono}`}>{item.estado}</span>
                    <h3>{item.nombre}</h3><p>{item.tipo}</p>
                    <dl><div><dt>Grafo</dt><dd>{item.nombre === "Catálogo de Videos" ? "Pendiente" : "Aislado"}</dd></div><div><dt>Acceso</dt><dd>Adaptador</dd></div></dl>
                    <button type="button" onClick={() => { setProyectoActivo(item.nombre); navegar("Conversación"); }}>Consultar proyecto <span>→</span></button>
                  </article>
                ))}
              </div>
            </Seccion>
          )}

          {areaActiva === "Conversación" && (
            <Seccion titulo={`Conversación con ${proyectoActivo}`} bajada="La conversación mantiene el contexto del proyecto activo y registra las decisiones útiles en la memoria unificada.">
              <div className="conversacion">
                <div className="mensajes">
                  <div className="mensaje-sistema"><span>Q</span><p>Estoy usando el contexto aislado de <b>{proyectoActivo}</b>. La respuesta que ves es demostrativa hasta conectar el adaptador del proyecto.</p></div>
                  <div className="mensaje-usuario"><p>Mostrame qué decisiones faltan para conectar este proyecto.</p><span>SP</span></div>
                  <div className="mensaje-sistema"><span>Q</span><div><p>Para completar la conexión faltan tres decisiones:</p><ol><li>Definir las operaciones permitidas del adaptador.</li><li>Elegir qué eventos publica al bus.</li><li>Marcar qué memoria puede consultar o escribir.</li></ol></div></div>
                </div>
                <form className="compositor" onSubmit={crearTrabajo}>
                  <input value={entrada} onChange={(evento) => setEntrada(evento.target.value)} placeholder="Escribí una instrucción o pregunta…" aria-label="Mensaje" />
                  <button type="submit">Enviar <span>↗</span></button>
                </form>
              </div>
            </Seccion>
          )}

          {areaActiva === "Trabajos" && (
            <Seccion titulo="Trabajos orquestados" bajada="Cada pedido se convierte en un trabajo trazable. Desde acá se ve qué proyecto actúa, qué estado tiene y cuándo cambió.">
              <div className="lista-completa">
                <div className="cabecera-lista"><span>Trabajo</span><span>Proyecto</span><span>Estado</span><span>Hora</span></div>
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
            <Seccion titulo="Proveedores y nubes" bajada="Un registro central decide qué proveedor o nube usar. Las claves permanecen fuera del código y todavía no hay credenciales conectadas.">
              <div className="tarjetas-conexiones">
                {conexiones.map((conexion) => <article key={conexion.nombre}><span className="logo-conexion">{conexion.sigla}</span><div><h3>{conexion.nombre}</h3><p>{conexion.clase}</p></div><span className={conexion.estado === "Diseñado" ? "conexion-disenada" : "conexion-pendiente"}>{conexion.estado}</span><button type="button" disabled>Configurar</button></article>)}
              </div>
              <div className="aviso-seguridad"><span>⌾</span><div><b>Credenciales protegidas desde el inicio</b><p>La interfaz nunca mostrará claves completas. La conexión real se habilitará cuando exista el almacén de secretos y el registro de auditoría.</p></div></div>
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
