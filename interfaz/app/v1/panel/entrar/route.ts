import {
  claveEsCorrecta, DURACION_SESION, iguales, leerCookie, NOMBRE_COOKIE,
  panelEstaAbierto, valorDeSesion,
} from "@/lib/servidor/panel";

/**
 * Pantalla de ingreso del panel.
 *
 * GET dice si hace falta clave y si esta visita ya entró, que es lo que
 * necesita el navegador para decidir qué mostrar. POST cambia la clave por
 * una cookie de sesión.
 */

// Una demora fija en cada intento fallido. No es protección seria contra un
// atacante con paciencia, pero convierte adivinar la clave a máquina en algo
// lento y ruidoso en vez de instantáneo.
const DEMORA_FALLO = 1500;

export async function GET(peticion: Request) {
  if (panelEstaAbierto()) {
    return Response.json({ pide_clave: false, adentro: true });
  }
  const sesion = leerCookie(peticion, NOMBRE_COOKIE);
  const adentro = Boolean(sesion) && iguales(sesion, await valorDeSesion());
  return Response.json({ pide_clave: true, adentro });
}

export async function POST(peticion: Request) {
  let clave: unknown = null;
  try {
    clave = ((await peticion.json()) as { clave?: unknown }).clave;
  } catch {
    clave = null;
  }

  if (!(await claveEsCorrecta(clave))) {
    await new Promise((seguir) => setTimeout(seguir, DEMORA_FALLO));
    return Response.json({ error: "clave_incorrecta" }, { status: 401 });
  }

  const respuesta = Response.json({ adentro: true });
  if (!panelEstaAbierto()) {
    // `Secure` exige HTTPS, que es lo que sirve el despliegue. En local el
    // panel no pide clave, así que esta cookie no se emite ahí.
    respuesta.headers.append(
      "set-cookie",
      `${NOMBRE_COOKIE}=${await valorDeSesion()}; Path=/; Max-Age=${DURACION_SESION}; ` +
        "HttpOnly; Secure; SameSite=Lax",
    );
  }
  return respuesta;
}

export async function DELETE() {
  const respuesta = Response.json({ adentro: false });
  respuesta.headers.append(
    "set-cookie",
    `${NOMBRE_COOKIE}=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax`,
  );
  return respuesta;
}
