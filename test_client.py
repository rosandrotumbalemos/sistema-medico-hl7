"""
Cliente de teste MLLP — simula um RIS/PACS enviando uma mensagem HL7 ORU^R01.

Uso:
    python test_client.py
    python test_client.py --host 192.168.1.10 --port 2575
"""

import argparse
import asyncio

MLLP_VT = b"\x0b"
MLLP_FS = b"\x1c"
MLLP_CR = b"\x0d"

# Mensagem ORU^R01 de exemplo — laudo de exame de imagem
SAMPLE_ORU = (
    "MSH|^~\\&|RIS_TEST|HOSPITAL|E6|SISTEMA|20240101120000||ORU^R01|MSG001|P|2.5\r"
    "PID|1||PAC123456^^^HOSPITAL||Silva^João||19800315|M|||Rua das Flores, 100^^São Paulo^SP^01310-100^BR\r"
    "OBR|1||EXA789|RX-TORAX^Radiografia de Tórax|||20240101110000|||||||||||20240101115500|||F\r"
    "OBX|1|ST|ACHADO||Pulmões sem consolidações. Seios costofrênicos livres. "
    "Mediastino sem alargamento. Coração de dimensões normais.||N|||F|||20240101115500\r"
)


async def send_message(host: str, port: int) -> None:
    print(f"\nConectando ao Listener em {host}:{port}...")
    reader, writer = await asyncio.open_connection(host, port)
    print("Conexão estabelecida.\n")

    frame = MLLP_VT + SAMPLE_ORU.encode("utf-8") + MLLP_FS + MLLP_CR
    writer.write(frame)
    await writer.drain()
    print("Mensagem HL7 enviada:")
    print("─" * 60)
    print(SAMPLE_ORU.replace("\r", "\n"))
    print("─" * 60)

    response = await reader.read(4096)

    terminator = MLLP_FS + MLLP_CR
    ack_raw = response.lstrip(MLLP_VT)
    end_idx = ack_raw.find(terminator)
    ack_text = ack_raw[:end_idx].decode("utf-8") if end_idx >= 0 else ack_raw.decode("utf-8")

    print("\nACK recebido:")
    print("─" * 60)
    print(ack_text.replace("\r", "\n"))
    print("─" * 60)

    if "MSA|AA" in ack_text:
        print("\n✓ ACK AA — Mensagem aceita com sucesso.")
    elif "MSA|AE" in ack_text:
        print("\n✗ ACK AE — Mensagem aceita mas erro na aplicação (E6 API indisponível?).")
    elif "MSA|AR" in ack_text:
        print("\n✗ ACK AR — Mensagem rejeitada (frame inválido).")

    writer.close()
    await writer.wait_closed()


def main() -> None:
    parser = argparse.ArgumentParser(description="Cliente de teste MLLP")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=2575)
    args = parser.parse_args()

    asyncio.run(send_message(args.host, args.port))


if __name__ == "__main__":
    main()
