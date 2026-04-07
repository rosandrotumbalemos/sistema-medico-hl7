"""
parser.py — Interpretador de mensagens HL7

Recebe a mensagem HL7 bruta e extrai os campos importantes
de forma organizada, de acordo com o tipo de mensagem.

Tipos suportados (padrão E6 Biossays conforme manual):
  OUL^R22  — Resultado de exame enviado pelo equipamento
  OML^O33  — Pedido de exame enviado pelo LIS ao equipamento
  ORU^R01  — Resultado de exame (formato HL7 genérico)
  ORM^O01  — Pedido de exame (formato HL7 genérico)
  TSREQ    — Equipamento consulta pedidos pendentes no LIS
  RSREQ    — LIS consulta resultados no equipamento
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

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


def _field_from_segment(seg, index: int, default: str = "") -> str:
    """Extrai campo de um objeto segmento já recuperado."""
    try:
        return str(seg[index]).strip() or default
    except Exception:
        return default


def _component_from_field(raw: str, comp: int, default: str = "") -> str:
    """Extrai componente de um campo já recuperado como string."""
    try:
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


def _all_segments(msg: hl7.Message, name: str) -> List:
    """Retorna todos os segmentos de um tipo (ex: todos os OBR)."""
    try:
        segments = []
        for seg in msg:
            if str(seg[0]).strip() == name:
                segments.append(seg)
        return segments
    except Exception:
        return []


# ---------------------------------------------------------------------------
# Função principal de parsing
# ---------------------------------------------------------------------------

def parse_hl7_message(raw: str) -> Dict[str, Any]:
    """
    Interpreta uma mensagem HL7 bruta e retorna um dicionário com:
    - Campos comuns a qualquer mensagem (remetente, paciente, data)
    - Campos específicos por tipo de mensagem (em 'details')

    Retorna um dict com dados padrão em caso de erro de parsing.
    """
    result: Dict[str, Any] = {
        "sending_application": None,
        "sending_facility":    None,
        "message_datetime":    None,
        "patient_id":          None,
        "patient_name":        None,
        "details":             {},
    }

    try:
        # Normaliza separadores de linha (HL7 usa \r, às vezes vem \n)
        normalized = raw.strip().replace("\n", "\r")
        msg = hl7.parse(normalized)

        # --- MSH: Cabeçalho da mensagem ---
        result["sending_application"] = _field(msg, "MSH", 3)
        result["sending_facility"]    = _field(msg, "MSH", 4)
        result["message_datetime"]    = _parse_datetime(_field(msg, "MSH", 7))

        # --- PID: Identificação do paciente (opcional em alguns tipos) ---
        try:
            # PID-3: "12345^^^HOSPITAL^MR" → pegamos só "12345"
            result["patient_id"] = _component(msg, "PID", 3, 1) or _field(msg, "PID", 3)
            sobrenome = _component(msg, "PID", 5, 1)
            nome      = _component(msg, "PID", 5, 2)
            if sobrenome or nome:
                result["patient_name"] = f"{sobrenome}, {nome}".strip(", ")
        except Exception:
            pass  # PID é opcional em OUL^R22, TSREQ, RSREQ

        # --- SPM: Specimen (amostra) — usado pelo Biossays E6 ---
        # Se não tiver PID com patient_id, usa o Sample ID do SPM como identificador
        if not result["patient_id"]:
            try:
                spm_sample_id = _component(msg, "SPM", 2, 1) or _field(msg, "SPM", 2)
                if spm_sample_id:
                    result["patient_id"] = spm_sample_id
                    logger.debug(f"patient_id extraído do SPM-2: {spm_sample_id}")
            except Exception:
                pass

        # --- Despacha para parser específico conforme tipo da mensagem ---
        msg_type = _component(msg, "MSH", 9, 1)
        event    = _component(msg, "MSH", 9, 2)

        if msg_type == "OUL" and event == "R22":
            result["details"] = _parse_oul_r22(msg)
        elif msg_type == "OML" and event == "O33":
            result["details"] = _parse_oml_o33(msg)
        elif msg_type == "ORU" and event == "R01":
            result["details"] = _parse_oru_r01(msg)
        elif msg_type == "ORM" and event == "O01":
            result["details"] = _parse_orm_o01(msg)
        elif msg_type in ("TSREQ", "RSREQ"):
            result["details"] = _parse_query(msg, msg_type)

    except Exception as e:
        logger.warning(f"Falha ao interpretar mensagem HL7: {e}")

    return result


# ---------------------------------------------------------------------------
# Parsers específicos por tipo de mensagem
# ---------------------------------------------------------------------------

def _parse_oul_r22(msg: hl7.Message) -> Dict[str, Any]:
    """
    OUL^R22 — Resultado de exame enviado pelo Biossays E6.

    Segmentos relevantes (conforme manual Biossays E6):
      SPM  : Informações da amostra (Sample ID, tipo)
      ORC  : Controle do pedido
      OBR  : Código do exame (Assay abbr.)
      OBX  : Resultado (valor, unidade, referência, flag, tempo, módulo, equipamento)
      NTE  : Comentários (opcional)
    """
    details: Dict[str, Any] = {}
    try:
        # SPM — Specimen (amostra)
        details["sample_id"]      = _component(msg, "SPM", 2, 1) or _field(msg, "SPM", 2)
        details["specimen_type"]  = _field(msg, "SPM", 4)
        details["specimen_role"]  = _field(msg, "SPM", 11)  # P = Patient sample

        # ORC — Common Order
        details["order_control"]  = _field(msg, "ORC", 1)   # NW = new
        details["order_id"]       = _field(msg, "ORC", 3)
        details["order_datetime"] = _field(msg, "ORC", 9)

        # OBR — Assay order (pode ter múltiplos)
        obr_list = _all_segments(msg, "OBR")
        assay_codes = []
        for obr in obr_list:
            code = _component_from_field(str(obr[4]) if len(obr) > 4 else "", 1)
            if code:
                assay_codes.append(code)
        details["exam_type_code"]        = assay_codes[0] if assay_codes else _component(msg, "OBR", 4, 1)
        details["exam_type_description"] = assay_codes[0] if assay_codes else _component(msg, "OBR", 4, 1)
        details["assay_codes"]           = assay_codes

        # OBX — Observation Result (resultado do exame)
        # Conforme manual: OBX|No||Assay||Result|Unit|RefRange|Flag|||F|||Time||||Module^Equipment||Recheck|Type
        details["observation_value"]     = _field(msg, "OBX", 5)
        details["observation_units"]     = _field(msg, "OBX", 6)
        details["reference_range"]       = _field(msg, "OBX", 7)

        # Flag de anormalidade: H=Alto, HH=Muito alto, L=Baixo, LL=Muito baixo, N=Normal
        abnormal_flag = _field(msg, "OBX", 8)
        flag_map = {
            "H": "Alto",  "HH": "Muito alto (acima da faixa)",
            "L": "Baixo", "LL": "Muito baixo (abaixo da faixa)",
            "N": "Normal",
        }
        details["abnormal_flag"]       = abnormal_flag
        details["abnormal_flag_label"] = flag_map.get(abnormal_flag, abnormal_flag)

        details["observation_status"]   = _field(msg, "OBX", 11)  # F = Final
        details["observation_datetime"] = _field(msg, "OBX", 14)

        # OBX-18: "Module1^Biossays E6"
        module_field = _field(msg, "OBX", 18)
        details["module_name"]     = _component_from_field(module_field, 1)
        details["equipment_name"]  = _component_from_field(module_field, 2)

        details["recheck_flag"]    = _field(msg, "OBX", 20)  # 0 = sem recheck
        details["messaging_type"]  = _field(msg, "OBX", 21)

        # Status do resultado
        details["result_status"]       = _field(msg, "OBX", 11)
        status_map = {"F": "Final", "P": "Preliminar", "C": "Correção", "X": "Cancelado"}
        details["result_status_label"] = status_map.get(details["result_status"], details["result_status"])

        # NTE — Comment (opcional)
        try:
            details["comment"] = _field(msg, "NTE", 3)
        except Exception:
            details["comment"] = None

    except Exception as e:
        logger.warning(f"Falha ao extrair campos OUL^R22: {e}")

    return details


def _parse_oml_o33(msg: hl7.Message) -> Dict[str, Any]:
    """
    OML^O33 — Pedido de exame enviado pelo LIS ao Biossays E6.

    Segmentos relevantes (conforme manual Biossays E6):
      SPM : Amostra (Sample ID, tipo, papel)
      ORC : Controle do pedido (NW=Novo, prioridade)
      OBR : Código(s) do exame (Assay abbr. — pode ser múltiplo)
    """
    details: Dict[str, Any] = {}
    try:
        # SPM — Specimen
        details["sample_id"]     = _component(msg, "SPM", 2, 1) or _field(msg, "SPM", 2)
        details["specimen_type"] = _field(msg, "SPM", 4)
        details["specimen_role"] = _field(msg, "SPM", 11)  # P = Patient

        # ORC — Common Order
        details["order_control"] = _field(msg, "ORC", 1)  # NW = novo pedido
        control_map = {"NW": "Novo pedido", "CA": "Cancelado", "DC": "Descontinuado"}
        details["order_control_label"] = control_map.get(details["order_control"], details["order_control"])
        details["order_id"]    = _field(msg, "ORC", 2)
        details["priority"]    = _field(msg, "ORC", 7)   # 0=normal, 1=urgente
        details["order_time"]  = _field(msg, "ORC", 9)

        # OBR — Pode ser múltiplo (vários exames na mesma amostra)
        obr_list = _all_segments(msg, "OBR")
        assay_codes = []
        for obr in obr_list:
            try:
                raw_field = str(obr[4]) if len(obr) > 4 else ""
                code = _component_from_field(raw_field, 1)
                if code:
                    assay_codes.append(code)
            except Exception:
                pass

        details["assay_codes"]           = assay_codes
        details["exam_type_code"]        = assay_codes[0] if assay_codes else ""
        details["exam_type_description"] = ", ".join(assay_codes) if assay_codes else ""
        details["requested_datetime"]    = _field(msg, "OBR", 6)

        # Prioridade
        priority_val = details["priority"]
        details["priority_label"] = "Urgente" if priority_val == "1" else "Rotina"

    except Exception as e:
        logger.warning(f"Falha ao extrair campos OML^O33: {e}")

    return details


def _parse_oru_r01(msg: hl7.Message) -> Dict[str, Any]:
    """
    ORU^R01 — Resultado de exame no formato HL7 genérico (ex: RIS/PACS de imagem).

    Segmentos relevantes:
      OBR: Informações sobre o pedido/exame realizado
      OBX: O resultado em si (laudo, valores)
    """
    details: Dict[str, Any] = {}
    try:
        details["order_id"]              = _field(msg, "OBR", 3)
        details["exam_type_code"]        = _component(msg, "OBR", 4, 1)
        details["exam_type_description"] = _component(msg, "OBR", 4, 2)
        details["observation_datetime"]  = _field(msg, "OBR", 7)
        details["result_status"]         = _field(msg, "OBR", 25)

        status_map = {"F": "Final", "P": "Preliminar", "C": "Correção", "X": "Cancelado"}
        details["result_status_label"]   = status_map.get(details["result_status"], details["result_status"])

        details["observation_value"]     = _field(msg, "OBX", 5)
        details["observation_units"]     = _field(msg, "OBX", 6)
        details["observation_status"]    = _field(msg, "OBX", 11)

    except Exception as e:
        logger.warning(f"Falha ao extrair campos ORU^R01: {e}")

    return details


def _parse_orm_o01(msg: hl7.Message) -> Dict[str, Any]:
    """
    ORM^O01 — Pedido de exame no formato HL7 genérico (ex: RIS de radiologia).

    Segmentos relevantes:
      ORC: Controle do pedido (status, ID)
      OBR: Detalhes do exame solicitado
    """
    details: Dict[str, Any] = {}
    try:
        details["order_control"]  = _field(msg, "ORC", 1)
        control_map = {"NW": "Novo pedido", "CA": "Cancelado", "DC": "Descontinuado", "XO": "Alterado"}
        details["order_control_label"] = control_map.get(details["order_control"], details["order_control"])
        details["order_id"]       = _field(msg, "ORC", 2)
        details["order_status"]   = _field(msg, "ORC", 5)

        details["exam_type_code"]        = _component(msg, "OBR", 4, 1)
        details["exam_type_description"] = _component(msg, "OBR", 4, 2)
        details["requested_datetime"]    = _field(msg, "OBR", 6)
        details["priority"]              = _field(msg, "OBR", 5)

        priority_map = {"S": "Urgente (STAT)", "R": "Rotina", "A": "O mais rápido possível"}
        details["priority_label"] = priority_map.get(details["priority"], details["priority"])

    except Exception as e:
        logger.warning(f"Falha ao extrair campos ORM^O01: {e}")

    return details


def _parse_query(msg: hl7.Message, query_type: str) -> Dict[str, Any]:
    """
    TSREQ — Equipamento consulta pedidos pendentes no LIS.
    RSREQ — LIS consulta resultados no equipamento.

    Segmentos relevantes:
      QPD: Parâmetros da consulta (Sample ID, prioridade)
      RCP: Controle da resposta
    """
    details: Dict[str, Any] = {}
    try:
        details["query_type"]  = query_type
        details["sample_id"]   = _component(msg, "QPD", 3, 1) or _field(msg, "QPD", 3)
        details["priority"]    = _field(msg, "QPD", 4)
        details["query_name"]  = _field(msg, "QPD", 1)

        # RCP — Response Control
        details["query_priority"]  = _field(msg, "RCP", 1)  # I = Immediate
        details["response_modality"] = _field(msg, "RCP", 3)  # R = Real-time

    except Exception as e:
        logger.warning(f"Falha ao extrair campos {query_type}: {e}")

    return details
