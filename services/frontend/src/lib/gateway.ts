// Endereco do gateway, visto so pelo servidor: o navegador fala com as rotas /api do site.
export const GATEWAY_URL = (process.env.GATEWAY_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')
