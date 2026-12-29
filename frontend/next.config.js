// Login: na Vercel, a publicação para aqui se faltar variável ou se a chave for a secreta. O site no ar continua como estava.
const chave = (process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || "").trim();
if (chave.startsWith("sb_secret_")) throw new Error("Login: esta é a chave SECRETA da Supabase; use a que começa com sb_publishable_");
if (process.env.VERCEL && (!chave || !/^https:\/\//.test(process.env.NEXT_PUBLIC_SUPABASE_URL || "")))
  throw new Error("Login: faltam NEXT_PUBLIC_SUPABASE_URL e NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY nas variáveis da Vercel");

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
  },
};

module.exports = nextConfig;
