# 🏥 Sistema Médico E6 — HL7 v2.x + ML

Sistema completo de integração de mensagens médicas com inteligência artificial para análise de imagens de raio-X.

## Arquitetura

```
RIS / PACS
    │
    │ HL7 v2.x via MLLP (TCP 2575)
    ▼
┌─────────────────┐
│   Listener      │  main.py + server.py
│   Porta 2575    │  Recebe, valida e encaminha
└────────┬────────┘
         │ HTTP POST
         ▼
┌─────────────────┐
│  E6 Ingest API  │  FastAPI + PostgreSQL (5432)
│  Porta 8000     │  Salva mensagem e encaminha
└────────┬────────┘
         │ HTTP POST
         ▼
┌─────────────────┐        ┌─────────────────┐
│  E6 Core API    │───────▶│  E6 ML Service  │
│  Porta 8001     │        │  Porta 8002     │
│  JWT + REST API │        │  U-Net + PyTorch│
│  PostgreSQL 5433│        └─────────────────┘
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  E6 Frontend    │  Next.js 14 + Tailwind
│  Porta 3000     │  Dashboard médico
└─────────────────┘
```

## Serviços

| Serviço | Tecnologia | Porta | Descrição |
|---|---|---|---|
| **Listener** | Python + socket | 2575 (TCP) | Recebe HL7 via MLLP |
| **E6 Ingest API** | FastAPI + asyncpg | 8000 | Persiste e encaminha mensagens HL7 |
| **E6 Core API** | FastAPI + JWT | 8001 | Processa pacientes, exames e resultados |
| **E6 ML Service** | FastAPI + PyTorch | 8002 | Segmentação de pulmões + realce de raio-X |
| **E6 Frontend** | Next.js 14 | 3000 | Interface visual para equipe médica |

## Como Rodar

### Pré-requisitos

- Python 3.10+
- Node.js 18+
- PostgreSQL (opcional — use o `mock_server.py` para testes sem banco)

### 1. Listener HL7

```bash
cd sistema-medico
pip install -r requirements.txt  # se houver
python main.py
```

### 2. E6 Ingest API

```bash
cd e6-ingest-api
pip install -r requirements.txt
cp .env.example .env  # edite se necessário
# Com Docker:
docker-compose up -d
# Sem Docker:
python main.py
```

### 3. E6 Core API

```bash
cd e6-core-api
pip install -r requirements.txt
cp .env.example .env
# Ative o ML adicionando ML_ENABLED=True no .env
python main.py
```

### 4. E6 ML Service

```bash
cd e6-ml
pip install -r requirements.txt
cp .env.example .env
python main.py
```

Acesse `http://localhost:8002/docs` para testar os endpoints interativamente.

### 5. Frontend

```bash
cd e6-frontend
npm install
npm run dev
```

Acesse `http://localhost:3000` — faça login com `admin` / `admin123`.

### Sem banco de dados (modo demo rápido)

```bash
# Terminal 1: Mock da Core API
python mock_server.py

# Terminal 2: ML Service
cd e6-ml && python main.py

# Terminal 3: Frontend
cd e6-frontend && npm run dev
```

## Fluxo de Mensagens HL7

### ORU^R01 — Resultado de Exame

```
MSH|^~\&|PACS|HOSPITAL|E6_INGEST|E6|20260101120000||ORU^R01|MSG001|P|2.3
PID|1||12345^^^HOSPITAL^MR||Silva^João||19800101|M
OBR|1|ORD001|ORD001|RX^Raio-X de Tórax PA^LOINC|||20260101120000
OBX|1|TX|IMPRESSION||Pulmões sem alterações significativas||||||F
```

### ORM^O01 — Pedido de Exame

```
MSH|^~\&|RIS|HOSPITAL|E6_INGEST|E6|20260101120000||ORM^O01|MSG002|P|2.3
PID|1||12345^^^HOSPITAL^MR||Silva^João||19800101|M
ORC|NW|ORD002|||||||20260101120000
OBR|1|ORD002||RX^Raio-X PA^LOINC|||20260101120000
```

## Endpoints Principais

### Ingest API (8000)
| Método | Rota | Descrição |
|---|---|---|
| POST | `/api/v1/hl7/ingest` | Recebe mensagem HL7 do Listener |
| GET | `/api/v1/hl7/messages` | Lista mensagens recebidas |
| GET | `/api/v1/health` | Status do serviço |

### Core API (8001)
| Método | Rota | Descrição |
|---|---|---|
| POST | `/api/v1/auth/login` | Login — retorna JWT |
| GET | `/api/v1/patients` | Lista pacientes |
| GET | `/api/v1/patients/{id}` | Detalhe do paciente + exames |
| GET | `/api/v1/exams` | Lista exames |
| GET | `/api/v1/results` | Lista resultados |

### ML Service (8002)
| Método | Rota | Descrição |
|---|---|---|
| POST | `/api/v1/ml/process` | Processa imagem (chamado pela Core API) |
| POST | `/api/v1/ml/analyze` | Análise direta por upload de imagem |
| GET | `/api/v1/ml/status` | Status dos modelos (demo ou real) |

## Módulo de Inteligência Artificial

O `e6-ml` contém dois modelos:

**1. Segmentador de Pulmões (U-Net)**
- Detecta e delimita os campos pulmonares no raio-X
- Retorna máscara binária + overlay colorido + área pulmonar em %
- Arquivo de pesos: `e6-ml/weights/unet_lungs.pt`

**2. Realce de Imagem (XRayEnhancer)**
- Aumenta contraste e nitidez do raio-X
- Aplica equalização adaptativa e correção de histograma
- Arquivo de pesos: `e6-ml/weights/enhancer_xray.pt`

> **Modo Demo**: se os arquivos `.pt` não existirem, os modelos operam com resultados sintéticos. O pipeline funciona normalmente para testes.

## Teste Ponta a Ponta

```bash
# Inicia todos os serviços e então:
python test_e2e.py

# Opções:
python test_e2e.py --skip-mllp   # Só testa APIs (sem Listener)
python test_e2e.py --core http://localhost:8001 --ml http://localhost:8002
```

## Variáveis de Ambiente

### Core API (`.env`)
```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/e6_core
JWT_SECRET_KEY=troque-em-producao
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
ML_ENABLED=True
ML_API_URL=http://localhost:8002/api/v1/ml/process
ML_API_TIMEOUT=30.0
APP_PORT=8001
```

### ML Service (`.env`)
```env
APP_PORT=8002
LOG_LEVEL=info
ML_API_KEY=ml-internal-key-change-in-production
```

## Estrutura de Pastas

```
sistema-medico/
├── main.py              # Listener MLLP
├── server.py            # Implementação MLLP
├── test_client.py       # Cliente de teste HL7
├── test_e2e.py          # Teste ponta a ponta
├── mock_server.py       # Mock da Core API (sem banco)
├── e6-ingest-api/       # API de ingestão HL7
│   ├── app/
│   │   ├── models.py
│   │   ├── parser.py
│   │   ├── forwarder.py
│   │   └── routes.py
│   └── docker-compose.yml
├── e6-core-api/         # API principal
│   ├── app/
│   │   ├── models/      # Patient, Exam, Result, User
│   │   ├── services/    # processor, auth, ml_client
│   │   └── api/         # auth, patients, exams, results
│   └── docker-compose.yml
├── e6-ml/               # Módulo de IA
│   ├── app/
│   │   ├── models/      # unet.py, enhancer.py
│   │   ├── services/    # preprocessor, segmentor, enhancer_service
│   │   └── api/         # ml.py
│   └── weights/         # Pesos treinados (.pt) — não versionados
└── e6-frontend/         # Interface Next.js
    ├── app/
    │   ├── login/
    │   └── (dashboard)/
    │       ├── dashboard/
    │       ├── patients/
    │       ├── exams/
    │       ├── results/
    │       └── ml/      # Análise de imagem
    ├── components/
    └── lib/api.ts
```

## Desenvolvido por

Rosandro — Sistema Médico E6
Integração HL7 v2.x com MLLP + Machine Learning para imagens médicas
