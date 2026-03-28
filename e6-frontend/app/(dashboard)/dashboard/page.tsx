'use client';

import { useEffect, useState } from 'react';
import { patients, exams, results } from '@/lib/api';
import { Header } from '@/components/Header';
import { StatCard } from '@/components/StatCard';
import type { Exam, Patient, Result } from '@/types';
import { ExamBadge, MLBadge } from '@/components/Badge';
import Link from 'next/link';

export default function DashboardPage() {
  const [patientList, setPatientList] = useState<Patient[]>([]);
  const [examList,    setExamList]    = useState<Exam[]>([]);
  const [resultList,  setResultList]  = useState<Result[]>([]);
  const [loading,     setLoading]     = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [p, e, r] = await Promise.all([
          patients.list({ limit: 5 }),
          exams.list({ limit: 5 }),
          results.list({ limit: 5 }),
        ]);
        setPatientList(p);
        setExamList(e);
        setResultList(r);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const pendingExams    = examList.filter(e => e.status === 'pending').length;
  const completedExams  = examList.filter(e => e.status === 'completed').length;

  if (loading) return <LoadingState />;

  return (
    <div>
      <Header
        title="Dashboard"
        subtitle="Visão geral do sistema de integração HL7"
      />

      {/* Cards de resumo */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard title="Pacientes"          value={patientList.length} description="registros recentes" icon="👤" color="blue" />
        <StatCard title="Exames Pendentes"   value={pendingExams}       description="aguardando resultado" icon="⏳" color="yellow" />
        <StatCard title="Exames Concluídos"  value={completedExams}     description="com resultado" icon="✅" color="green" />
        <StatCard title="Laudos Recebidos"   value={resultList.length}  description="resultados recentes" icon="📄" color="purple" />
      </div>

      {/* Tabelas lado a lado */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Últimos exames */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100">
          <div className="px-5 py-4 border-b border-gray-100 flex items-center justify-between">
            <h2 className="font-semibold text-gray-800">Últimos Exames</h2>
            <Link href="/exams" className="text-xs text-primary-700 hover:underline">Ver todos →</Link>
          </div>
          <div className="divide-y divide-gray-50">
            {examList.length === 0 && <EmptyRow text="Nenhum exame registrado" />}
            {examList.map(exam => (
              <div key={exam.id} className="px-5 py-3 flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-800">
                    {exam.exam_type_description || 'Exame'}
                  </p>
                  <p className="text-xs text-gray-400">{exam.priority_label || '—'} · {exam.sending_facility || '—'}</p>
                </div>
                <ExamBadge status={exam.status} />
              </div>
            ))}
          </div>
        </div>

        {/* Últimos resultados */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100">
          <div className="px-5 py-4 border-b border-gray-100 flex items-center justify-between">
            <h2 className="font-semibold text-gray-800">Últimos Laudos</h2>
            <Link href="/results" className="text-xs text-primary-700 hover:underline">Ver todos →</Link>
          </div>
          <div className="divide-y divide-gray-50">
            {resultList.length === 0 && <EmptyRow text="Nenhum laudo registrado" />}
            {resultList.map(result => (
              <div key={result.id} className="px-5 py-3 flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-800">
                    {result.exam_type_description || 'Laudo'}
                  </p>
                  <p className="text-xs text-gray-400">{result.result_status_label || '—'} · {result.sending_facility || '—'}</p>
                </div>
                <MLBadge status={result.ml_status} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function LoadingState() {
  return (
    <div>
      <Header title="Dashboard" />
      <div className="grid grid-cols-4 gap-4 mb-8">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="h-28 bg-gray-100 rounded-xl animate-pulse" />
        ))}
      </div>
    </div>
  );
}

function EmptyRow({ text }: { text: string }) {
  return <p className="px-5 py-4 text-sm text-gray-400 text-center">{text}</p>;
}
