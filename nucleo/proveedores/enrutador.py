"""Selección de proveedor y modelo para una conversación.

Sergio elige el cerebro; el enrutador respeta esa elección. Si no eligió
ninguno, aplica el orden de preferencia declarado. Si el elegido falla, pasa
a la alternativa siguiente y **deja registrado** por qué cambió: una
alternativa silenciosa esconde una degradación (§13 del plan maestro).

El orquestador nunca conoce marcas: pide conversar y recibe una respuesta.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .adaptador_proveedor import ErrorDeProveedor, Mensaje, Respuesta
from .registro import ProveedorNoRegistrado, RegistroDeProveedores

PREFERENCIA_POR_DEFECTO = ("groq", "aws-bedrock", "vertex", "azure", "alibaba", "gemini", "openrouter", "deepseek", "openai")

# `politicas_enrutamiento.capacidad` es qué hay que saber hacer —conversar,
# programar—, no cuánto pesa el trabajo. Su CHECK exige minúsculas y guiones,
# así que no admite `'*'`: mandar el comodín del tipo de trabajo acá hacía que
# ninguna política pudiera coincidir.
CAPACIDAD_POR_DEFECTO = "conversar"


class NingunProveedorDisponible(RuntimeError):
    """Ningún proveedor tiene credencial o todos fallaron."""


@dataclass(frozen=True)
class Eleccion:
    proveedor: str
    modelo: str


@dataclass
class ResultadoDeEnrutamiento:
    respuesta: Respuesta
    eleccion: Eleccion
    alternativas_usadas: list[str] = field(default_factory=list)
    motivos: list[str] = field(default_factory=list)


class EnrutadorDeProveedores:
    def __init__(
        self,
        registro: RegistroDeProveedores,
        preferencia: tuple[str, ...] = PREFERENCIA_POR_DEFECTO,
        conexion_db: dict[str, str] | None = None,
    ) -> None:
        self._registro = registro
        self._preferencia = preferencia
        self._conexion_db = conexion_db

    # ── Selección ─────────────────────────────────────────────────────────

    def elegir(
        self,
        proveedor: str | None = None,
        modelo: str | None = None,
        departamento_id: str | None = None,
        tipo_trabajo: str = "*",
        costo_estimado: float = 0.0,
        capacidad: str = CAPACIDAD_POR_DEFECTO,
    ) -> Eleccion:
        """Resuelve qué cerebro se usa, con o sin elección explícita.

        Si se pasa ``departamento_id`` y hay conexión a la base, intenta
        resolver por ``politicas_enrutamiento`` primero. Si la política no
        devuelve nada o no hay base, cae al orden de preferencia.

        ``capacidad`` y ``tipo_trabajo`` son ejes distintos: la primera dice
        qué hay que saber hacer y se compara exacto; el segundo dice cuánto
        pesa y admite el comodín ``'*'`` del lado de la política.
        """
        if proveedor:
            if not self._registro.esta_disponible(proveedor):
                raise ProveedorNoRegistrado(proveedor)
            return Eleccion(proveedor, modelo or self._modelo_por_defecto(proveedor))

        # 1. Intentar por política de la base
        if departamento_id and self._conexion_db:
            politica = self._consultar_politica(
                departamento_id, capacidad, tipo_trabajo, costo_estimado
            )
            if politica:
                return politica

        # 2. Caer al orden de preferencia
        for codigo in self._preferencia:
            if self._registro.esta_disponible(codigo):
                return Eleccion(codigo, modelo or self._modelo_por_defecto(codigo))

        disponibles = self._registro.listar_disponibles()
        if disponibles:
            elegido = disponibles[0]
            return Eleccion(elegido.codigo, modelo or self._modelo_por_defecto(elegido.codigo))

        raise NingunProveedorDisponible(
            "ningún proveedor tiene credencial configurada en el entorno"
        )

    def _consultar_politica(
        self, departamento_id: str, capacidad: str, tipo_trabajo: str,
        costo_estimado: float,
    ) -> Eleccion | None:
        """Consulta ``seleccionar_proveedor`` en la base.

        Devuelve ``None`` si no hay política aplicable o si la base no está
        disponible, para que ``elegir`` caiga al orden de preferencia.
        """
        import psycopg

        try:
            with psycopg.connect(**self._conexion_db) as conexion:
                with conexion.cursor() as cursor:
                    cursor.execute(
                        """
                        select p.codigo, sp.modelo
                        from quantumcore.seleccionar_proveedor(%s, %s, %s, %s) sp
                        join quantumcore.proveedores p on p.id = sp.proveedor_id
                        """,
                        (departamento_id, capacidad, tipo_trabajo, costo_estimado),
                    )
                    fila = cursor.fetchone()
        except Exception:
            return None

        if fila is None:
            return None

        codigo_db, modelo_db = fila
        # La política eligió un proveedor; si está disponible en el registro
        # local (tiene credencial), lo usamos con el modelo de la política.
        if self._registro.esta_disponible(codigo_db):
            return Eleccion(codigo_db, modelo_db or self._modelo_por_defecto(codigo_db))

        # El proveedor de la política no tiene credencial local; devolvemos
        # None para que ``elegir`` caiga al orden de preferencia.
        return None

    def _modelo_por_defecto(self, codigo: str) -> str:
        # Lo resuelve el registro: es quien conoce el entorno, y hay
        # proveedores cuyo modelo por defecto sale de ahí y no de una lista.
        return self._registro.modelo_por_defecto(codigo)

    # ── Conversación ──────────────────────────────────────────────────────

    def conversar(
        self,
        mensajes: list[Mensaje],
        proveedor: str | None = None,
        modelo: str | None = None,
        temperatura: float = 0.7,
        maximo_tokens: int = 2048,
        permitir_alternativa: bool = True,
        departamento_id: str | None = None,
        tipo_trabajo: str = "*",
        costo_estimado: float = 0.0,
        capacidad: str = CAPACIDAD_POR_DEFECTO,
    ) -> ResultadoDeEnrutamiento:
        eleccion = self.elegir(
            proveedor, modelo, departamento_id, tipo_trabajo, costo_estimado, capacidad
        )
        intentados: list[str] = []
        motivos: list[str] = []

        candidatos = [eleccion]
        if permitir_alternativa:
            for codigo in self._preferencia:
                if codigo == eleccion.proveedor or not self._registro.esta_disponible(codigo):
                    continue
                try:
                    candidatos.append(Eleccion(codigo, self._modelo_por_defecto(codigo)))
                except ValueError:
                    continue

        for candidato in candidatos:
            try:
                adaptador = self._registro.obtener(candidato.proveedor)
                respuesta = adaptador.conversar(
                    mensajes, candidato.modelo, temperatura, maximo_tokens
                )
            except (ErrorDeProveedor, ProveedorNoRegistrado) as error:
                intentados.append(candidato.proveedor)
                motivos.append(f"{candidato.proveedor}: {error}")
                continue

            return ResultadoDeEnrutamiento(
                respuesta=respuesta,
                eleccion=candidato,
                alternativas_usadas=intentados,
                motivos=motivos,
            )

        raise NingunProveedorDisponible("; ".join(motivos) or "sin proveedores")
