import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { PuertaDelPanel } from "./PuertaDelPanel";

const geistSans = Geist({
  variable: "--fuente-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--fuente-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "QuantumCore — Centro operativo",
  description: "Orquestación, memoria y conexiones para todos los proyectos de QuantumHive.",
  icons: {
    icon: "/favicon.svg",
    shortcut: "/favicon.svg",
  },
};

export default function DisposicionRaiz({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="es">
      <body className={`${geistSans.variable} ${geistMono.variable}`}>
        <PuertaDelPanel>{children}</PuertaDelPanel>
      </body>
    </html>
  );
}
