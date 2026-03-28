import { NextRequest, NextResponse } from 'next/server';

// Rotas que NÃO precisam de autenticação
const PUBLIC_ROUTES = ['/login'];

export function middleware(req: NextRequest) {
  const { pathname } = req.nextUrl;

  // Ignora arquivos estáticos e API routes do Next
  if (pathname.startsWith('/_next') || pathname.startsWith('/api')) {
    return NextResponse.next();
  }

  // Permite acesso a rotas públicas sem token
  if (PUBLIC_ROUTES.some(route => pathname.startsWith(route))) {
    return NextResponse.next();
  }

  // Para rotas protegidas: o controle de autenticação é feito
  // no client-side pelo layout (dashboard)/layout.tsx,
  // pois o token JWT fica no localStorage (não em cookie).
  // O middleware apenas garante que a rota existe.
  return NextResponse.next();
}

export const config = {
  matcher: ['/((?!_next/static|_next/image|favicon.ico).*)'],
};
