'use client';

import { useEffect, useState } from 'react';
import { exams as examsApi } from '@/lib/api';
import { Header } from '@/components/Header';
import { ExamBadge } from '@/components/Badge';
import type { Exam, ExamStatus } from '@/types';

const statusOptions: { value: ExamStatus | ''; label: string }[] = [
  { value: '',          label: 'Todos' },
  { value: 'pending',   label: 'Pendentes' },
  { value: 'completed', label: 'Concluídos' },
  { value: 'cancelled', label: 'Cancelados' },
];

export default function ExamsPage() {
  const [list,    setList]    = useState<Exam[]>([]);
  const [status,  setStatus]  = useState<ExamStatus | ''>('');
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');

  async function load(s?: ExamStatus | '') {
    setLoading(true);
    try {
      const data = await examsApi.list({ limit: 100, status: s || undefined });
      setList(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Erro ao carregar exames.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  function handleStatusChange(s: ExamStatus | '') {
    setStatus(s);
    load(s);
  }

  return (
    <div>
      <Header title="Pedidos de Exame" subtitle="Exames solicitados recebidos via ORM^O01" />

      {/* Filtro de status */}
      <div className="flex gap-2 mb-6">
        {statusOptions.map(opt => (
          <button
            key={opt.value}
            onClick={() => handleStatusChange(opt.value as ExamStatus | '')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              status === opt.value
                ? 'bg-primary-700 text-white'
                : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      {/* Tabela */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-100">
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Exame</th>
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Código</th>
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Prioridade</th>
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Unidade</th>
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Solicitado em</th>
              <th className="px-5 py-3 text-left font-semibold text-gray-600">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-50">
            {loading && <tr><td colSpan={6} className="px-5 py-8 text-center text-gray-400">Carregando...</td></tr>}
            {error   && <tr><td colSpan={6} className="px-5 py-8 text-center text-red-500">{error}</td></tr>}
            {!loading && !error && list.length === 0 && (
              <tr><td colSpan={6} className="px-5 py-8 text-center text-gray-400">Nenhum exame encontrado.</td></tr>
            )}
            {list.map(exam => (
              <tr key={exam.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-5 py-3 font-medium text-gray-800">{exam.exam_type_description || '—'}</td>
                <td className="px-5 py-3 font-mono text-xs text-gray-500">{exam.exam_type_code || '—'}</td>
                <td className="px-5 py-3 text-gray-600">{exam.priority_label || '—'}</td>
                <td className="px-5 py-3 text-gray-600">{exam.sending_facility || '—'}</td>
                <td className="px-5 py-3 text-gray-500">
                  {exam.requested_datetime ? new Date(exam.requested_datetime).toLocaleString('pt-BR') : '—'}
                </td>
                <td className="px-5 py-3"><ExamBadge status={exam.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && (
          <div className="px-5 py-3 border-t border-gray-100 text-xs text-gray-400">
            {list.length} exame{list.length !== 1 ? 's' : ''}
          </div>
        )}
      </div>
    </div>
  );
}
