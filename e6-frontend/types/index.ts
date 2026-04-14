// Tipos TypeScript que espelham os schemas da Core API

export interface AuthToken {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface CurrentUser {
  id: string;
  username: string;
  email: string;
  full_name: string | null;
  role: 'admin' | 'doctor' | 'technician';
  is_active: boolean;
}

export interface Patient {
  id: string;
  patient_id: string;
  name: string | null;
  birth_date: string | null;
  gender: string | null;
  facility: string | null;
  created_at: string;
}

export interface PatientDetail extends Patient {
  exams_count: number;
  results_count: number;
  exams: ExamSummary[];
  results: ResultSummary[];
}

export interface ExamSummary {
  id: string;
  exam_type_description: string | null;
  priority_label: string | null;
  status: ExamStatus;
  requested_datetime: string | null;
}

export interface ResultSummary {
  id: string;
  exam_type_description: string | null;
  result_status_label: string | null;
  ml_status: MLStatus;
  observation_datetime: string | null;
}

export interface Exam {
  id: string;
  control_id: string;
  patient_id: string;
  order_id: string | null;
  exam_type_code: string | null;
  exam_type_description: string | null;
  priority_label: string | null;
  order_control_label: string | null;
  requested_datetime: string | null;
  sending_facility: string | null;
  status: ExamStatus;
  created_at: string;
}

export interface Result {
  id: string;
  control_id: string;
  patient_id: string;
  order_id: string | null;
  exam_type_code: string | null;
  exam_type_description: string | null;
  observation_value: string | null;
  result_status_label: string | null;
  observation_datetime: string | null;
  sending_facility: string | null;
  ml_status: MLStatus;
  ml_result: Record<string, unknown> | null;
  // Campos da área médica
  doctor_notes: string | null;
  is_signed: 'S' | 'N';
  signed_by: string | null;
  signed_at: string | null;
  is_manual: 'S' | 'N';
  created_at: string;
}

export type ExamStatus = 'pending' | 'completed' | 'cancelled';
export type MLStatus = 'pending' | 'processing' | 'completed' | 'failed' | 'disabled';
