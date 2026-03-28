'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { patients as patientsApi } from '@/lib/api';
import { Header } from '@/components/Header';
import type { Patient } from '@/types';

export default function PatientsPage() {
  const [list,    setList]    = useState<Patient[]>([]);
  const [search,  setSearch]  = useState('');
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');

  async function load(name?: string) {
    setLoading(true);
    try {
      const data = await patientsApi.list({ limit: 100, name });
      setList(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Erro ao carregar pacientes.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    load(search.trim() || undefined);
  }

  return (
    <div>
      <Header title="Pacientes" subtitle="Lista de todos os pacientes registrados via HL7" />

      {/* Busca */}
      <form onSubmit={handleSearch} className="flex gap-3 mb-6">
        <input
          type="text"
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Buscar por nome..."
          className="flex-1 px-4 py-2.5 border border-gray-300 rounded-lg text-sm
                     focus:outline-none focus:ring-2 focus:ring-primary-600"
        />
        <button
          type="submit"
          className="px-5 py-2.5 bg-primary-700 text-white rounded-lg text-sm font-medium
                     hover:bg-primary-800 transition-colors"
        >
          Buscar
        </button>
        {search && (
          <button
            type="button"
            onClick={() => { setSearch(''); load(); }}
            className="px-4 py-2.5 border border-gray-300 text-gray-600 rounded-lg text-sm hover:bg-gray-50"
          >
            Limpar
          </button>
        )}
      </form>

      {/* Tabela */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-100">
              <th className="px-5 py-3 text-left font-semibold text-gray-600">ID do Paciente</th>
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Nome</th>
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Sexo</th>
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Unidade</th>
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Cadastrado em</th>
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Ações</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-50">
            {loading && (
              <tr><td colSpan={6} className="px-5 py-8 text-center text-gray-400">Carregando...</td></tr>
            )}
            {error && (
              <tr><td colSpan={6} className="px-5 py-8 text-center text-red-500">{error}</td></tr>
            )}
            {!loading && !error && list.length === 0 && (
              <tr><td colSpan={6} className="px-5 py-8 text-center text-gray-400">Nenhum paciente encontrado.</td></tr>
            )}
            {list.map(patient => (
              <tr key={patient.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-5 py-3 font-mono text-xs text-gray-600">{patient.patient_id}</td>
                <td className="px-5 py-3 font-medium text-gray-800">{patient.name || '—'}</td>
                <td className="px-5 py-3 text-gray-600">{patient.gender || '—'}</td>
                <td className="px-5 py-3 text-gray-600">{patient.facility || '—'}</td>
                <td className="px-5 py-3 text-gray-500">{new Date(patient.created_at).toLocaleDateString('pt-BR')}</td>
                <td className="px-5 py-3">
                  <Link
                    href={`/patients/${patient.patient_id}`}
                    className="text-primary-700 hover:underline text-xs font-medium"
                  >
                    Ver detalhes →
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && (
          <div className="px-5 py-3 border-t border-gray-100 text-xs text-gray-400">
            {list.length} paciente{list.length !== 1 ? 's' : ''} encontrado{list.length !== 1 ? 's' : ''}
          </div>
        )}
      </div>
    </div>
  );
}
