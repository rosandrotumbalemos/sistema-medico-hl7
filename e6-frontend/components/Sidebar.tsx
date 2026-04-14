'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { clearToken } from '@/lib/api';
import { useRouter } from 'next/navigation';

const navItems = [
  { href: '/dashboard',  label: 'Dashboard',        icon: '🏠' },
  { href: '/patients',   label: 'Pacientes',         icon: '👤' },
  { href: '/exams',      label: 'Exames',            icon: '📋' },
  { href: '/results',    label: 'Resultados',        icon: '📄' },
  { href: '/laudo',      label: 'Área Médica',       icon: '✍️' },
  { href: '/ml',         label: 'Análise de Imagem', icon: '🧠' },
];

export function Sidebar() {
  const pathname = usePathname();
  const router   = useRouter();

  function handleLogout() {
    clearToken();
    router.push('/login');
  }

  return (
    <aside className="w-60 min-h-screen bg-primary-800 flex flex-col fixed left-0 top-0 z-30">
      {/* Logo */}
      <div className="px-6 py-5 border-b border-primary-700">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-white rounded-lg flex items-center justify-center text-primary-800 font-bold text-lg">
            E6
          </div>
          <div>
            <p className="text-white font-semibold text-sm leading-tight">Sistema Médico</p>
            <p className="text-primary-200 text-xs">HL7 v2.x</p>
          </div>
        </div>
      </div>

      {/* Navegação */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map((item) => {
          const active = pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                active
                  ? 'bg-white text-primary-800'
                  : 'text-primary-100 hover:bg-primary-700'
              }`}
            >
              <span className="text-base">{item.icon}</span>
              {item.label}
            </Link>
          );
        })}
      </nav>

      {/* Logout */}
      <div className="px-3 py-4 border-t border-primary-700">
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-primary-200 hover:bg-primary-700 hover:text-white transition-colors"
        >
          <span>🚪</span>
          Sair do sistema
        </button>
      </div>
    </aside>
  );
}
