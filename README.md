# 🏥 Sistema Médico E6 — Integração HL7 v2.x + Inteligência Artificial

Sistema completo de integração de mensagens médicas com módulo de inteligência artificial para análise de imagens de raio-X. Desenvolvido para receber mensagens de equipamentos hospitalares (RIS/PACS) via protocolo HL7, processar e armazenar os dados em banco de dados relacional, e oferecer uma interface visual moderna para a equipe médica.

---

## 📋 Índice

- [Visão Geral](#visão-geral)
- [Arquitetura do Sistema](#arquitetura-do-sistema)
- [Serviços e Tecnologias](#serviços-e-tecnologias)
- [Pré-requisitos](#pré-requisitos)
- [Como Rodar o Sistema](#como-rodar-o-sistema)
- [Protocolo HL7 — Mensagens Suportadas](#protocolo-hl7--mensagens-suportadas)
- [Endpoints da API](#endpoints-da-api)
- [Módulo de IA — Análise de Raio-X](#módulo-de-ia--análise-de-raio-x)
- [Interface Visual (Frontend)](#interface-visual-frontend)
- [Teste Ponta a Ponta](#teste-ponta-a-ponta)
- [Variáveis de Ambiente](#variáveis-de-ambiente)
- [Estrutura de Pastas](#estrutura-de-pastas)
- [Resolução de Problemas](#resolução-de-problemas)

---

## Visão Geral

O **Sistema Médico E6** conecta equipamentos hospitalares (aparelhos de raio-X, sistemas RIS/PACS) a uma plataforma centralizada que:

- **Recebe** mensagens HL7 v2.x automaticamente via protocolo MLLP (padrão hospitalar)
- **Armazena** pacientes, pedidos de exame e resultados num banco de dados PostgreSQL
- **Analisa** imagens de raio-X com inteligência artificial (segmentação de pulmões + realce de imagem)
- **Exibe** tudo numa interface web profissional para médicos e técnicos

---

## Arquitetura do Sistema

```
┌─────────────────────────────────────────────────────────┐
│              EQUIPAMENTOS HOSPITALARES                   │
│              (RIS / PACS / Aparelhos)                   │
└─────────────────────┬───────────────────────────────────┘
                      │
                      │  Mensagens HL7 v2.x via MLLP
                      │  Protocolo TCP — Porta 2575
                      ▼
┌─────────────────────────────────────────────────────────┐
│                    LISTENER HL7                          │
│              main.py + server.py                        │
│   Recebe a conexão TCP, valida o envelope MLLP,         │
│   extrai a mensagem HL7 e devolve ACK (confirmação)     │
└─────────────────────┬───────────────────────────────────┘
                      │
                      │  HTTP POST (JSON)
                      ▼
┌─────────────────────────────────────────────────────────┐
│                  E6 INGEST API                           │
│           FastAPI — Porta 8000                          │
│   Salva a mensagem bruta no banco, analisa o tipo       │
│   (ORU^R01 ou ORM^O01) e encaminha para a Core API     │
│   Banco: PostgreSQL — Porta 5432                        │
└─────────────────────┬───────────────────────────────────┘
                      │
                      │  HTTP POST (JSON)
                      ▼
┌─────────────────────────────────────────────────────────┐
│                  E6 CORE API                             │
│      FastAPI + JWT Auth — Porta 8001                    │
│   Processa pacientes, exames e resultados               │
│   Chama o módulo ML quando um resultado chega           │
│   Banco: PostgreSQL — Porta 5433                        │
└──────────┬──────────────────────────┬───────────────────┘
           │                          │
           │  HTTP POST               │  REST API + JWT
           ▼                          ▼
┌──────────────────────┐   ┌──────────────────────────────┐
│   E6 ML SERVICE      │   │       E6 FRONTEND             │
│  FastAPI + PyTorch   │   │   Next.js 14 — Porta 3000    │
│  Porta 8002          │   │   Interface visual para       │
│  U-Net (pulmões)     │   │   médicos e técnicos         │
│  Enhancer (realce)   │   └──────────────────────────────┘
└──────────────────────┘
```

---

## Serviços e Tecnologias

| Serviço | Tecnologia | Porta | Função |
|---|---|---|---|
| **Listener HL7** | Python + socket TCP | 2575 | Recebe mensagens dos equipamentos via MLLP |
| **E6 Ingest API** | FastAPI + asyncpg | 8000 | Persiste e encaminha mensagens HL7 |
| **E6 Core API** | FastAPI + JWT + SQLAlchemy | 8001 | Processa pacientes, exames e resultados |
| **E6 ML Service** | FastAPI + PyTorch + U-Net | 8002 | Segmentação de pulmões e realce de raio-X |
| **E6 Frontend** | Next.js 14 + Tailwind CSS | 3000 | Interface visual para a equipe médica |
| **Banco Ingest** | PostgreSQL 16 | 5432 | Armazena mensagens HL7 brutas |
| **Banco Core** | PostgreSQL 16 | 5433 | Armazena pacientes, exames e resultados |

---

## Pré-requisitos

Antes de rodar o sistema, instale:

- **Python 3.10+** → https://www.python.org/downloads/
- **Node.js 18+** → https://nodejs.org/
- **Docker Desktop** → https://www.docker.com/products/docker-desktop/ *(necessário para o banco de dados)*

> **Dica:** Após instalar o Docker Desktop, abra-o e aguarde o ícone da baleia 🐳 aparecer na barra de tarefas antes de continuar.

---

## Como Rodar o Sistema

### Opção A — Com banco de dados real (Docker) ✅ Recomendado

**1. Suba os bancos de dados e as APIs automaticamente:**

```bash
# Ingest API + PostgreSQL (porta 5432 e 8000)
cd e6-ingest-api
copy .env.example .env
docker-compose up -d

# Core API + PostgreSQL (porta 5433 e 8001)
cd ../e6-core-api
copy .env.example .env
docker-compose up -d
```

Confirme que os 4 containers estão rodando:
```bash
docker ps
```

Você deve ver: `e6-ingest-api`, `e6-postgres`, `e6-core-api`, `e6-postgres-core`.

**2. Inicie o módulo de ML:**

```bash
cd ../e6-ml
pip install -r requirements.txt
copy .env.example .env
python main.py
```

**3. Inicie o Listener HL7:**

```bash
cd ..
pip install -r requirements.txt   # se existir
python main.py
```

**4. Inicie o Frontend:**

```bash
cd e6-frontend
npm install
npm run dev
```

Acesse: **http://localhost:3000**
Login: `admin` / `admin123`

---

### Opção B — Modo demo rápido (sem banco de dados)

Ideal para testar a interface sem configurar nada:

```bash
# Terminal 1: Mock da Core API (simula banco com dados fictícios)
python mock_server.py

# Terminal 2: ML Service
cd e6-ml && python main.py

# Terminal 3: Frontend
cd e6-frontend && npm run dev
```

Acesse: **http://localhost:3000**
Login: `admin` / `admin123`

---

## Protocolo HL7 — Mensagens Suportadas

### ORU^R01 — Resultado de Exame

Enviado pelo equipamento quando um exame é concluído (ex: raio-X processado).

```
MSH|^~\&|PACS|HOSPITAL|E6_INGEST|E6|20260101120000||ORU^R01|MSG001|P|2.3
PID|1||12345^^^HOSPITAL^MR||Silva^João||19800101|M
OBR|1|ORD001|ORD001|RX^Raio-X de Tórax PA^LOINC|||20260101120000
OBX|1|TX|IMPRESSION||Pulmões sem alterações significativas.||||||F
```

### ORM^O01 — Pedido de Exame

Enviado quando o médico solicita um novo exame para o paciente.

```
MSH|^~\&|RIS|HOSPITAL|E6_INGEST|E6|20260101120000||ORM^O01|MSG002|P|2.3
PID|1||12345^^^HOSPITAL^MR||Silva^João||19800101|M
ORC|NW|ORD002|||||||20260101120000
OBR|1|ORD002||RX^Raio-X PA^LOINC|||20260101120000
```

### Testando o envio via script

```bash
# Simula um equipamento enviando uma mensagem HL7
python test_client.py
```

---

## Endpoints da API

### Ingest API — http://localhost:8000

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/v1/health` | Status do serviço |
| `POST` | `/api/v1/hl7/ingest` | Recebe mensagem HL7 (chamado pelo Listener) |
| `GET` | `/api/v1/hl7/messages` | Lista todas as mensagens recebidas |
| `GET` | `/api/v1/hl7/messages/{control_id}` | Detalhe de uma mensagem específica |

### Core API — http://localhost:8001

| Método | Rota | Autenticação | Descrição |
|---|---|---|---|
| `POST` | `/api/v1/auth/login` | ❌ | Login — retorna token JWT |
| `GET` | `/api/v1/auth/me` | ✅ JWT | Dados do usuário logado |
| `GET` | `/api/v1/patients` | ✅ JWT | Lista pacientes (filtro por nome/unidade) |
| `GET` | `/api/v1/patients/{id}` | ✅ JWT | Detalhe do paciente + exames + resultados |
| `GET` | `/api/v1/exams` | ✅ JWT | Lista exames (filtro por status) |
| `GET` | `/api/v1/exams/{control_id}` | ✅ JWT | Detalhe de um exame |
| `GET` | `/api/v1/results` | ✅ JWT | Lista resultados (filtro por status ML) |
| `GET` | `/api/v1/results/{control_id}` | ✅ JWT | Detalhe de um resultado |
| `POST` | `/api/v1/hl7/process` | ❌ | Processa HL7 (chamado pela Ingest API) |

### ML Service — http://localhost:8002

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/v1/health` | Status do serviço |
| `GET` | `/api/v1/ml/status` | Estado dos modelos (demo ou pesos reais) |
| `POST` | `/api/v1/ml/process` | Processa imagem via JSON/base64 (chamado pela Core API) |
| `POST` | `/api/v1/ml/analyze` | Analisa imagem por upload direto (PNG/JPEG) |

> Acesse `/docs` em qualquer serviço para ver a documentação interativa. Ex: **http://localhost:8002/docs**

---

## Módulo de IA — Análise de Raio-X

O serviço `e6-ml` contém dois modelos de inteligência artificial:

### 🫁 Segmentador de Pulmões (U-Net)

Detecta e delimita automaticamente os campos pulmonares no raio-X.

- **Entrada:** imagem de raio-X em PNG ou JPEG
- **Saída:**
  - Máscara binária (branco = pulmão, preto = resto)
  - Overlay colorido (raio-X com pulmões destacados)
  - Porcentagem da área pulmonar
  - Índice de confiança do modelo

### ✨ Realce de Imagem (XRayEnhancer)

Melhora a qualidade visual do raio-X para facilitar a leitura pelo radiologista.

- **Entrada:** raio-X original (qualquer qualidade)
- **Saída:**
  - Imagem realçada com maior contraste e nitidez
  - Ganho de contraste calculado
  - Estimativa de melhoria de relação sinal/ruído (SNR)

### Modo Demo

Se os arquivos de pesos treinados (`.pt`) não estiverem presentes na pasta `e6-ml/weights/`, os modelos funcionam automaticamente em **modo demo** — gerando resultados sintéticos realistas para demonstração do pipeline completo.

Para usar modelos reais, coloque os arquivos na pasta `weights/`:
- `weights/unet_lungs.pt` — pesos do segmentador
- `weights/enhancer_xray.pt` — pesos do realce

### Ativar ML automático na Core API

Por padrão, o ML fica desativado. Para ativar, edite o `.env` da Core API:

```env
ML_ENABLED=True
ML_API_URL=http://localhost:8002/api/v1/ml/process
```

Após isso, toda vez que um resultado de exame (ORU^R01) for recebido, o ML será chamado automaticamente.

---

## Interface Visual (Frontend)

O frontend em Next.js 14 oferece 5 telas:

| Tela | URL | Descrição |
|---|---|---|
| **Login** | `/login` | Autenticação com usuário e senha |
| **Dashboard** | `/dashboard` | Visão geral com estatísticas e últimos eventos |
| **Pacientes** | `/patients` | Lista de pacientes com busca por nome |
| **Exames** | `/exams` | Lista de pedidos de exame com filtro por status |
| **Resultados** | `/results` | Laudos recebidos com filtro por status do ML |
| **Análise de Imagem** | `/ml` | Upload de raio-X e visualização da análise por IA |

---

## Teste Ponta a Ponta

O script `test_e2e.py` verifica toda a cadeia do sistema automaticamente:

```bash
# Testa todos os serviços e o fluxo completo
python test_e2e.py

# Opções disponíveis:
python test_e2e.py --skip-mllp          # Pula envio HL7, testa só as APIs
python test_e2e.py --core http://localhost:8001
python test_e2e.py --ml   http://localhost:8002
```

O script verifica:
1. ✅ Ingest API respondendo
2. ✅ Core API com login JWT funcionando
3. ✅ ML Service ativo e com modelos carregados
4. ✅ Envio de mensagem HL7 via MLLP
5. ✅ Resultado processado e salvo na Core API
6. ✅ Análise de imagem pelo ML funcionando

---

## Variáveis de Ambiente

### Ingest API — `e6-ingest-api/.env`

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/e6_ingest
CORE_API_URL=http://localhost:8001/api/v1/hl7/process
FORWARD_TO_CORE=true
APP_PORT=8000
```

### Core API — `e6-core-api/.env`

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres-core:5433/e6_core
JWT_SECRET_KEY=troque-esta-chave-em-producao
JWT_EXPIRE_MINUTES=480
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
ML_ENABLED=False
ML_API_URL=http://localhost:8002/api/v1/ml/process
ML_API_TIMEOUT=30.0
APP_PORT=8001
```

### ML Service — `e6-ml/.env`

```env
APP_PORT=8002
LOG_LEVEL=info
ML_API_KEY=ml-internal-key-change-in-production
```

---

## Estrutura de Pastas

```
sistema-medico/
│
├── main.py                    # Listener MLLP — entrada do sistema
├── server.py                  # Lógica de conexão TCP e parsing HL7
├── test_client.py             # Simula equipamento enviando HL7
├── test_e2e.py                # Teste ponta a ponta automatizado
├── mock_server.py             # Core API simulada (sem banco, para demo)
│
├── e6-ingest-api/             # Serviço de ingestão de mensagens HL7
│   ├── app/
│   │   ├── config.py          # Variáveis de ambiente
│   │   ├── database.py        # Conexão PostgreSQL assíncrona
│   │   ├── models.py          # Tabela HL7Message
│   │   ├── parser.py          # Interpreta mensagens HL7
│   │   ├── forwarder.py       # Encaminha para Core API
│   │   ├── routes.py          # Endpoints da API
│   │   └── schemas.py         # Modelos Pydantic
│   ├── main.py
│   ├── requirements.txt
│   └── docker-compose.yml
│
├── e6-core-api/               # API principal com autenticação
│   ├── app/
│   │   ├── models/
│   │   │   ├── user.py        # Usuários e roles (admin/médico/técnico)
│   │   │   ├── patient.py     # Pacientes
│   │   │   ├── exam.py        # Pedidos de exame
│   │   │   └── result.py      # Resultados e status do ML
│   │   ├── services/
│   │   │   ├── auth.py        # JWT, hash de senha, login
│   │   │   ├── processor.py   # Processa ORU^R01 e ORM^O01
│   │   │   └── ml_client.py   # Chama o ML Service
│   │   └── api/
│   │       ├── auth.py        # Rota de login
│   │       ├── patients.py    # CRUD de pacientes
│   │       ├── exams.py       # Listagem de exames
│   │       ├── results.py     # Listagem de resultados
│   │       └── ingest.py      # Recebe dados da Ingest API
│   ├── main.py
│   ├── requirements.txt
│   └── docker-compose.yml
│
├── e6-ml/                     # Módulo de inteligência artificial
│   ├── app/
│   │   ├── models/
│   │   │   ├── unet.py        # Arquitetura U-Net para segmentação
│   │   │   └── enhancer.py    # Modelo de realce de imagem
│   │   ├── services/
│   │   │   ├── preprocessor.py    # Converte imagens para tensor
│   │   │   ├── segmentor.py       # Executa a segmentação
│   │   │   └── enhancer_service.py # Executa o realce
│   │   └── api/
│   │       └── ml.py          # Endpoints /process e /analyze
│   ├── weights/               # Pesos dos modelos treinados (.pt)
│   ├── main.py
│   ├── requirements.txt
│   └── docker-compose.yml
│
└── e6-frontend/               # Interface visual Next.js 14
    ├── app/
    │   ├── login/             # Tela de login
    │   └── (dashboard)/
    │       ├── dashboard/     # Visão geral
    │       ├── patients/      # Lista e detalhe de pacientes
    │       ├── exams/         # Lista de exames
    │       ├── results/       # Lista de resultados com laudos
    │       └── ml/            # Análise de imagem por IA
    ├── components/
    │   ├── Sidebar.tsx        # Menu lateral de navegação
    │   ├── Header.tsx         # Cabeçalho das páginas
    │   ├── Badge.tsx          # Badges de status (exame, ML)
    │   └── StatCard.tsx       # Cards de estatística
    ├── lib/api.ts             # Funções de chamada à API
    └── types/index.ts         # Tipos TypeScript
```

---

## Resolução de Problemas

### Docker não está rodando
Abra o Docker Desktop pelo menu Iniciar e aguarde o ícone 🐳 parar de se mover na barra de tarefas.

### "Failed to fetch" no login do frontend
Verifique se a Core API está rodando: `docker ps` deve mostrar `e6-core-api` com status `Up`. Se não estiver, use o modo demo: `python mock_server.py`.

### Core API reiniciando em loop
Verifique os logs: `docker logs e6-core-api`. Se o erro mencionar `bcrypt`, confirme que o `requirements.txt` contém `bcrypt==4.0.1` e reconstrua: `docker-compose up -d --build`.

### Erro de `cd` com parênteses no PowerShell
Use aspas nos caminhos com parênteses:
```powershell
git add "e6-frontend/app/(dashboard)/ml/page.tsx"
```

### ML em modo demo
O serviço ML funciona sem pesos treinados. Para ver `demo_mode: false`, adicione os arquivos `unet_lungs.pt` e `enhancer_xray.pt` na pasta `e6-ml/weights/`.

---

## Desenvolvido por

**Rosandro** — Sistema Médico E6

Integração HL7 v2.x com MLLP + Machine Learning para análise de imagens médicas.
