import { redirect } from 'next/navigation';

// Redireciona a raiz para o dashboard
// O middleware cuida de redirecionar para /login se não estiver autenticado
export default function RootPage() {
  redirect('/dashboard');
}
