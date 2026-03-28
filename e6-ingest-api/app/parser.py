"""
parser.py — Interpretador de mensagens HL7

Recebe a mensagem HL7 bruta e extrai os campos importantes
de forma organizada, de acordo com o tipo de mensagem.

HL7 funciona com segmentos separados por quebra de linha (\r).
Cada segmento tem campos separados por pipe (|) e componentes por (^).
Exemplo de campo composto: "JOAO^SILVA" → componente 1 = "JOAO", componente 2 = "SILVA"
"""

import logging
from datetime import datetime
from typing import Any, Dict, Optional

import hl7

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Utilitários de extração segura
# ---------------------------------------------------------------------------

def _field(msg: hl7.Message, segment: str, index: int, default: str = "") -> str:
    """Extrai um campo de um segmento HL7 com segurança."""
    try:
        return str(msg.segment(segment)[index]).strip() or default
    except Exception:
        return default


def _component(msg: hl7.Message, segment: str, index: int, comp: int, default: str = "") -> str:
    """
    Extrai um componente específico de um campo composto.
    Ex: campo "JOAO^SILVA^DR" com comp=2 retorna "SILVA".
    """
    try:
        raw = str(msg.segment(segment)[index])
        parts = raw.split("^")
        return parts[comp - 1].strip() if len(parts) >= comp else default
    except Exception:
        return default


def _parse_datetime(raw: str) -> Optional[datetime]:
    """
    Converte data/hora no formato HL7 (YYYYMMDDHHMMSS) para datetime Python.
    Aceita formatos parciais: só data, data+hora, data+hora+segundos.
    """
    raw = (raw or "").strip()
    for fmt, length in [
        ("%Y%m%d%H%M%S", 14),
        ("%Y%m%d%H%M", 12),
        ("%Y%m%d", 8),
    ]:
        try:
            return datetime.strptime(raw[:length], fmt)
        except (ValueError, Exception):
            continue
    return None


# ---------------------------------------------------------------------------
# Função principal de parsing
# ---------------------------------------------------------------------------

def parse_hl7_message(raw: str) -> Dict[str, Any]:
    """
    Interpreta uma mensagem HL7 bruta e retorna um dicionário com:
    - Campos comuns a qualquer mensagem (remetente, paciente, data)
    - Campos específicos por tipo de mensagem (em 'details')

    Retorna um dict vazio em caso de erro de parsing.
    """
    result: Dict[str, Any] = {
        "sending_application": None,
        "sending_facility": None,
        "message_datetime": None,
        "patient_id": None,
        "patient_name": None,
        "details": {},
    }

    try:
        # Normaliza separadores de linha (HL7 usa \r, às vezes vem \n)
        normalized = raw.strip().replace("\n", "\r")
        msg = hl7.parse(normalized)

        # --- MSH: Cabeçalho da mensagem ---
        result["sending_application"] = _field(msg, "MSH", 3)
        result["sending_facility"] = _field(msg, "MSH", 4)
        result["message_datetime"] = _parse_datetime(_field(msg, "MSH", 7))

        # --- PID: Identificação do paciente ---
        # PID-3: ID do paciente (campo composto, ex: "12345^^^HOSPITAL^MR" → pegamos só "12345")
        result["patient_id"] = _component(msg, "PID", 3, 1) or _field(msg, "PID", 3)
        # PID-5: Nome no formato "SOBRENOME^NOME"
        sobrenome = _component(msg, "PID", 5, 1)
        nome = _component(msg, "PID", 5, 2)
        if sobrenome or nome:
            result["patient_name"] = f"{sobrenome}, {nome}".strip(", ")

        # --- Campos específicos por tipo de mensagem ---
        msg_type = _component(msg, "MSH", 9, 1)
        event = _component(msg, "MSH", 9, 2)

        if msg_type == "ORU" and event == "R01":
            result["details"] = _parse_oru_r01(msg)
        elif msg_type == "ORM" and event == "O01":
            result["details"] = _parse_orm_o01(msg)

    except Exception as e:
        logger.warning(f"Falha ao interpretar mensagem HL7: {e}")

    return result


# ---------------------------------------------------------------------------
# Parsers específicos por tipo de mensagem
# ---------------------------------------------------------------------------

def _parse_oru_r01(msg: hl7.Message) -> Dict[str, Any]:
    """
    ORU^R01 — Resultado de exame (laudo de imagem, por exemplo).

    Segmentos relevantes:
    - OBR: Informações sobre o pedido/exame realizado
    - OBX: O resultado em si (os achados, o laudo)
    """
    details: Dict[str, Any] = {}
    try:
        # OBR — Order/Observation Request
        details["order_id"] = _field(msg, "OBR", 3)
        details["exam_type_code"] = _component(msg, "OBR", 4, 1)
        details["exam_type_description"] = _component(msg, "OBR", 4, 2)
        details["observation_datetime"] = _field(msg, "OBR", 7)
        details["result_status"] = _field(msg, "OBR", 25)
        # F = Final, P = Preliminar, C = Correção, X = Cancelado
        status_map = {"F": "Final", "P": "Preliminar", "C": "Correção", "X": "Cancelado"}
        details["result_status_label"] = status_map.get(details["result_status"], details["result_status"])

        # OBX — Observation/Result (o conteúdo do laudo)
        details["observation_value"] = _field(msg, "OBX", 5)
        details["observation_units"] = _field(msg, "OBX", 6)
        details["observation_status"] = _field(msg, "OBX", 11)

    except Exception as e:
        logger.warning(f"Falha ao extrair campos ORU^R01: {e}")

    return details


def _parse_orm_o01(msg: hl7.Message) -> Dict[str, Any]:
    """
    ORM^O01 — Pedido de exame (solicitação gerada pelo médico).

    Segmentos relevantes:
    - ORC: Controle do pedido (status, ID)
    - OBR: Detalhes do exame solicitado
    """
    details: Dict[str, Any] = {}
    try:
        # ORC — Common Order
        details["order_control"] = _field(msg, "ORC", 1)
        # NW = Novo pedido, CA = Cancelado, DC = Descontinuado
        control_map = {"NW": "Novo pedido", "CA": "Cancelado", "DC": "Descontinuado", "XO": "Alterado"}
        details["order_control_label"] = control_map.get(details["order_control"], details["order_control"])
        details["order_id"] = _field(msg, "ORC", 2)
        details["order_status"] = _field(msg, "ORC", 5)

        # OBR — Order/Observation Request
        details["exam_type_code"] = _component(msg, "OBR", 4, 1)
        details["exam_type_description"] = _component(msg, "OBR", 4, 2)
        details["requested_datetime"] = _field(msg, "OBR", 6)
        details["priority"] = _field(msg, "OBR", 5)
        # S = STAT (urgente), R = Rotina, A = ASAP
        priority_map = {"S": "Urgente (STAT)", "R": "Rotina", "A": "O mais rápido possível"}
        details["priority_label"] = priority_map.get(details["priority"], details["priority"])

    except Exception as e:
        logger.warning(f"Falha ao extrair campos ORM^O01: {e}")

    return details
