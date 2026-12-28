import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Pacote enxuto para a imagem Docker; a Vercel monta o dela.
  output: process.env.VERCEL ? undefined : 'standalone',
};

export default nextConfig;
