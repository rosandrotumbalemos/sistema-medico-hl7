'use client';

import { useEffect, useState, useCallback } from 'react';
import { Header } from '@/components/Header';
import { results as resultsApi, patients, auth } from '@/lib/api';
import type { Result, CurrentUser, Patient } from '@/types';

// ── Badge de status ──────────────────────────────────────────────────────────

function StatusBadge({ signed }: { signed: 'S' | 'N' }) {
  return signed === 'S'
    ? <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-green-100 text-green-700">✍️ Assinado</span>
    : <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-yellow-100 text-yellow-700">⏳ Pendente</span>;
}

function ManualBadge({ manual }: { manual: 'S' | 'N' }) {
  return manual === 'S'
    ? <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-700">Manual</span>
    : <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-500">HL7</span>;
}

// ── Modal de edição / criação ────────────────────────────────────────────────

interface ModalProps {
  result?: Result | null;
  patientList: Patient[];
  onClose: () => void;
  onSave: () => void;
}

function LaudoModal({ result, patientList, onClose, onSave }: ModalProps) {
  const isEdit = !!result;

  const [patientId,   setPatientId]   = useState(result ? '' : '');
  const [examCode,    setExamCode]    = useState(result?.exam_type_code        || '');
  const [examDesc,    setExamDesc]    = useState(result?.exam_type_description || '');
  const [obsValue,    setObsValue]    = useState(result?.observation_value     || '');
  const [notes,       setNotes]       = useState(result?.doctor_notes          || '');
  const [saving,      setSaving]      = useState(false);
  const [error,       setError]       = useState('');

  async function handleSave() {
    setSaving(true);
    setError('');
    try {
      if (isEdit && result) {
        await resultsApi.update(result.control_id, {
          doctor_notes:         notes,
          observation_value:    obsValue,
          exam_type_description: examDesc,
        });
      } else {
        if (!patientId || !examCode || !examDesc) {
          setError('Preencha paciente, código e descrição do exame.');
          setSaving(false);
          return;
        }
        await resultsApi.createManual({
          patient_id:           patientId,
          exam_type_code:       examCode,
          exam_type_description: examDesc,
          observation_value:    obsValue || undefined,
          doctor_notes:         notes    || undefined,
        });
      }
      onSave();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Erro ao salvar.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        {/* Header do modal */}
        <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
          <h2 className="text-lg font-bold text-gray-800">
            {isEdit ? '✏️ Editar Laudo' : '➕ Novo Resultado Manual'}
          </h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-xl">✕</button>
        </div>

        <div className="px-6 py-5 space-y-4">
          {/* Seleção de paciente (só no modo criar) */}
          {!isEdit && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Paciente *</label>
              <select
                value={patientId}
                onChange={e => setPatientId(e.target.value)}
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                <option value="">Selecione o paciente...</option>
                {patientList.map(p => (
                  <option key={p.id} value={p.patient_id}>
                    {p.name || p.patient_id} — ID: {p.patient_id}
                  </option>
                ))}
              </select>
            </div>
          )}

          {/* Informações do exame */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Código do Exame *</label>
              <input
                type="text"
                value={examCode}
                onChange={e => setExamCode(e.target.value)}
                disabled={isEdit}
                placeholder="Ex: RX, K, ECG"
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm disabled:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Descrição do Exame *</label>
              <input
                type="text"
                value={examDesc}
                onChange={e => setExamDesc(e.target.value)}
                placeholder="Ex: Raio-X de Tórax PA"
                className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>
          </div>

          {/* Valor / resultado do exame */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Valor / Resultado do Exame</label>
            <textarea
              value={obsValue}
              onChange={e => setObsValue(e.target.value)}
              rows={3}
              placeholder="Ex: K: 4.02 mmol/L (Ref: 3.5-5.2) — Normal"
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm font-mono resize-none focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>

          {/* Laudo / observação médica */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Laudo / Observação Médica
            </label>
            <textarea
              value={notes}
              onChange={e => setNotes(e.target.value)}
              rows={6}
              placeholder="Escreva aqui o laudo completo, impressões diagnósticas e recomendações..."
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>

          {error && (
            <p className="text-sm text-red-600 bg-red-50 rounded-lg px-3 py-2">⚠️ {error}</p>
          )}
        </div>

        {/* Rodapé */}
        <div className="px-6 py-4 border-t border-gray-100 flex justify-end gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm text-gray-600 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors"
          >
            Cancelar
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="px-5 py-2 text-sm font-semibold text-white bg-primary-700 rounded-lg hover:bg-primary-800 disabled:opacity-50 transition-colors"
          >
            {saving ? 'Salvando...' : isEdit ? 'Salvar Alterações' : 'Criar Resultado'}
          </button>
        </div>
      </div>
    </div>
  );
}

// ── Página principal ──────────────────────────────────────────────────────────

export default function LaudoPage() {
  const [list,         setList]         = useState<Result[]>([]);
  const [patientList,  setPatientList]  = useState<Patient[]>([]);
  const [currentUser,  setCurrentUser]  = useState<CurrentUser | null>(null);
  const [loading,      setLoading]      = useState(true);
  const [error,        setError]        = useState('');
  const [filter,       setFilter]       = useState<'all' | 'pending' | 'signed' | 'manual'>('all');
  const [editResult,   setEditResult]   = useState<Result | null | undefined>(undefined);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [expandedId,   setExpandedId]   = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = { limit: '100' };
      if (filter === 'pending') params.is_signed = 'N';
      if (filter === 'signed')  params.is_signed = 'S';
      if (filter === 'manual')  params.is_manual = 'S';

      const [data, user, pats] = await Promise.all([
        resultsApi.list(params),
        auth.me(),
        patients.list({ limit: 200 }),
      ]);
      setList(data);
      setCurrentUser(user);
      setPatientList(pats);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Erro ao carregar dados.');
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  async function handleSign(control_id: string) {
    setActionLoading(control_id + '-sign');
    try {
      await resultsApi.sign(control_id);
      await load();
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : 'Erro ao assinar.');
    } finally {
      setActionLoading(null);
    }
  }

  async function handleUnsign(control_id: string) {
    setActionLoading(control_id + '-unsign');
    try {
      await resultsApi.unsign(control_id);
      await load();
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : 'Erro ao desassinar.');
    } finally {
      setActionLoading(null);
    }
  }

  const isAdmin  = currentUser?.role === 'admin';
  const isDoctor = currentUser?.role === 'doctor' || isAdmin;

  const filters = [
    { key: 'all',     label: 'Todos' },
    { key: 'pending', label: '⏳ Pendentes' },
    { key: 'signed',  label: '✍️ Assinados' },
    { key: 'manual',  label: '📝 Manuais' },
  ];

  return (
    <div>
      <Header
        title="Área Médica — Laudos"
        subtitle="Edite, assine e crie resultados de exame"
      />

      {/* Barra de ações */}
      <div className="flex items-center justify-between flex-wrap gap-3 mb-6">
        {/* Filtros */}
        <div className="flex gap-2 flex-wrap">
          {filters.map(f => (
            <button
              key={f.key}
              onClick={() => setFilter(f.key as typeof filter)}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                filter === f.key
                  ? 'bg-primary-700 text-white'
                  : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        {/* Botão novo resultado manual */}
        {isDoctor && (
          <button
            onClick={() => setEditResult(null)}
            className="px-4 py-2 bg-primary-700 text-white text-sm font-semibold rounded-lg hover:bg-primary-800 transition-colors"
          >
            ➕ Novo Resultado Manual
          </button>
        )}
      </div>

      {/* Lista */}
      {loading && <p className="text-gray-400 text-sm text-center py-12">Carregando...</p>}
      {error   && <p className="text-red-500 text-sm text-center py-12">{error}</p>}

      <div className="space-y-3">
        {!loading && list.map(res => (
          <div key={res.id} className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
            {/* Cabeçalho do card */}
            <div className="px-5 py-4 flex items-start justify-between gap-4">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap mb-1">
                  <p className="font-semibold text-gray-800">
                    {res.exam_type_description || res.exam_type_code || 'Exame sem descrição'}
                  </p>
                  <StatusBadge signed={res.is_signed} />
                  <ManualBadge manual={res.is_manual} />
                </div>
                <div className="flex gap-4 text-xs text-gray-400 flex-wrap">
                  <span>Ctrl: {res.control_id}</span>
                  {res.signed_by && (
                    <span className="text-green-600 font-medium">
                      ✍️ {res.signed_by} — {res.signed_at ? new Date(res.signed_at).toLocaleString('pt-BR') : ''}
                    </span>
                  )}
                  <span>{new Date(res.created_at).toLocaleString('pt-BR')}</span>
                </div>
              </div>

              {/* Ações */}
              <div className="flex items-center gap-2 shrink-0">
                <button
                  onClick={() => setExpandedId(expandedId === res.id ? null : res.id)}
                  className="text-xs text-primary-700 hover:underline"
                >
                  {expandedId === res.id ? 'Fechar ▲' : 'Ver ▼'}
                </button>

                {isDoctor && res.is_signed === 'N' && (
                  <button
                    onClick={() => setEditResult(res)}
                    className="px-3 py-1 text-xs font-medium bg-blue-50 text-blue-700 rounded-lg hover:bg-blue-100 transition-colors"
                  >
                    ✏️ Editar
                  </button>
                )}

                {isDoctor && res.is_signed === 'N' && (
                  <button
                    onClick={() => handleSign(res.control_id)}
                    disabled={actionLoading === res.control_id + '-sign'}
                    className="px-3 py-1 text-xs font-medium bg-green-50 text-green-700 rounded-lg hover:bg-green-100 disabled:opacity-50 transition-colors"
                  >
                    {actionLoading === res.control_id + '-sign' ? '...' : '✍️ Assinar'}
                  </button>
                )}

                {isAdmin && res.is_signed === 'S' && (
                  <button
                    onClick={() => handleUnsign(res.control_id)}
                    disabled={actionLoading === res.control_id + '-unsign'}
                    className="px-3 py-1 text-xs font-medium bg-orange-50 text-orange-700 rounded-lg hover:bg-orange-100 disabled:opacity-50 transition-colors"
                  >
                    {actionLoading === res.control_id + '-unsign' ? '...' : '↩️ Desassinar'}
                  </button>
                )}
              </div>
            </div>

            {/* Conteúdo expandido */}
            {expandedId === res.id && (
              <div className="px-5 pb-5 border-t border-gray-100 pt-4 space-y-4">
                {res.observation_value && (
                  <div>
                    <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                      Resultado do Exame
                    </p>
                    <div className="bg-gray-50 rounded-lg p-4 text-sm text-gray-700 font-mono whitespace-pre-wrap leading-relaxed">
                      {res.observation_value}
                    </div>
                  </div>
                )}

                <div>
                  <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                    Laudo Médico
                  </p>
                  {res.doctor_notes ? (
                    <div className="bg-blue-50 rounded-lg p-4 text-sm text-gray-800 whitespace-pre-wrap leading-relaxed border border-blue-100">
                      {res.doctor_notes}
                    </div>
                  ) : (
                    <div className="bg-gray-50 rounded-lg p-4 text-sm text-gray-400 italic">
                      Nenhum laudo médico adicionado ainda.
                      {isDoctor && res.is_signed === 'N' && (
                        <button
                          onClick={() => setEditResult(res)}
                          className="ml-2 text-primary-700 not-italic hover:underline"
                        >
                          Adicionar laudo →
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        ))}

        {!loading && list.length === 0 && (
          <div className="text-center py-16 text-gray-400">
            <p className="text-4xl mb-3">📋</p>
            <p className="text-lg font-medium text-gray-500">Nenhum resultado encontrado</p>
            <p className="text-sm mt-1">Tente outro filtro ou crie um resultado manual</p>
          </div>
        )}
      </div>

      {/* Contagem */}
      {!loading && list.length > 0 && (
        <p className="text-xs text-gray-400 mt-4 text-right">
          {list.filter(r => r.is_signed === 'S').length} assinado(s) · {list.filter(r => r.is_signed === 'N').length} pendente(s)
        </p>
      )}

      {/* Modal */}
      {editResult !== undefined && (
        <LaudoModal
          result={editResult}
          patientList={patientList}
          onClose={() => setEditResult(undefined)}
          onSave={() => { setEditResult(undefined); load(); }}
        />
      )}
    </div>
  );
}
