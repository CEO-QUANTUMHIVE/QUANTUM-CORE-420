import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // `standalone` deja en `.next/standalone` un servidor con sólo las
  // dependencias que se usan de verdad, en vez de meter `node_modules`
  // entero —que acá incluye Vite, Wrangler y el resto del herramental— en la
  // imagen. Es lo que necesita un contenedor.
  //
  // Vercel no lo quiere: arma el despliegue a su manera y `standalone` le
  // estorba. Por eso se apaga cuando detecta que la construcción corre allá.
  //
  // `vinext build` no mira ninguno de los dos: ese camino arma el bundle de
  // Cloudflare.
  output: process.env.VERCEL ? undefined : "standalone",
};

export default nextConfig;
