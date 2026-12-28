import type { Metadata, Viewport } from 'next'
import localFont from 'next/font/local'
import { LanguageProvider } from '@/components/language'
import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'
import { getLang, getText } from '@/lib/i18n-server'
import './globals.css'

// Fontes auto-hospedadas (arquivos em ./fonts) para o build nao depender de rede.
const body = localFont({
  variable: '--font-body',
  display: 'swap',
  src: [
    { path: './fonts/Barlow-400.woff2', weight: '400', style: 'normal' },
    { path: './fonts/Barlow-500.woff2', weight: '500', style: 'normal' },
    { path: './fonts/Barlow-600.woff2', weight: '600', style: 'normal' },
  ],
})

const display = localFont({
  variable: '--font-display-face',
  display: 'swap',
  src: [
    { path: './fonts/BarlowCondensed-500.woff2', weight: '500', style: 'normal' },
    { path: './fonts/BarlowCondensed-600.woff2', weight: '600', style: 'normal' },
    { path: './fonts/BarlowCondensed-700.woff2', weight: '700', style: 'normal' },
    { path: './fonts/BarlowCondensed-800.woff2', weight: '800', style: 'normal' },
  ],
})

export async function generateMetadata(): Promise<Metadata> {
  const { meta } = await getText()
  return { title: meta.title, description: meta.description }
}

export const viewport: Viewport = {
  colorScheme: 'dark',
  themeColor: '#100f0e',
}

export default async function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  const [lang, t] = [await getLang(), await getText()]

  return (
    <html lang={t.htmlLang} className={`${body.variable} ${display.variable}`}>
      <body className="flex min-h-dvh flex-col antialiased">
        <LanguageProvider lang={lang}>
          <SiteHeader />
          <div className="flex-1">{children}</div>
          <SiteFooter />
        </LanguageProvider>
      </body>
    </html>
  )
}
