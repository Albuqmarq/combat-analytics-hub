import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Pacote enxuto para a imagem Docker; a Vercel monta o dela.
  output: process.env.VERCEL ? undefined : 'standalone',
  // As imagens ja sao gravadas em WebP leve. O otimizador responde 404 na Vercel com varios servicos.
  images: { unoptimized: true },
};

export default nextConfig;
