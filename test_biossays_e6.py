"""
test_biossays_e6.py — Simulador do Biossays E6

Envia mensagens HL7 no formato exato do manual do Biossays E6:
  - OUL^R22 : Resultado de exame (potássio, cloro, etc.)
  - OML^O33 : Pedido de exame enviado ao equipamento
  - TSREQ   : Equipamento consulta pedidos pendentes

Como usar:
  python test_biossays_e6.py
  python test_biossays_e6.py --tipo resultado
  python test_biossays_e6.py --tipo pedido
  python test_biossays_e6.py --tipo consulta
  python test_biossays_e6.py --host 127.0.0.1 --port 2575
"""

import argparse
import socket
import time
from datetime import datetime

# Delimitadores MLLP
MLLP_START = b"\x0b"
MLLP_END   = b"\x1c\x0d"


def enviar_mllp(host: str, port: int, mensagem: str, timeout: int = 10) -> str:
    """Envia mensagem HL7 via MLLP e retorna o ACK recebido."""
    with socket.create_connection((host, port), timeout=timeout) as sock:
        frame = MLLP_START + mensagem.encode("utf-8") + MLLP_END
        sock.sendall(frame)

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

        return ack.decode("utf-8", errors="ignore")


def montar_oul_r22(sample_id: str, control_id: str) -> str:
    """
    OUL^R22 — Resultado de exame do Biossays E6
    Baseado no exemplo real do manual (seção 1.3.5.3)
    """
    now = datetime.now().strftime("%Y%m%d%H%M%S")
    return (
        f"MSH|^~\\&|Biossays E6||LIS||{now}||OUL^R22|{control_id}|P|2.5|||NE|NE||UTF-8\r"
        f"SPM|1|{sample_id}^^^^||0|||||||P|||||||\r"
        f"ORC|NW||||||0||{now}|||\r"
        f"OBR|1|||K\r"
        f"OBX|1||K||4.02|mmol/L|3.5 to 5.2|N|||F|||{now}||||Module1^Biossays E6||0|0\r"
        f"NTE|1\r"
    )


def montar_oul_r22_multiplo(sample_id: str, control_id: str) -> str:
    """
    OUL^R22 com múltiplos exames (K e Cl na mesma amostra)
    """
    now = datetime.now().strftime("%Y%m%d%H%M%S")
    return (
        f"MSH|^~\\&|Biossays E6||LIS||{now}||OUL^R22|{control_id}|P|2.5|||NE|NE||UTF-8\r"
        f"SPM|1|{sample_id}^^^^||0|||||||P|||||||\r"
        f"ORC|NW||||||0||{now}|||\r"
        f"OBR|1|||K\r"
        f"OBX|1||K||4.02|mmol/L|3.5 to 5.2|N|||F|||{now}||||Module1^Biossays E6||0|0\r"
        f"NTE|1\r"
        f"OBR|2|||Cl\r"
        f"OBX|2||Cl||102|mmol/L|98 to 107|N|||F|||{now}||||Module1^Biossays E6||0|0\r"
        f"NTE|2\r"
    )


def montar_oml_o33(sample_id: str, control_id: str) -> str:
    """
    OML^O33 — Pedido de exame enviado ao Biossays E6
    Baseado no exemplo do manual (seção 1.3.5.1)
    """
    now = datetime.now().strftime("%Y%m%d%H%M%S")
    return (
        f"MSH|^~\\&|LIS||Biossays E6||{now}||OML^O33|{control_id}|P|2.5|||NE|NE||UTF-8\r"
        f"PID|1|||||||||||||||||||||||||||||||||||||^\r"
        f"SPM|1|{sample_id}^^^^0|||||||||P|||^^^|||||\r"
        f"ORC|NW||||||N|||||\r"
        f"OBR|1|||K^\r"
        f"OBR|2|||Cl^\r"
    )


def montar_tsreq(sample_id: str, control_id: str) -> str:
    """
    TSREQ — Equipamento consulta pedidos no LIS
    Baseado no exemplo do manual (seção 1.3.5.2)
    """
    now = datetime.now().strftime("%Y%m%d%H%M%S")
    return (
        f"MSH|^~\\&|Biossays E6||LIS||{now}||TSREQ|{control_id}|P|2.5|||NE|NE||UTF-8\r"
        f"QPD|TSREQ||{sample_id}^^^|0\r"
        f"RCP|I||R|\r"
    )


def main():
    parser = argparse.ArgumentParser(description="Simulador Biossays E6 — Teste HL7")
    parser.add_argument("--host",   default="127.0.0.1")
    parser.add_argument("--port",   default=2575, type=int)
    parser.add_argument("--tipo",   default="resultado",
                        choices=["resultado", "resultado-multiplo", "pedido", "consulta", "todos"])
    parser.add_argument("--sample", default=None, help="Sample ID (padrão: gerado automaticamente)")
    args = parser.parse_args()

    ts        = int(time.time())
    sample_id = args.sample or f"E6{ts}"

    print(f"\n{'═'*60}")
    print(f"  🔬  Simulador Biossays E6 — HL7 via MLLP")
    print(f"  Host: {args.host}:{args.port}")
    print(f"  Sample ID: {sample_id}")
    print(f"{'═'*60}\n")

    testes = []

    if args.tipo in ("resultado", "todos"):
        testes.append(("OUL^R22 (resultado simples)", montar_oul_r22(sample_id, f"R{ts}")))

    if args.tipo in ("resultado-multiplo", "todos"):
        testes.append(("OUL^R22 (K + Cl)", montar_oul_r22_multiplo(sample_id, f"R{ts}M")))

    if args.tipo in ("pedido", "todos"):
        testes.append(("OML^O33 (pedido)", montar_oml_o33(sample_id, f"P{ts}")))

    if args.tipo in ("consulta", "todos"):
        testes.append(("TSREQ (consulta)", montar_tsreq(sample_id, f"Q{ts}")))

    for nome, mensagem in testes:
        print(f"▶ Enviando: {nome}")
        print(f"  Mensagem (primeiros 200 chars):")
        print(f"  {mensagem[:200].replace(chr(13), ' | ')}")

        try:
            ack = enviar_mllp(args.host, args.port, mensagem)
            if "AA" in ack:
                print(f"  ✅ ACK recebido: Application Accept (AA)\n")
            elif "AE" in ack:
                print(f"  ⚠️  ACK recebido: Application Error (AE)\n")
            elif "AR" in ack:
                print(f"  ❌ ACK recebido: Application Reject (AR)\n")
            else:
                print(f"  ❓ Resposta inesperada: {ack[:100]}\n")
        except ConnectionRefusedError:
            print(f"  ❌ Listener não está rodando em {args.host}:{args.port}")
            print(f"     Inicie com: python main.py\n")
        except Exception as e:
            print(f"  ❌ Erro: {e}\n")

        time.sleep(0.5)  # Pausa entre mensagens

    print("Teste concluído.")
    print(f"Verifique os resultados em: http://localhost:3000/results\n")


if __name__ == "__main__":
    main()
