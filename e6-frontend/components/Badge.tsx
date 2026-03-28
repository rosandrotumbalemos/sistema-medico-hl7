import type { ExamStatus, MLStatus } from '@/types';

// ---------------------------------------------------------------------------
// Badge de status de exame
// ---------------------------------------------------------------------------

const examColors: Record<ExamStatus, string> = {
  pending:   'bg-yellow-100 text-yellow-800',
  completed: 'bg-green-100  text-green-800',
  cancelled: 'bg-gray-100   text-gray-600',
};
const examLabels: Record<ExamStatus, string> = {
  pending:   'Pendente',
  completed: 'Concluído',
  cancelled: 'Cancelado',
};

export function ExamBadge({ status }: { status: ExamStatus }) {
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${examColors[status]}`}>
      {examLabels[status]}
    </span>
  );
}

// ---------------------------------------------------------------------------
// Badge de status do ML
// ---------------------------------------------------------------------------

const mlColors: Record<MLStatus, string> = {
  pending:    'bg-yellow-100 text-yellow-800',
  processing: 'bg-blue-100   text-blue-800',
  completed:  'bg-green-100  text-green-800',
  failed:     'bg-red-100    text-red-800',
  disabled:   'bg-gray-100   text-gray-500',
};
const mlLabels: Record<MLStatus, string> = {
  pending:    'Aguardando ML',
  processing: 'Processando',
  completed:  'ML Concluído',
  failed:     'ML Falhou',
  disabled:   'ML Desativado',
};

export function MLBadge({ status }: { status: MLStatus }) {
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${mlColors[status]}`}>
      {mlLabels[status]}
    </span>
  );
}
