"""
mock_server.py — Servidor de testes para o frontend

Simula a Core API com dados fictícios, SEM precisar de banco de dados.
Serve apenas para testar o frontend localmente.

Rodar com:  python mock_server.py
Acessa em:  http://localhost:8001
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="E6 Core API (Mock)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Dados fictícios ---

PACIENTES = [
    {"id": "1", "patient_id": "12345", "name": "SILVA, JOAO CARLOS", "birth_date": "1980-03-15", "gender": "M", "facility": "Hospital Central", "created_at": "2024-01-15T09:30:00"},
    {"id": "2", "patient_id": "67890", "name": "SOUZA, MARIA LUCIA", "birth_date": "1975-12-20", "gender": "F", "facility": "Clínica Norte", "created_at": "2024-01-15T10:00:00"},
    {"id": "3", "patient_id": "11111", "name": "OLIVEIRA, PEDRO AUGUSTO", "birth_date": "1990-06-05", "gender": "M", "facility": "UPA Sul", "created_at": "2024-01-16T08:00:00"},
]

EXAMES = [
    {"id": "1", "control_id": "ORD001", "patient_id": "1", "order_id": "ORD001", "exam_type_code": "71046", "exam_type_description": "Raio-X Tórax", "priority_label": "Rotina", "order_control_label": "Novo pedido", "requested_datetime": "2024-01-15T08:00:00", "sending_facility": "Hospital Central", "status": "completed", "created_at": "2024-01-15T08:00:00"},
    {"id": "2", "control_id": "ORD002", "patient_id": "2", "order_id": "ORD002", "exam_type_code": "74177", "exam_type_description": "TC Abdômen", "priority_label": "Urgente (STAT)", "order_control_label": "Novo pedido", "requested_datetime": "2024-01-15T09:00:00", "sending_facility": "Clínica Norte", "status": "pending", "created_at": "2024-01-15T09:00:00"},
    {"id": "3", "control_id": "ORD003", "patient_id": "3", "order_id": "ORD003", "exam_type_code": "70553", "exam_type_description": "RNM Crânio", "priority_label": "Rotina", "order_control_label": "Novo pedido", "requested_datetime": "2024-01-16T07:30:00", "sending_facility": "UPA Sul", "status": "pending", "created_at": "2024-01-16T07:30:00"},
]

RESULTADOS = [
    {"id": "1", "control_id": "MSG001", "patient_id": "1", "order_id": "ORD001", "exam_type_code": "71046", "exam_type_description": "Raio-X Tórax", "observation_value": "Opacidade em base pulmonar direita, sugestiva de processo pneumônico. Sem derrame pleural. Índice cardiotorácico normal.", "result_status_label": "Final", "observation_datetime": "2024-01-15T09:30:00", "sending_facility": "Hospital Central", "ml_status": "disabled", "ml_result": None, "created_at": "2024-01-15T09:30:00"},
    {"id": "2", "control_id": "MSG002", "patient_id": "2", "order_id": "ORD002", "exam_type_code": "74177", "exam_type_description": "TC Abdômen", "observation_value": "Exame dentro dos limites da normalidade. Sem evidências de coleções ou processos expansivos.", "result_status_label": "Preliminar", "observation_datetime": "2024-01-15T11:00:00", "sending_facility": "Clínica Norte", "ml_status": "disabled", "ml_result": None, "created_at": "2024-01-15T11:00:00"},
]


# --- Rotas ---

class LoginRequest(BaseModel):
    username: str
    password: str

@app.post("/api/v1/auth/login")
def login(body: LoginRequest):
    if body.username == "admin" and body.password == "admin123":
        return {
            "access_token": "mock-token-para-testes-locais",
            "token_type": "bearer",
            "expires_in": 28800
        }
    raise HTTPException(status_code=401, detail="Usuário ou senha incorretos.")

@app.get("/api/v1/auth/me")
def me():
    return {"id": "1", "username": "admin", "email": "admin@hospital.local", "full_name": "Administrador", "role": "admin", "is_active": True}

@app.get("/api/v1/patients")
def list_patients(limit: int = 50, offset: int = 0, name: str = None):
    data = PACIENTES
    if name:
        data = [p for p in data if name.lower() in (p["name"] or "").lower()]
    return data[offset:offset+limit]

@app.get("/api/v1/patients/{patient_id}")
def get_patient(patient_id: str):
    patient = next((p for p in PACIENTES if p["patient_id"] == patient_id), None)
    if not patient:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")
    exams = [e for e in EXAMES if e["patient_id"] == patient["id"]]
    results = [r for r in RESULTADOS if r["patient_id"] == patient["id"]]
    return {**patient, "exams_count": len(exams), "results_count": len(results), "exams": exams, "results": results}

@app.get("/api/v1/exams")
def list_exams(limit: int = 50, offset: int = 0, status: str = None):
    data = EXAMES
    if status:
        data = [e for e in data if e["status"] == status]
    return data[offset:offset+limit]

@app.get("/api/v1/results")
def list_results(limit: int = 50, offset: int = 0, ml_status: str = None):
    data = RESULTADOS
    if ml_status:
        data = [r for r in data if r["ml_status"] == ml_status]
    return data[offset:offset+limit]

@app.get("/api/v1/health")
def health():
    return {"status": "ok", "service": "e6-core-api-mock"}


if __name__ == "__main__":
    import uvicorn
    print("\n✅ Servidor de testes iniciado em http://localhost:8001")
    print("   Login: admin / admin123\n")
    uvicorn.run(app, host="0.0.0.0", port=8001, log_level="warning")
