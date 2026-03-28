import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'E6 Sistema Médico',
  description: 'Sistema de integração HL7 v2.x',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
