"use client";

// Página "Conheça este app", com a mesma estrutura dos outros apps do IBDIA. Só o texto muda (texto.ts).
import type { CSSProperties, MouseEvent, ReactNode } from "react";
import "./conheca.css";

type Item = { t: string; d: string };
export interface TextoConheca {
  nome: string; icone: string; logo: string; cor: string; corForte: string; sobre: string; resumo: string;
  paraQue: string[]; quem: Item[];
  exemplo: { pergunta: string; numeros: { valor: string; rotulo: string }[]; texto: string[]; visto: string };
  passos: Item[]; recebe: Item[]; duvidas: { p: string; r: string }[]; limites: string[];
  tecnica: string; suite?: { url: string; rotulo: string };
}

const pars = (t: string[]) => t.map((x) => <p key={x}>{x}</p>);
const pular = (id: string) => (e: MouseEvent) => {
  const alvo = document.getElementById(id);
  if (!alvo) return;
  e.preventDefault();
  alvo.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
  alvo.querySelector("h2")?.focus({ preventScroll: true });
};
const Lista = ({ itens }: { itens: (Item | string)[] }) => (
  <ul className="cnh-lista">{itens.map((x) => (typeof x === "string" ? <li key={x}>{x}</li> : <li key={x.t}><b>{x.t}</b> {x.d}</li>))}</ul>
);

export default function Conheca({ texto: t }: { texto: TextoConheca }) {
  const partes: [string, string, ReactNode, string?][] = [
    ["para-que-serve", "Para que serve", <>{pars(t.paraQue)}<h3>Serve para quem</h3><Lista itens={t.quem} /></>],
    ["exemplo", "Um exemplo real", (
      <>
        <p className="cnh-pergunta">{t.exemplo.pergunta}</p>
        <dl className="cnh-numeros">{t.exemplo.numeros.map((n) => <div key={n.rotulo}><dt>{n.rotulo}</dt><dd>{n.valor}</dd></div>)}</dl>
        {pars(t.exemplo.texto)}
        <p className="cnh-visto">{t.exemplo.visto}</p>
      </>
    ), "destaque"],
    ["como-usar", "Como usar em três passos", <ol key="p" className="cnh-passos">{t.passos.map((p) => <li key={p.t}><b>{p.t}</b><span>{p.d}</span></li>)}</ol>],
    ["o-que-recebe", "O que você recebe", <Lista key="r" itens={t.recebe} />],
    ["tira-duvidas", "Tira-dúvidas", <div key="d" className="cnh-duvidas">{t.duvidas.map((d) => <details key={d.p}><summary>{d.p}</summary><p>{d.r}</p></details>)}</div>],
    ["limites", "Limites", <Lista key="l" itens={t.limites} />, "limites"],
  ];
  const acoes = (
    <div className="cnh-acoes">
      <a className="cnh-acao" href="/">Abrir o app</a>
      {t.suite && <a className="cnh-acao clara" href={t.suite.url}>{t.suite.rotulo}</a>}
    </div>
  );
  return (
    <div className="cnh" style={{ "--cnh-cor": t.cor, "--cnh-forte": t.corForte } as CSSProperties}>
      <div className="cnh-barra">
        <a className="cnh-marca" href="https://ibdiainstituto.com.br" title="Site do IBDIA"><img src={t.logo} alt="IBDIA" /></a>
        <span className="cnh-barra-nome">Conheça este app</span>
        <a className="cnh-botao" href="/">Voltar ao app</a>
      </div>
      <main>
        <div className="cnh-corpo">
          <header className="cnh-topo">
            <img src={t.icone} alt="" />
            <div>
              <p className="cnh-sobre">{t.sobre}</p>
              <h1>{t.nome}</h1>
              <p className="cnh-resumo">{t.resumo}</p>
              {acoes}
            </div>
          </header>
          <div className="cnh-colunas">
            <nav className="cnh-indice" aria-label="Nesta página">
              <ul>{partes.map(([id, titulo]) => <li key={id}><a href={`#${id}`} onClick={pular(id)}>{titulo}</a></li>)}</ul>
            </nav>
            <div className="cnh-partes">
              {partes.map(([id, titulo, conteudo, classe]) => (
                <section key={id} className={`cnh-bloco ${classe ?? ""}`} id={id} aria-labelledby={`${id}-t`}>
                  <h2 id={`${id}-t`} tabIndex={-1}>{titulo}</h2>
                  {conteudo}
                </section>
              ))}
              <div className="cnh-pe"><p>{t.tecnica}</p>{acoes}</div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
