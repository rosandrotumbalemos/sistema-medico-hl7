"""
Listener HL7/MLLP — Componente E6 (entrada)
Protocolo: Minimal Lower Layer Protocol (MLLP / HLLP)
Porta padrão: 2575
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

import httpx
import hl7

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("hl7.listener")

# Delimitadores MLLP (RFC padrão HL7 v2)
MLLP_VT = b"\x0b"       # Vertical Tab — início do bloco
MLLP_FS = b"\x1c"       # File Separator — fim do conteúdo
MLLP_CR = b"\x0d"       # Carriage Return — fim do bloco


class HL7MLLPListener:
    """
    Servidor TCP assíncrono que recebe mensagens HL7 v2.x encapsuladas em MLLP,
    envia ACK conforme o padrão e encaminha o payload ao E6 Ingest API.
    """

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 2575,
        ingest_url: str = "http://localhost:8000/api/v1/hl7/ingest",
        forward_timeout: float = 10.0,
    ):
        self.host = host
        self.port = port
        self.ingest_url = ingest_url
        self.forward_timeout = forward_timeout

    # ──────────────────────────────────────────────────
    # Ciclo de vida do servidor
    # ──────────────────────────────────────────────────

    async def start(self) -> None:
        server = await asyncio.start_server(
            self._handle_connection, self.host, self.port
        )
        addresses = ", ".join(str(s.getsockname()) for s in server.sockets)
        logger.info(f"Listener HL7/MLLP ativo em {addresses}")

        async with server:
            await server.serve_forever()

    # ──────────────────────────────────────────────────
    # Gerenciamento de conexão TCP
    # ──────────────────────────────────────────────────

    async def _handle_connection(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        peer = writer.get_extra_info("peername")
        logger.info(f"Conexão recebida de {peer}")

        try:
            while True:
                raw = await self._read_mllp_frame(reader)
                if raw is None:
                    logger.info(f"Conexão encerrada por {peer}")
                    break

                message = self._parse_hl7(raw)

                if message is None:
                    logger.warning("Frame inválido — enviando ACK de rejeição (AR)")
                    await self._write_mllp_frame(writer, self._build_nack("UNKNOWN"))
                    continue

                ctrl_id    = self._field(message, "MSH", 10)
                # MSH-9 pode ser "OUL^R22", "ORM^O01", "TSREQ", etc.
                # Separamos tipo e evento para enviar corretamente ao Ingest API
                msh9       = self._field(message, "MSH", 9)
                if "^" in msh9:
                    msg_type, event = msh9.split("^", 1)
                else:
                    msg_type, event = msh9, ""   # TSREQ, RSREQ não têm evento
                patient_id = self._field(message, "PID", 3)

                logger.info(
                    f"Mensagem recebida | Tipo: {msg_type} | "
                    f"Ctrl: {ctrl_id} | Paciente: {patient_id}"
                )

                success = await self._forward_to_ingest(raw, msg_type, event, ctrl_id, patient_id)
                ack = self._build_ack(ctrl_id, accepted=success)
                await self._write_mllp_frame(writer, ack)

        except asyncio.IncompleteReadError:
            logger.warning(f"Leitura interrompida — {peer} encerrou a conexão abruptamente")
        except Exception as exc:
            logger.error(f"Erro inesperado na conexão {peer}: {exc}", exc_info=True)
        finally:
            writer.close()
            await writer.wait_closed()

    # ──────────────────────────────────────────────────
    # Leitura e escrita de frames MLLP
    # ──────────────────────────────────────────────────

    async def _read_mllp_frame(
        self, reader: asyncio.StreamReader
    ) -> Optional[bytes]:
        """
        Aguarda o byte VT de início e lê até encontrar o terminador FS+CR.
        Retorna os bytes do payload HL7 (sem os delimitadores MLLP).
        """
        # Descarta bytes até encontrar o VT de início
        while True:
            byte = await reader.read(1)
            if not byte:
                return None
            if byte == MLLP_VT:
                break

        buffer = bytearray()
        terminator = MLLP_FS + MLLP_CR

        while True:
            chunk = await reader.read(4096)
            if not chunk:
                return None
            buffer.extend(chunk)
            idx = buffer.find(terminator)
            if idx >= 0:
                return bytes(buffer[:idx])

    async def _write_mllp_frame(
        self, writer: asyncio.StreamWriter, message: str
    ) -> None:
        """Envia uma mensagem HL7 encapsulada em frame MLLP."""
        frame = MLLP_VT + message.encode("utf-8") + MLLP_FS + MLLP_CR
        writer.write(frame)
        await writer.drain()

    # ──────────────────────────────────────────────────
    # Parsing HL7
    # ──────────────────────────────────────────────────

    def _parse_hl7(self, raw: bytes) -> Optional[hl7.Message]:
        try:
            text = raw.decode("utf-8").replace("\n", "\r")
            return hl7.parse(text)
        except Exception as exc:
            logger.error(f"Falha ao parsear HL7: {exc}")
            return None

    def _field(self, message: hl7.Message, segment: str, index: int) -> str:
        """Extrai um campo de segmento HL7 sem lançar exceção."""
        try:
            return str(message.segment(segment)[index]).strip()
        except Exception:
            return ""

    # ──────────────────────────────────────────────────
    # Construção de ACK
    # ──────────────────────────────────────────────────

    def _build_ack(self, ctrl_id: str, accepted: bool = True) -> str:
        """
        Constrói ACK HL7 conforme MSH / MSA.
        AA = Application Accept  |  AE = Application Error
        """
        now  = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        code = "AA" if accepted else "AE"
        return (
            f"MSH|^~\\&|E6_LISTENER||SOURCE||{now}||ACK|ACK{now}|P|2.5\r"
            f"MSA|{code}|{ctrl_id}\r"
        )

    def _build_nack(self, ctrl_id: str) -> str:
        """AR = Application Reject — frame MLLP mal formado."""
        now = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        return (
            f"MSH|^~\\&|E6_LISTENER||SOURCE||{now}||ACK|ACK{now}|P|2.5\r"
            f"MSA|AR|{ctrl_id}\r"
        )

    # ──────────────────────────────────────────────────
    # Encaminhamento ao E6 Ingest API
    # ──────────────────────────────────────────────────

    async def _forward_to_ingest(
        self,
        raw: bytes,
        msg_type: str,
        event: str,
        ctrl_id: str,
        patient_id: str,
    ) -> bool:
        """
        Encaminha o payload HL7 ao E6 Ingest API via HTTP POST.
        Retorna True em caso de sucesso, False caso contrário.
        O ACK ao RIS/PACS é enviado independentemente do resultado.
        """
        payload = {
            "raw":        raw.decode("utf-8"),
            "msg_type":   msg_type,       # ex: "OUL", "OML", "ORU", "TSREQ"
            "event":      event,          # ex: "R22", "O33", "R01" (vazio para TSREQ/RSREQ)
            "control_id": ctrl_id,
            "patient_id": patient_id or None,
        }

        try:
            async with httpx.AsyncClient(timeout=self.forward_timeout) as client:
                resp = await client.post(self.ingest_url, json=payload)
                resp.raise_for_status()
                logger.info(f"Encaminhado ao E6 — ctrl_id={ctrl_id} status={resp.status_code}")
                return True

        except httpx.HTTPStatusError as exc:
            logger.error(f"E6 Ingest API retornou erro {exc.response.status_code} — ctrl_id={ctrl_id}")
            return False
        except httpx.RequestError as exc:
            logger.warning(
                f"E6 Ingest API indisponível ({exc}) — mensagem {ctrl_id} recebida mas não encaminhada"
            )
            return False
