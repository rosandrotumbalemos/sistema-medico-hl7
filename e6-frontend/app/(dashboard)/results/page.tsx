'use client';

import { useEffect, useState } from 'react';
import { results as resultsApi } from '@/lib/api';
import { Header } from '@/components/Header';
import { MLBadge } from '@/components/Badge';
import type { MLStatus, Result } from '@/types';

const mlOptions: { value: MLStatus | ''; label: string }[] = [
  { value: '',           label: 'Todos' },
  { value: 'pending',    label: 'Aguardando ML' },
  { value: 'completed',  label: 'ML Concluído' },
  { value: 'failed',     label: 'ML Falhou' },
  { value: 'disabled',   label: 'ML Desativado' },
];

export default function ResultsPage() {
  const [list,      setList]      = useState<Result[]>([]);
  const [mlFilter,  setMlFilter]  = useState<MLStatus | ''>('');
  const [expanded,  setExpanded]  = useState<string | null>(null);
  const [loading,   setLoading]   = useState(true);
  const [error,     setError]     = useState('');

  async function load(ml?: MLStatus | '') {
    setLoading(true);
    try {
      const data = await resultsApi.list({ limit: 100, ml_status: ml || undefined });
      setList(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Erro ao carregar resultados.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  function handleFilter(ml: MLStatus | '') {
    setMlFilter(ml);
    load(ml);
  }

  return (
    <div>
      <Header title="Resultados / Laudos" subtitle="Laudos recebidos via ORU^R01" />

      {/* Filtro ML */}
      <div className="flex flex-wrap gap-2 mb-6">
        {mlOptions.map(opt => (
          <button
            key={opt.value}
            onClick={() => handleFilter(opt.value as MLStatus | '')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              mlFilter === opt.value
                ? 'bg-primary-700 text-white'
                : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      {/* Lista de laudos */}
      <div className="space-y-3">
        {loading && <p className="text-gray-400 text-sm text-center py-8">Carregando...</p>}
        {error   && <p className="text-red-500 text-sm text-center py-8">{error}</p>}
        {!loading && !error && list.length === 0 && (
          <p className="text-gray-400 text-sm text-center py-8">Nenhum resultado encontrado.</p>
        )}

        {list.map(result => (
          <div key={result.id} className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
            {/* Cabeçalho do laudo */}
            <div className="px-5 py-4 flex items-center justify-between">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-3 flex-wrap">
                  <p className="font-semibold text-gray-800">
                    {result.exam_type_description || 'Laudo sem tipo'}
                  </p>
                  {result.result_status_label && (
                    <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">
                      {result.result_status_label}
                    </span>
                  )}
                  <MLBadge status={result.ml_status} />
                </div>
                <div className="flex gap-4 mt-1 text-xs text-gray-400">
                  <span>Cód: {result.exam_type_code || '—'}</span>
                  <span>Unidade: {result.sending_facility || '—'}</span>
                  {result.observation_datetime && (
                    <span>Realizado: {new Date(result.observation_datetime).toLocaleString('pt-BR')}</span>
                  )}
                </div>
              </div>
              <button
                onClick={() => setExpanded(expanded === result.id ? null : result.id)}
                className="ml-4 text-xs text-primary-700 hover:underline whitespace-nowrap"
              >
                {expanded === result.id ? 'Fechar ▲' : 'Ver laudo ▼'}
              </button>
            </div>

            {/* Conteúdo do laudo (expandível) */}
            {expanded === result.id && (
              <div className="px-5 pb-5 border-t border-gray-100 pt-4">
                <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                  Conteúdo do Laudo
                </p>
                <div className="bg-gray-50 rounded-lg p-4 text-sm text-gray-700 whitespace-pre-wrap font-mono leading-relaxed">
                  {result.observation_value || 'Sem conteúdo de laudo registrado.'}
                </div>
                {result.ml_result && (
                  <div className="mt-3">
                    <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Resultado do ML</p>
                    <pre className="bg-blue-50 rounded-lg p-4 text-xs text-blue-800 overflow-auto">
                      {JSON.stringify(result.ml_result, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>

      {!loading && (
        <p className="text-xs text-gray-400 mt-4 text-right">
          {list.length} resultado{list.length !== 1 ? 's' : ''} encontrado{list.length !== 1 ? 's' : ''}
        </p>
      )}
    </div>
  );
}
