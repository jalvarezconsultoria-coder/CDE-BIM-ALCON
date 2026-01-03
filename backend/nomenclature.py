"""
Validador de nomenclatura ISO 19650 para CDE-BIM

Formato esperado:
PROYECTO-CREADOR-VOLUMEN-NIVEL-TIPODOC-DISCIPLINA-NUMERO-DESCRIPCION-ESTADO-REVISION.extension

Ejemplo:
20548-ICA-XXX-XXX-MET-ARQ-001-ReservorioApoyado-S0-P01.01.pdf
"""
import re
from typing import Tuple, Optional, Dict
from dataclasses import dataclass


@dataclass
class NomenclatureResult:
    """Resultado de validación de nomenclatura"""
    is_valid: bool
    error_message: Optional[str] = None
    fields: Optional[Dict] = None


# Tipos de documento válidos según la nomenclatura del usuario
VALID_DOC_TYPES = {
    # BIM
    "M3D": "Modelo 3D",
    "MIP": "Modelo de información propietario",
    "MOP": "Modelo de información OpenBIM",
    "M2D": "Modelo de planos",
    "MFD": "Modelo federado",
    "NPU": "Nube de Puntos",
    "OBM": "Objeto BIM",
    "BEP": "Plan de ejecución BIM",
    "MET": "Metrados",
    # Documentos
    "PLN": "Plano",
    "DOC": "Documento",
    "ESP": "Especificación",
    "INF": "Informe",
    "ACT": "Acta",
    "MEM": "Memoria",
    "PRE": "Presupuesto",
    "CRO": "Cronograma",
    # Genérico
    "XXX": "No aplica / Genérico"
}

# Disciplinas válidas
VALID_DISCIPLINES = {
    # Arquitectura
    "ARQ": "Arquitectura",
    "ARI": "Interiorismo y Decoración",
    "ARM": "Mobiliario",
    "ARP": "Paisajismo",
    "ARS": "Señalética y guiado interiores",
    # Estructuras
    "EST": "Estructuras",
    "ESC": "Estructuras de concreto",
    "ESM": "Estructuras metálicas",
    "ESA": "Estructuras de acero",
    # Instalaciones
    "MEP": "MEP General",
    "IEL": "Instalaciones eléctricas",
    "ISA": "Instalaciones sanitarias",
    "IME": "Instalaciones mecánicas",
    "ICI": "Instalaciones contra incendio",
    # Civil
    "CIV": "Civil",
    "TOP": "Topografía",
    "GEO": "Geotecnia",
    "HID": "Hidrología",
    # Otros
    "COO": "Coordinación",
    "GES": "Gestión",
    "XXX": "No aplica / Genérico"
}

# Estados válidos según ISO 19650
VALID_STATES = {
    "S0": "WIP - Trabajo en curso",
    "S1": "Compartido - Coordinación",
    "S2": "Compartido - Información",
    "S3": "Compartido - Revisión",
    "S4": "Compartido - Autorización",
    "S5": "Compartido - Validación",
    "A1": "Publicado - Fase 1",
    "A2": "Publicado - Fase 2",
    "A3": "Publicado - Fase 3",
    "A4": "Publicado - Fase 4",
    "A5": "Publicado - Fase 5",
    "A6": "Publicado - Fase 6",
    "AR": "Archivado"
}


def validate_nomenclature(filename: str) -> NomenclatureResult:
    """
    Validar nomenclatura de archivo según ISO 19650
    
    Formato:
    PROYECTO-CREADOR-VOLUMEN-NIVEL-TIPODOC-DISCIPLINA-NUMERO-DESCRIPCION-ESTADO-REVISION.ext
    
    Campos:
    1. PROYECTO: Código CUI (números)
    2. CREADOR: 3-4 caracteres alfanuméricos
    3. VOLUMEN: 2-3 caracteres alfanuméricos
    4. NIVEL: 3 caracteres alfanuméricos
    5. TIPO DOC: 3 caracteres alfanuméricos
    6. DISCIPLINA: 3 caracteres alfanuméricos
    7. NUMERO: 3 caracteres numéricos
    8. DESCRIPCION: Texto libre (sin guiones)
    9. ESTADO: 2 caracteres alfanuméricos
    10. REVISION: Formato P00.00 o C00.00
    """
    
    # Separar nombre y extensión
    if "." not in filename:
        return NomenclatureResult(
            is_valid=False,
            error_message="El archivo debe tener una extensión"
        )
    
    name_parts = filename.rsplit(".", 1)
    name = name_parts[0]
    extension = name_parts[1].lower()
    
    # Separar por guiones
    parts = name.split("-")
    
    if len(parts) < 10:
        return NomenclatureResult(
            is_valid=False,
            error_message=f"La nomenclatura debe tener 10 campos separados por guiones. Se encontraron {len(parts)} campos."
        )
    
    # Si hay más de 10 partes, la descripción puede contener guiones
    # Reconstruir los campos correctamente
    if len(parts) > 10:
        # Los primeros 7 campos son fijos
        proyecto = parts[0]
        creador = parts[1]
        volumen = parts[2]
        nivel = parts[3]
        tipo_doc = parts[4]
        disciplina = parts[5]
        numero = parts[6]
        # La descripción es todo lo que está entre el campo 7 y los últimos 2 campos
        descripcion = "-".join(parts[7:-2])
        estado = parts[-2]
        revision = parts[-1]
    else:
        proyecto = parts[0]
        creador = parts[1]
        volumen = parts[2]
        nivel = parts[3]
        tipo_doc = parts[4]
        disciplina = parts[5]
        numero = parts[6]
        descripcion = parts[7]
        estado = parts[8]
        revision = parts[9]
    
    errors = []
    
    # Validar PROYECTO (CUI - solo números)
    if not proyecto.isdigit():
        errors.append(f"PROYECTO '{proyecto}' debe ser un código numérico (CUI)")
    
    # Validar CREADOR (3-4 caracteres alfanuméricos)
    if not (3 <= len(creador) <= 4 and creador.isalnum()):
        errors.append(f"CREADOR '{creador}' debe tener 3-4 caracteres alfanuméricos")
    
    # Validar VOLUMEN (2-3 caracteres alfanuméricos)
    if not (2 <= len(volumen) <= 3 and volumen.isalnum()):
        errors.append(f"VOLUMEN '{volumen}' debe tener 2-3 caracteres alfanuméricos")
    
    # Validar NIVEL (3 caracteres alfanuméricos)
    if not (len(nivel) == 3 and nivel.isalnum()):
        errors.append(f"NIVEL '{nivel}' debe tener 3 caracteres alfanuméricos")
    
    # Validar TIPO DE DOCUMENTO (3 caracteres)
    if len(tipo_doc) != 3 or not tipo_doc.isalnum():
        errors.append(f"TIPO DOC '{tipo_doc}' debe tener 3 caracteres alfanuméricos")
    elif tipo_doc.upper() not in VALID_DOC_TYPES:
        # Advertencia, no error fatal
        pass  # Permitir tipos no listados pero válidos en formato
    
    # Validar DISCIPLINA (3 caracteres)
    if len(disciplina) != 3 or not disciplina.isalnum():
        errors.append(f"DISCIPLINA '{disciplina}' debe tener 3 caracteres alfanuméricos")
    elif disciplina.upper() not in VALID_DISCIPLINES:
        # Advertencia, no error fatal
        pass  # Permitir disciplinas no listadas pero válidas en formato
    
    # Validar NUMERO (3 caracteres numéricos)
    if not (len(numero) == 3 and numero.isdigit()):
        errors.append(f"NUMERO '{numero}' debe tener 3 dígitos (ej: 001)")
    
    # Validar DESCRIPCION (no vacía, sin caracteres especiales problemáticos)
    if not descripcion or len(descripcion) == 0:
        errors.append("DESCRIPCION no puede estar vacía")
    elif not re.match(r'^[a-zA-Z0-9áéíóúÁÉÍÓÚñÑ\s_]+$', descripcion):
        errors.append(f"DESCRIPCION '{descripcion}' contiene caracteres no permitidos")
    
    # Validar ESTADO (2 caracteres)
    if estado.upper() not in VALID_STATES:
        errors.append(f"ESTADO '{estado}' no es válido. Valores permitidos: {', '.join(VALID_STATES.keys())}")
    
    # Validar REVISION (formato P00.00 o C00.00)
    revision_pattern = r'^[PC]\d{2}\.\d{2}$'
    if not re.match(revision_pattern, revision):
        errors.append(f"REVISION '{revision}' debe tener formato P00.00 o C00.00 (ej: P01.01)")
    
    if errors:
        return NomenclatureResult(
            is_valid=False,
            error_message=" | ".join(errors)
        )
    
    # Retornar resultado exitoso con campos parseados
    return NomenclatureResult(
        is_valid=True,
        fields={
            "proyecto": proyecto,
            "creador": creador.upper(),
            "volumen": volumen.upper(),
            "nivel": nivel.upper(),
            "tipo_doc": tipo_doc.upper(),
            "disciplina": disciplina.upper(),
            "numero": numero,
            "descripcion": descripcion,
            "estado": estado.upper(),
            "revision": revision.upper(),
            "extension": extension
        }
    )


def get_folder_for_state(state: str) -> str:
    """Obtener carpeta CDE según el estado del documento"""
    state = state.upper()
    
    if state == "S0":
        return "1. WIP"
    elif state in ["S1", "S2", "S3", "S4", "S5"]:
        return "2. COMPARTIDO"
    elif state.startswith("A") and state != "AR":
        return "3. PUBLICADO"
    elif state == "AR":
        return "4. ARCHIVADO"
    else:
        return "1. WIP"  # Default


def generate_filename(fields: dict) -> str:
    """Generar nombre de archivo desde campos"""
    return (
        f"{fields['proyecto']}-"
        f"{fields['creador']}-"
        f"{fields['volumen']}-"
        f"{fields['nivel']}-"
        f"{fields['tipo_doc']}-"
        f"{fields['disciplina']}-"
        f"{fields['numero']}-"
        f"{fields['descripcion']}-"
        f"{fields['estado']}-"
        f"{fields['revision']}"
        f".{fields['extension']}"
    )


# Test
if __name__ == "__main__":
    # Probar con el ejemplo del documento
    test_filename = "20548-ICA-XXX-XXX-MET-ARQ-001-ReservorioApoyado-S0-P01.01.pdf"
    result = validate_nomenclature(test_filename)
    
    print(f"Archivo: {test_filename}")
    print(f"Válido: {result.is_valid}")
    
    if result.is_valid:
        print("Campos:")
        for key, value in result.fields.items():
            print(f"  {key}: {value}")
        print(f"Carpeta destino: {get_folder_for_state(result.fields['estado'])}")
    else:
        print(f"Error: {result.error_message}")
