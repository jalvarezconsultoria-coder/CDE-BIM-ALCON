"""
Modelos de base de datos para CDE-BIM
"""
import sqlite3
from datetime import datetime
from typing import Optional
from enum import Enum


class UserRole(str, Enum):
    """Roles de usuario"""
    COORDINADOR = "coordinador"
    MODELADOR = "modelador"


class DocumentState(str, Enum):
    """Estados de documento según ISO 19650"""
    WIP = "S0"           # Trabajo en curso
    SHARED_S1 = "S1"     # Compartido - Coordinación
    SHARED_S2 = "S2"     # Compartido - Información
    SHARED_S3 = "S3"     # Compartido - Revisión
    SHARED_S4 = "S4"     # Compartido - Autorización
    SHARED_S5 = "S5"     # Compartido - Validación
    PUBLISHED = "A3"     # Publicado
    ARCHIVED = "AR"      # Archivado


# Mapeo de estados a carpetas
STATE_TO_FOLDER = {
    "S0": "1. WIP",
    "S1": "2. COMPARTIDO",
    "S2": "2. COMPARTIDO",
    "S3": "2. COMPARTIDO",
    "S4": "2. COMPARTIDO",
    "S5": "2. COMPARTIDO",
    "A3": "3. PUBLICADO",
    "AR": "4. ARCHIVADO"
}


def init_database(db_path: str = "cde_bim.db"):
    """Inicializar la base de datos"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Tabla de usuarios
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL,
            full_name TEXT,
            role TEXT NOT NULL DEFAULT 'modelador',
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Tabla de proyectos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cui TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            dropbox_path TEXT,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users(id)
        )
    """)
    
    # Tabla de documentos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            original_filename TEXT,
            project_id INTEGER NOT NULL,
            folder TEXT NOT NULL,
            state TEXT DEFAULT 'S0',
            dropbox_path TEXT,
            dropbox_id TEXT,
            file_size INTEGER,
            file_type TEXT,
            
            -- Campos de nomenclatura ISO 19650
            nom_proyecto TEXT,
            nom_creador TEXT,
            nom_volumen TEXT,
            nom_nivel TEXT,
            nom_tipo_doc TEXT,
            nom_disciplina TEXT,
            nom_numero TEXT,
            nom_descripcion TEXT,
            nom_estado TEXT,
            nom_revision TEXT,
            
            uploaded_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            FOREIGN KEY (project_id) REFERENCES projects(id),
            FOREIGN KEY (uploaded_by) REFERENCES users(id)
        )
    """)
    
    # Tabla de historial de documentos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS document_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            old_state TEXT,
            new_state TEXT,
            old_folder TEXT,
            new_folder TEXT,
            comment TEXT,
            performed_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            FOREIGN KEY (document_id) REFERENCES documents(id),
            FOREIGN KEY (performed_by) REFERENCES users(id)
        )
    """)
    
    # Tabla de solicitudes de revisión
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS review_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            requested_by INTEGER NOT NULL,
            assigned_to INTEGER,
            status TEXT DEFAULT 'pending',
            target_state TEXT,
            comment TEXT,
            review_comment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            reviewed_at TIMESTAMP,
            
            FOREIGN KEY (document_id) REFERENCES documents(id),
            FOREIGN KEY (requested_by) REFERENCES users(id),
            FOREIGN KEY (assigned_to) REFERENCES users(id)
        )
    """)
    
    conn.commit()
    conn.close()
    print("Base de datos inicializada correctamente.")


if __name__ == "__main__":
    init_database()
