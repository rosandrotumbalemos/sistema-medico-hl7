'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { auth, setToken } from '@/lib/api';

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error,    setError]    = useState('');
  const [loading,  setLoading]  = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const token = await auth.login(username, password);
      setToken(token.access_token);
      router.push('/dashboard');
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Erro ao fazer login.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-800 to-primary-900 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Card de login */}
        <div className="bg-white rounded-2xl shadow-2xl p-8">

          {/* Logo */}
          <div className="text-center mb-8">
            <div className="w-16 h-16 bg-primary-800 rounded-2xl flex items-center justify-center text-white text-3xl font-bold mx-auto mb-4">
              E6
            </div>
            <h1 className="text-2xl font-bold text-gray-800">Sistema Médico E6</h1>
            <p className="text-sm text-gray-500 mt-1">Integração HL7 v2.x</p>
          </div>

          {/* Formulário */}
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Usuário
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                autoFocus
                className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm
                           focus:outline-none focus:ring-2 focus:ring-primary-600 focus:border-transparent
                           placeholder-gray-400"
                placeholder="Digite seu usuário"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Senha
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm
                           focus:outline-none focus:ring-2 focus:ring-primary-600 focus:border-transparent
                           placeholder-gray-400"
                placeholder="Digite sua senha"
              />
            </div>

            {error && (
              <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-sm text-red-700">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-primary-700 hover:bg-primary-800 disabled:opacity-60
                         text-white font-semibold py-2.5 px-4 rounded-lg text-sm
                         transition-colors focus:outline-none focus:ring-2 focus:ring-primary-600"
            >
              {loading ? 'Entrando...' : 'Entrar no sistema'}
            </button>
          </form>

          {/* Dica de credenciais padrão */}
          <p className="text-center text-xs text-gray-400 mt-6">
            Acesso inicial: <span className="font-medium">admin</span> / <span className="font-medium">admin123</span>
          </p>
        </div>
      </div>
    </div>
  );
}
