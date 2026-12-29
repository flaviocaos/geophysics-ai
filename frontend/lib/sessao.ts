// Login do Geophysics AI (Supabase Auth). Mesmo comportamento do login das suítes do IBDIA.
// A senha é conferida pela Supabase, e o servidor do app confere o passe em toda chamada. Aqui não há chave secreta.
import { useSyncExternalStore } from "react";
import { createClient, SupabaseClient } from "@supabase/supabase-js";

const ENDERECO = (process.env.NEXT_PUBLIC_SUPABASE_URL ?? "").trim().replace(/\/+$/, "");
const CHAVE = (process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY ?? "").trim();

export const SENHA_MINIMA = 12;
const GUARDA = "ibdia_login";
const FALTA_SENHA = "ibdia_falta_senha";

export type Fase = "carregando" | "fora" | "dentro" | "nova-senha" | "sem-servico" | "desligado";
export interface Estado {
  fase: Fase;
  email: string;
  aviso: string;
}

const INICIAL: Estado = { fase: "carregando", email: "", aviso: "" };
let estado = INICIAL;
const ouvintes = new Set<() => void>();
const mudar = (fase: Fase, email = "", aviso = "") => {
  estado = { fase, email, aviso };
  ouvintes.forEach((f) => f());
};
const assinar = (f: () => void) => {
  ouvintes.add(f);
  return () => {
    ouvintes.delete(f);
  };
};
export const useSessao = () => useSyncExternalStore(assinar, () => estado, () => INICIAL);

// A sessão vale para esta aba e acaba quando ela fecha.
const memoria = new Map<string, string>();
const guarda = {
  getItem: (k: string) => {
    try {
      return sessionStorage.getItem(k);
    } catch {
      return memoria.get(k) ?? null;
    }
  },
  setItem: (k: string, v: string) => {
    try {
      sessionStorage.setItem(k, v);
    } catch {
      memoria.set(k, v);
    }
  },
  removeItem: (k: string) => {
    try {
      sessionStorage.removeItem(k);
    } catch {
      /* sem armazenamento */
    }
    memoria.delete(k);
  },
};

const SEM_SERVICO = "O serviço de login não respondeu. Tente de novo daqui a pouco. Se continuar, avise quem cuida do app.";
const LINK_VENCIDO = 'Este link venceu ou já foi usado. Peça outro em "Esqueci a senha" ou a quem convidou você.';
const ACABOU = "Sua sessão acabou. Entre de novo.";

interface Erro {
  status?: number;
  code?: string;
}
const semServico = (e: Erro | null | undefined) => !e?.status || e.status >= 500;
function traduzir(e: Erro): string {
  if (semServico(e)) return SEM_SERVICO;
  switch (e.code) {
    case "invalid_credentials":
      return "E-mail ou senha incorretos.";
    case "email_not_confirmed":
      return "Falta abrir o link do convite que chegou no seu e-mail.";
    case "user_banned":
      return "Este acesso foi desligado. Fale com quem convidou você.";
    case "weak_password":
      return `Senha fraca. Use pelo menos ${SENHA_MINIMA} caracteres, e não repita uma senha de outro site.`;
    case "same_password":
      return "A senha nova precisa ser diferente da atual.";
    default:
      return e.status === 429 ? "Muitas tentativas seguidas. Espere alguns minutos e tente de novo." : "Não deu certo. Confira os dados e tente de novo.";
  }
}

let cliente: SupabaseClient | null = null;
const esquecerAqui = () => {
  guarda.removeItem(GUARDA);
  guarda.removeItem(FALTA_SENHA);
};
const entrou = (email: string) => mudar(guarda.getItem(FALTA_SENHA) ? "nova-senha" : "dentro", email);

async function abrir() {
  const doLink = new URLSearchParams(window.location.hash.slice(1));
  const tipo = doLink.get("type") ?? "";
  const linkDeSenha = doLink.has("access_token") && (tipo === "invite" || tipo === "recovery");
  const linkComErro = doLink.has("error") || doLink.has("error_code");

  const local = /^http:\/\/(localhost|127\.0\.0\.1)(:|$)/.test(ENDERECO);
  if (!(ENDERECO.startsWith("https://") || local) || !CHAVE || CHAVE.startsWith("sb_secret_")) return mudar("desligado");
  cliente = createClient(ENDERECO, CHAVE, {
    auth: { storage: guarda, storageKey: GUARDA, flowType: "implicit", detectSessionInUrl: linkDeSenha, persistSession: true, autoRefreshToken: true },
  });
  cliente.auth.onAuthStateChange((evento) => {
    if (evento === "SIGNED_OUT" && (estado.fase === "dentro" || estado.fase === "nova-senha")) {
      guarda.removeItem(FALTA_SENHA);
      mudar("fora", "", ACABOU);
    }
  });

  if (linkDeSenha) guarda.setItem(FALTA_SENHA, tipo);
  const { data } = await cliente.auth.getSession();
  if (doLink.has("access_token") || linkComErro) window.history.replaceState({}, "", window.location.pathname + window.location.search);
  if (!data.session) {
    esquecerAqui();
    return mudar("fora", "", linkDeSenha || linkComErro ? LINK_VENCIDO : "");
  }
  // Pergunta ao servidor se a conta ainda vale. O que está guardado no navegador não basta.
  const { data: r, error } = await cliente.auth.getUser();
  if (r.user) return entrou(r.user.email ?? "");
  if (semServico(error)) return mudar("sem-servico", "", SEM_SERVICO);
  esquecerAqui();
  mudar("fora", "", linkDeSenha ? LINK_VENCIDO : ACABOU);
}

let aberto = false;
/** Chamado uma vez, já no navegador (o Next monta a página antes no servidor, onde não há sessão). */
export function iniciar() {
  if (aberto) return;
  aberto = true;
  abrir().catch(() => mudar("sem-servico", "", SEM_SERVICO));
}

/** Passe para mandar à API. A biblioteca renova sozinha quando está perto de vencer. */
export async function passe(): Promise<string | null> {
  if (!cliente) return null;
  const { data } = await cliente.auth.getSession();
  return data.session?.access_token ?? null;
}

/** A API recusou o passe: volta para a tela de login. */
export function recusado() {
  esquecerAqui();
  mudar("fora", "", ACABOU);
}

const limpo = (email: string) => email.trim().toLowerCase();

// As ações devolvem "" quando dá certo, ou a mensagem para mostrar.
export async function entrar(email: string, senha: string): Promise<string> {
  if (!limpo(email) || !senha) return "Preencha o e-mail e a senha.";
  const { data, error } = await cliente!.auth.signInWithPassword({ email: limpo(email), password: senha });
  if (error) return traduzir(error);
  guarda.removeItem(FALTA_SENHA);
  entrou(data.user.email ?? "");
  return "";
}

export async function sair() {
  mudar("fora");
  try {
    await cliente?.auth.signOut({ scope: "local" });
  } catch {
    /* sem conexão, pelo menos apaga daqui */
  } finally {
    esquecerAqui();
  }
}

/** Mesma resposta com ou sem conta, para ninguém descobrir quem tem acesso. */
export async function esqueci(email: string): Promise<string> {
  if (!limpo(email)) return "Escreva o seu e-mail.";
  const { error } = await cliente!.auth.resetPasswordForEmail(limpo(email), { redirectTo: `${window.location.origin}/` });
  return error && (semServico(error) || error.status === 429) ? traduzir(error) : "";
}

export async function criarSenha(nova: string): Promise<string> {
  if (nova.length < SENHA_MINIMA) return `Use pelo menos ${SENHA_MINIMA} caracteres.`;
  const { data, error } = await cliente!.auth.updateUser({ password: nova });
  if (error) return traduzir(error);
  guarda.removeItem(FALTA_SENHA);
  await cliente!.auth.signOut({ scope: "others" });
  entrou(data.user.email ?? "");
  return "";
}
