import type { Metadata } from "next";
import "./globals.css";
import Porta from "@/components/login/Porta";

export const metadata: Metadata = {
  title: "Geophysics AI",
  description: "Redução e interpretação de dados geofísicos de campo — gravimetria, magnetometria, eletrorresistividade e sísmica de refração",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <Porta>{children}</Porta>
      </body>
    </html>
  );
}
