import "./conheca.css";

// Botão do alto da tela, igual ao dos outros apps. No levantamento aberto ele usa outra aba, para não perder o que está na tela.
export default function BotaoConheca({ outraAba = false }: { outraAba?: boolean }) {
  return (
    <a className="cnh-botao" href="/conheca" {...(outraAba ? { target: "_blank", rel: "noreferrer" } : {})}>
      Conheça<span> este app</span>
    </a>
  );
}
