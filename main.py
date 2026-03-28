"""
Ponto de entrada do Listener HL7/MLLP.
Configuração via variáveis de ambiente (ver .env.example).
"""

import asyncio
import os

from server import HL7MLLPListener


def main() -> None:
    listener = HL7MLLPListener(
        host=os.getenv("LISTENER_HOST", "0.0.0.0"),
        port=int(os.getenv("LISTENER_PORT", "2575")),
        ingest_url=os.getenv(
            "INGEST_URL",
            "http://localhost:8000/api/v1/hl7/ingest",
        ),
        forward_timeout=float(os.getenv("FORWARD_TIMEOUT", "10.0")),
    )
    asyncio.run(listener.start())


if __name__ == "__main__":
    main()
