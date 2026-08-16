# Panel de QuantumCore para Cloud Run.
#
# El panel tiene dos formas de empaquetarse: `vinext build` lo deja listo para
# Cloudflare Workers, y `next build` lo deja como un servidor de Node. Este
# archivo usa el segundo, que es el que Cloud Run sabe correr.
#
# Ninguna credencial entra en la imagen. Todas se leen del entorno cuando la
# petición llega, así que se pasan al desplegar y se cambian sin reconstruir.

FROM node:22-alpine AS constructor
WORKDIR /app

# Las dependencias van en su propia capa: mientras no cambien, reconstruir el
# panel no vuelve a bajarlas.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npx next build

# ── Imagen final ─────────────────────────────────────────────────────────
# `next build` con `output: standalone` deja un servidor con sólo las
# dependencias que se usan de verdad. Sin eso habría que copiar
# `node_modules` entero, que acá trae Vite, Wrangler y el resto del
# herramental de desarrollo.
FROM node:22-alpine
WORKDIR /app

ENV NODE_ENV=production
ENV PORT=8080
ENV HOSTNAME=0.0.0.0

# Cloud Run corre el contenedor sin privilegios; el usuario `node` ya viene en
# la imagen base y no necesita nada más.
USER node

COPY --from=constructor --chown=node:node /app/.next/standalone ./
COPY --from=constructor --chown=node:node /app/.next/static ./.next/static
COPY --from=constructor --chown=node:node /app/public ./public

EXPOSE 8080
CMD ["node", "server.js"]
