import type { Metadata } from "next";
import Conheca from "@/components/conheca/Conheca";
import { conheca } from "@/components/conheca/texto";

export const metadata: Metadata = {
  title: "Conheça o app Geophysics AI | IBDIA",
  description: conheca.resumo,
};

export default function PaginaConheca() {
  return <Conheca texto={conheca} />;
}
