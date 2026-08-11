"use client";

import Link from "next/link";

const PESTANAS = [
  { codigo: "dominus", nombre: "Dominus", ruta: "/dominus" },
  { codigo: "departamentos", nombre: "Departamentos", ruta: "/departamentos" },
];

export function Navegacion({ actual }: { actual: string }) {
  return (
    <nav style={{ borderBottom: "1px solid var(--borde)", background: "var(--panel)" }}>
      <div style={{ maxWidth: 880, margin: "0 auto", padding: "0 24px", display: "flex", alignItems: "center", gap: 4 }}>
        <Link href="/" style={{ color: "var(--texto)", textDecoration: "none", fontWeight: 600, marginRight: 22, padding: "14px 0" }}>
          QuantumCore
        </Link>
        {PESTANAS.map((pestana) => (
          <Link
            key={pestana.codigo}
            href={pestana.ruta}
            style={{
              color: actual === pestana.codigo ? "var(--texto)" : "var(--suave)",
              textDecoration: "none",
              padding: "14px 14px",
              borderBottom: actual === pestana.codigo ? "2px solid var(--violeta)" : "2px solid transparent",
            }}
          >
            {pestana.nombre}
          </Link>
        ))}
      </div>
    </nav>
  );
}
