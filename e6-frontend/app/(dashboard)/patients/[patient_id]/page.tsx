'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import { patients as patientsApi } from '@/lib/api';
import { Header } from '@/components/Header';
import { ExamBadge, MLBadge } from '@/components/Badge';
import type { PatientDetail } from '@/types';

const genderLabel: Record<string, string> = { M: 'Masculino', F: 'Feminino', O: 'Outro' };

export default function PatientDetailPage() {
  const params    = useParams();
  const patientId = params.patient_id as string;

  const [patient, setPatient] = useState<PatientDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState('');

  useEffect(() => {
    patientsApi.get(patientId)
      .then(setPatient)
      .catch(err => setError(err instanceof Error ? err.message : 'Paciente não encontrado.'))
      .finally(() => setLoading(false));
  }, [patientId]);

  if (loading) return <div className="text-gray-400 text-sm p-8">Carregando...</div>;
  if (error)   return <div className="text-red-500 text-sm p-8">{error}</div>;
  if (!patient) return null;

  return (
    <div>
      <div className="mb-6">
        <Link href="/patients" className="text-xs text-primary-700 hover:underline">← Voltar para Pacientes</Link>
        <Header title={patient.name || patient.patient_id} subtitle={`ID: ${patient.patient_id} · Unidade: ${patient.facility || '—'}`} />
      </div>

      {/* Dados do paciente */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
        <h2 className="font-semibold text-gray-700 mb-4">Dados do Paciente</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          <InfoField label="ID do Paciente"  value={patient.patient_id} />
          <InfoField label="Nome Completo"   value={patient.name} />
          <InfoField label="Sexo"            value={patient.gender ? (genderLabel[patient.gender] ?? patient.gender) : null} />
          <InfoField label="Data de Nasc."   value={patient.birth_date ? new Date(patient.birth_date).toLocaleDateString('pt-BR') : null} />
          <InfoField label="Unidade"         value={patient.facility} />
          <InfoField label="Exames"          value={`${patient.exams_count} pedido(s)`} />
          <InfoField label="Resultados"      value={`${patient.results_count} laudo(s)`} />
          <InfoField label="Cadastrado em"   value={new Date(patient.created_at).toLocaleDateString('pt-BR')} />
        </div>
      </div>

      {/* Pedidos de exame */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 mb-6 overflow-hidden">
        <div className="px-5 py-4 border-b border-gray-100">
          <h2 className="font-semibold text-gray-800">Pedidos de Exame ({patient.exams.length})</h2>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-100">
              <th className="px-5 py-2.5 text-left font-semibold text-gray-600">Exame</th>
              <th className="px-5 py-2.5 text-left font-semibold text-gray-600">Prioridade</th>
              <th className="px-5 py-2.5 text-left font-semibold text-gray-600">Solicitado em</th>
              <th className="px-5 py-2.5 text-left font-semibold text-gray-600">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-50">
            {patient.exams.length === 0 && (
              <tr><td colSpan={4} className="px-5 py-6 text-center text-gray-400 text-xs">Nenhum pedido registrado.</td></tr>
            )}
            {patient.exams.map(exam => (
              <tr key={exam.id} className="hover:bg-gray-50">
                <td className="px-5 py-3 font-medium text-gray-800">{exam.exam_type_description || '—'}</td>
                <td className="px-5 py-3 text-gray-600">{exam.priority_label || '—'}</td>
                <td className="px-5 py-3 text-gray-500">{exam.requested_datetime ? new Date(exam.requested_datetime).toLocaleString('pt-BR') : '—'}</td>
                <td className="px-5 py-3"><ExamBadge status={exam.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Resultados / Laudos */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="px-5 py-4 border-b border-gray-100">
          <h2 className="font-semibold text-gray-800">Laudos Recebidos ({patient.results.length})</h2>
        </div>
        <div className="divide-y divide-gray-50">
          {patient.results.length === 0 && (
            <p className="px-5 py-6 text-center text-gray-400 text-xs">Nenhum laudo registrado.</p>
          )}
          {patient.results.map(result => (
            <div key={result.id} className="px-5 py-4">
              <div className="flex items-center justify-between mb-1">
                <p className="font-medium text-gray-800">{result.exam_type_description || 'Laudo'}</p>
                <div className="flex gap-2">
                  {result.result_status_label && (
                    <span className="text-xs text-gray-500 bg-gray-100 px-2 py-0.5 rounded-full">{result.result_status_label}</span>
                  )}
                  <MLBadge status={result.ml_status} />
                </div>
              </div>
              <p className="text-xs text-gray-400 mb-2">
                {result.observation_datetime ? new Date(result.observation_datetime).toLocaleString('pt-BR') : '—'}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function InfoField({ label, value }: { label: string; value: string | null | undefined }) {
  return (
    <div>
      <p className="text-xs text-gray-400 mb-0.5">{label}</p>
      <p className="text-sm font-medium text-gray-800">{value || '—'}</p>
    </div>
  );
}
