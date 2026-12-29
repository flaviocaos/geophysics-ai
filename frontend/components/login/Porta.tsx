"use client";

import { FormEvent, ReactNode, useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { criarSenha, entrar, esqueci, iniciar, sair, SENHA_MINIMA, useSessao } from "@/lib/sessao";
import "./login.css";

type Campos = Record<string, string>;

function useEnvio(acao: (c: Campos) => Promise<string>) {
  const [msg, setMsg] = useState("");
  const [enviando, setEnviando] = useState(false);
  const enviar = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (enviando) return;
    const form = e.currentTarget;
    const campos = Object.fromEntries(Array.from(new FormData(form), ([k, v]) => [k, String(v)]));
    setEnviando(true);
    setMsg("");
    let r = "Não deu certo. Tente de novo.";
    try {
      r = await acao(campos);
    } catch {
      /* fica a mensagem padrão */
    }
    setEnviando(false);
    setMsg(r);
    if (r) form.querySelectorAll<HTMLInputElement>('input[type="password"]').forEach((i) => (i.value = ""));
  };
  return { msg, enviando, enviar };
}

const CampoEmail = () => (
  <label>
    E-mail
    <input name="email" type="email" autoComplete="username" autoCapitalize="none" spellCheck={false} required autoFocus />
  </label>
);

function FormEntrar({ aviso, irEsqueci }: { aviso: string; irEsqueci: () => void }) {
  const { msg, enviando, enviar } = useEnvio((c) => entrar(c.email, c.senha));
  return (
    <form onSubmit={enviar} noValidate>
      <CampoEmail />
      <label>
        Senha
        <input name="senha" type="password" autoComplete="current-password" required />
      </label>
      <p className="pl-msg" role="alert">{msg || (!enviando && aviso)}</p>
      <button type="submit" className="pl-botao" disabled={enviando}>{enviando ? "Entrando…" : "Entrar"}</button>
      <button type="button" className="pl-link" onClick={irEsqueci}>Esqueci a senha</button>
    </form>
  );
}

function FormEsqueci({ voltar }: { voltar: () => void }) {
  const [enviado, setEnviado] = useState(false);
  const { msg, enviando, enviar } = useEnvio(async (c) => {
    const r = await esqueci(c.email);
    if (!r) setEnviado(true);
    return r;
  });
  return (
    <form onSubmit={enviar} noValidate>
      {enviado ? (
        <p role="status">Se houver uma conta com esse e-mail, o link para criar outra senha chega em alguns minutos. Não chegou? Peça ajuda a quem convidou você.</p>
      ) : (
        <>
          <p>Escreva o e-mail da sua conta. Você recebe um link para criar outra senha.</p>
          <CampoEmail />
          <p className="pl-msg" role="alert">{msg}</p>
          <button type="submit" className="pl-botao" disabled={enviando}>{enviando ? "Enviando…" : "Receber o link"}</button>
        </>
      )}
      <button type="button" className="pl-link" onClick={voltar}>Voltar ao login</button>
    </form>
  );
}

function FormCriarSenha({ email }: { email: string }) {
  const { msg, enviando, enviar } = useEnvio(async (c) => (c.nova === c.repita ? criarSenha(c.nova) : "As duas senhas não são iguais."));
  return (
    <form onSubmit={enviar} noValidate>
      <p>Crie a sua senha para <strong>{email}</strong>. Ela vale também para as suítes do IBDIA.</p>
      <input type="hidden" name="email" autoComplete="username" value={email} readOnly />
      <label>
        Senha nova
        <input name="nova" type="password" autoComplete="new-password" required />
        <small>Pelo menos {SENHA_MINIMA} caracteres. Uma frase curta funciona bem.</small>
      </label>
      <label>
        Repita a senha nova
        <input name="repita" type="password" autoComplete="new-password" required />
      </label>
      <p className="pl-msg" role="alert">{msg}</p>
      <button type="submit" className="pl-botao" disabled={enviando}>{enviando ? "Guardando…" : "Criar senha e entrar"}</button>
      <button type="button" className="pl-link" onClick={sair}>Cancelar</button>
    </form>
  );
}

/** Fica em volta do app inteiro: sem login, só a página /conheca aparece. */
export default function Porta({ children }: { children: ReactNode }) {
  const caminho = usePathname() ?? "/";
  const { fase, email, aviso } = useSessao();
  const [esqueceu, setEsqueceu] = useState(false);
  const aberta = caminho.startsWith("/conheca");
  useEffect(() => {
    if (!aberta) iniciar();
  }, [aberta]);
  if (aberta || fase === "dentro") return <>{children}</>;
  return (
    <main className="pl">
      <div className="pl-quadro">
        <p className="pl-marca">GEOPHYSICS AI</p>
        <h1>Entrar</h1>
        {fase === "carregando" && <p role="status">Conferindo o seu acesso…</p>}
        {fase === "desligado" && <p role="alert">O login ainda não foi ligado neste site.</p>}
        {fase === "sem-servico" && (
          <>
            <p role="alert">{aviso}</p>
            <button type="button" className="pl-botao" onClick={() => window.location.reload()}>Tentar de novo</button>
          </>
        )}
        {fase === "nova-senha" && <FormCriarSenha email={email} />}
        {fase === "fora" && (esqueceu ? <FormEsqueci voltar={() => setEsqueceu(false)} /> : <FormEntrar aviso={aviso} irEsqueci={() => setEsqueceu(true)} />)}
        <p className="pl-pe">O acesso é por convite, com o mesmo e-mail e senha das suítes do IBDIA. <a href="/conheca">Conheça o app</a> antes de entrar.</p>
      </div>
    </main>
  );
}

/** E-mail de quem entrou e o botão de sair. */
export function BotaoSair() {
  const { email } = useSessao();
  return (
    <span className="pl-conta">
      <span className="pl-email">{email}</span>
      <button type="button" onClick={sair}>Sair</button>
    </span>
  );
}
