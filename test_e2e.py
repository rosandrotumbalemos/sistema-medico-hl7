"""
test_e2e.py — Teste ponta a ponta do Sistema Médico E6

Simula o fluxo completo:
  1. Envia mensagem HL7 ORU^R01 via MLLP (porta 2575) → Listener
  2. Listener encaminha para Ingest API (porta 8000)
  3. Ingest API encaminha para Core API (porta 8001)
  4. Core API (se ML_ENABLED=True) chama ML Service (porta 8002)
  5. Verifica cada etapa e mostra o resultado final

Como usar:
  python test_e2e.py

  Opções:
    --host   HOST_DO_LISTENER   (padrão: 127.0.0.1)
    --port   PORTA_MLLP         (padrão: 2575)
    --core   URL_CORE_API       (padrão: http://localhost:8001)
    --ml     URL_ML_API         (padrão: http://localhost:8002)
    --skip-mllp                 Pula o envio MLLP, só testa as APIs
"""

import argparse
import socket
import struct
import time
import sys
import json
from datetime import datetime

try:
    import requests
except ImportError:
    print("❌ Instale o 'requests': pip install requests")
    sys.exit(1)

# ── Configurações padrão ──────────────────────────────────────────────────────

MLLP_HOST = "127.0.0.1"
MLLP_PORT = 2575
CORE_URL  = "http://localhost:8001"
ML_URL    = "http://localhost:8002"

# Caracteres MLLP
MLLP_START = b"\x0b"
MLLP_END   = b"\x1c\x0d"

# ── Mensagem HL7 de teste ─────────────────────────────────────────────────────

def build_hl7_message(control_id: str, patient_id: str = "TESTE001") -> str:
    """Constrói uma mensagem ORU^R01 realista para testes."""
    now = datetime.now().strftime("%Y%m%d%H%M%S")
    return (
        f"MSH|^~\\&|PACS_TESTE|HOSPITAL_TESTE|E6_INGEST|E6|{now}||ORU^R01|{control_id}|P|2.3\r"
        f"PID|1||{patient_id}^^^HOSPITAL^MR||Silva^Maria^Teste||19850315|F|||Rua Teste 123^^Sao Paulo^SP^01000-000^BR\r"
        f"OBR|1|{control_id}|{control_id}|RX^Raio-X de Tórax PA^LOINC|||{now}|||||||{now}||||||{now}|||F\r"
        f"OBX|1|TX|IMPRESSION^Impressão Diagnóstica^LOINC||Pulmões sem evidência de processo pneumônico agudo. "
        f"Área cardíaca dentro dos limites normais. Seios costofrênicos livres.||||||F|||{now}\r"
    )


# ── Envio MLLP ────────────────────────────────────────────────────────────────

def send_mllp(host: str, port: int, message: str, timeout: int = 10) -> bool:
    """Envia mensagem HL7 via MLLP e aguarda ACK."""
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            data = MLLP_START + message.encode("utf-8") + MLLP_END
            sock.sendall(data)

            # Aguarda ACK
            ack = b""
            sock.settimeout(timeout)
            try:
                while True:
                    chunk = sock.recv(1024)
                    if not chunk:
                        break
                    ack += chunk
                    if MLLP_END in ack:
                        break
            except socket.timeout:
                pass

            ack_text = ack.decode("utf-8", errors="ignore")
            if "AA" in ack_text:
                return True
            else:
                print(f"     ACK recebido (sem AA): {ack_text[:100]}")
                return False

    except ConnectionRefusedError:
        print(f"   ❌ Listener não está rodando em {host}:{port}")
        return False
    except Exception as e:
        print(f"   ❌ Erro MLLP: {e}")
        return False


# ── Verificações de API ───────────────────────────────────────────────────────

def check_ingest_api(base: str = "http://localhost:8000") -> bool:
    try:
        r = requests.get(f"{base}/api/v1/health", timeout=5)
        ok = r.status_code == 200
        print(f"   Ingest API ({base}): {'✅ OK' if ok else f'❌ HTTP {r.status_code}'}")
        return ok
    except Exception as e:
        print(f"   Ingest API: ❌ {e}")
        return False


def check_core_api(base: str, username: str = "admin", password: str = "admin123"):
    """Verifica Core API e retorna token JWT."""
    try:
        r = requests.post(
            f"{base}/api/v1/auth/login",
            json={"username": username, "password": password},
            timeout=5,
        )
        if r.status_code == 200:
            token = r.json().get("access_token")
            print(f"   Core API ({base}): ✅ OK — login como '{username}'")
            return token
        else:
            print(f"   Core API: ❌ HTTP {r.status_code}")
            return None
    except Exception as e:
        print(f"   Core API: ❌ {e}")
        return None


def check_ml_api(base: str) -> bool:
    try:
        r = requests.get(f"{base}/api/v1/health", timeout=5)
        ok = r.status_code == 200
        if ok:
            # Verifica status dos modelos
            st = requests.get(f"{base}/api/v1/ml/status", timeout=5).json()
            seg_demo = st.get("segmentor", {}).get("demo_mode", True)
            enh_demo = st.get("enhancer", {}).get("demo_mode", True)
            mode = "DEMO" if (seg_demo or enh_demo) else "REAL (com pesos treinados)"
            print(f"   ML Service ({base}): ✅ OK — modo {mode}")
        else:
            print(f"   ML Service: ❌ HTTP {r.status_code}")
        return ok
    except Exception as e:
        print(f"   ML Service: ❌ {e}")
        return False


def get_result_from_core(base: str, token: str, control_id: str, max_wait: int = 15):
    """Aguarda o resultado aparecer na Core API (polling)."""
    headers = {"Authorization": f"Bearer {token}"}
    for i in range(max_wait):
        time.sleep(1)
        try:
            r = requests.get(f"{base}/api/v1/results", headers=headers, params={"limit": 50}, timeout=5)
            if r.status_code == 200:
                for result in r.json():
                    if result.get("control_id") == control_id:
                        return result
        except Exception:
            pass
        print(f"   Aguardando resultado na Core API... ({i+1}/{max_wait}s)", end="\r")
    print()
    return None


def test_ml_analyze_directly(base: str):
    """Testa o endpoint de análise de imagem diretamente."""
    import io
    from PIL import Image
    import numpy as np

    # Cria um raio-X sintético simples
    arr = np.zeros((256, 256), dtype=np.uint8)
    arr[60:196, 40:90]  = 60   # Pulmão esquerdo
    arr[60:196, 166:216] = 60  # Pulmão direito
    arr[60:196, 105:151] = 120 # Mediastino

    buf = io.BytesIO()
    Image.fromarray(arr, mode="L").save(buf, format="PNG")
    buf.seek(0)

    try:
        r = requests.post(
            f"{base}/api/v1/ml/analyze",
            files={"file": ("test_xray.png", buf, "image/png")},
            timeout=30,
        )
        if r.status_code == 200:
            data = r.json()
            seg = data.get("segmentation", {})
            enh = data.get("enhancement", {})
            print(f"   Analyze direto: ✅ OK")
            print(f"     Segmentação — área pulmonar: {seg.get('lung_area_pct', 0):.1f}%  "
                  f"confiança: {seg.get('confidence', 0):.3f}")
            print(f"     Realce — ganho contraste: {enh.get('contrast_gain', 0):.3f}×  "
                  f"SNR: {enh.get('snr_gain', 0):.3f}×")
            return True
        else:
            print(f"   Analyze direto: ❌ HTTP {r.status_code}")
            return False
    except Exception as e:
        print(f"   Analyze direto: ❌ {e}")
        return False


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Teste E2E do Sistema Médico E6")
    parser.add_argument("--host",      default=MLLP_HOST)
    parser.add_argument("--port",      default=MLLP_PORT, type=int)
    parser.add_argument("--core",      default=CORE_URL)
    parser.add_argument("--ml",        default=ML_URL)
    parser.add_argument("--skip-mllp", action="store_true")
    args = parser.parse_args()

    print("\n" + "═" * 60)
    print("  🏥  TESTE PONTA A PONTA — Sistema Médico E6")
    print("═" * 60 + "\n")

    results = {}
    control_id = f"E2E{int(time.time())}"

    # ── Etapa 1: Verificar serviços ────────────────────────────────────────
    print("▶ ETAPA 1 — Verificando serviços disponíveis")
    results["ingest"]  = check_ingest_api()
    token              = check_core_api(args.core)
    results["core"]    = token is not None
    results["ml"]      = check_ml_api(args.ml)
    print()

    # ── Etapa 2: Envio MLLP ───────────────────────────────────────────────
    if not args.skip_mllp:
        print(f"▶ ETAPA 2 — Enviando ORU^R01 via MLLP ({args.host}:{args.port})")
        msg = build_hl7_message(control_id, "TESTE001")
        ok  = send_mllp(args.host, args.port, msg)
        results["mllp"] = ok
        if ok:
            print(f"   ✅ Mensagem enviada — control_id: {control_id}")
        print()
    else:
        print("▶ ETAPA 2 — Envio MLLP ignorado (--skip-mllp)\n")
        results["mllp"] = None

    # ── Etapa 3: Verificar na Core API ────────────────────────────────────
    if token and results.get("mllp"):
        print("▶ ETAPA 3 — Aguardando processamento na Core API")
        result = get_result_from_core(args.core, token, control_id, max_wait=20)
        if result:
            ml_status = result.get("ml_status", "desconhecido")
            print(f"   ✅ Resultado encontrado na Core API")
            print(f"     Paciente: {result.get('patient_id', '—')}")
            print(f"     Exam: {result.get('exam_type_description', '—')}")
            print(f"     ML Status: {ml_status}")
            if result.get("ml_result"):
                seg = result["ml_result"].get("segmentation", {})
                print(f"     Área pulmonar: {seg.get('lung_area_pct', '—')}%")
            results["result_found"] = True
        else:
            print("   ⚠️  Resultado não encontrado (verifique se o Listener está rodando)")
            results["result_found"] = False
        print()
    else:
        print("▶ ETAPA 3 — Verificação da Core API ignorada\n")

    # ── Etapa 4: Teste direto do ML ───────────────────────────────────────
    if results["ml"]:
        print("▶ ETAPA 4 — Testando ML Service diretamente (POST /analyze)")
        try:
            results["ml_analyze"] = test_ml_analyze_directly(args.ml)
        except ImportError:
            print("   ⚠️  Pillow/numpy não instalado — instale com: pip install Pillow numpy")
            results["ml_analyze"] = None
        print()

    # ── Resumo ─────────────────────────────────────────────────────────────
    print("═" * 60)
    print("  📊  RESUMO DO TESTE")
    print("═" * 60)

    checks = [
        ("Ingest API (8000)",     results.get("ingest")),
        ("Core API (8001)",       results.get("core")),
        ("ML Service (8002)",     results.get("ml")),
        ("Envio MLLP",            results.get("mllp")),
        ("Resultado na Core API", results.get("result_found")),
        ("ML /analyze",          results.get("ml_analyze")),
    ]

    for label, status in checks:
        if status is True:
            icon = "✅"
        elif status is False:
            icon = "❌"
        else:
            icon = "⏭️ "
        print(f"  {icon}  {label}")

    all_ok = all(v for v in results.values() if v is not None)
    print()
    if all_ok:
        print("  🎉  Todos os testes passaram! Pipeline funcionando de ponta a ponta.\n")
    else:
        print("  ⚠️   Alguns serviços não estão disponíveis.")
        print("       Verifique se todos os serviços estão rodando e tente novamente.\n")


if __name__ == "__main__":
    main()
