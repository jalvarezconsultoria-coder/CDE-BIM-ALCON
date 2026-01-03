"""
CDE-BIM: Sistema de Gestión Documental BIM según ISO 19650
Aplicación principal FastAPI
"""
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import timedelta
import sqlite3
import io
import os

from config import get_settings
from models import init_database, STATE_TO_FOLDER, UserRole
from auth import (
    authenticate_user, create_user, create_access_token,
    get_current_user, get_current_coordinator, get_password_hash
)
from nomenclature import validate_nomenclature, get_folder_for_state, VALID_DOC_TYPES, VALID_DISCIPLINES, VALID_STATES
from dropbox_client import get_dropbox_client

# Configuración
settings = get_settings()

# Inicializar base de datos
init_database()

# Crear aplicación FastAPI
app = FastAPI(
    title="CDE-BIM",
    description="Sistema de Gestión Documental BIM según ISO 19650",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Archivos estáticos y templates
app.mount("/static", StaticFiles(directory="../frontend"), name="static")
templates = Jinja2Templates(directory="../templates")


# ============== MODELOS PYDANTIC ==============

class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str
    full_name: str
    role: str = "modelador"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ProjectCreate(BaseModel):
    cui: str
    name: str
    description: Optional[str] = None


class ReviewRequest(BaseModel):
    document_id: int
    target_state: str
    comment: Optional[str] = None


class ReviewResponse(BaseModel):
    request_id: int
    approved: bool
    comment: Optional[str] = None


# ============== RUTAS DE PÁGINAS ==============

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Página de inicio / Login"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Dashboard principal"""
    return templates.TemplateResponse("dashboard.html", {"request": request})


# ============== RUTAS DE AUTENTICACIÓN ==============

@app.post("/api/auth/register")
async def register(user: UserCreate, current_user: dict = Depends(get_current_coordinator)):
    """Registrar nuevo usuario (solo coordinadores)"""
    if user.role not in ["coordinador", "modelador"]:
        raise HTTPException(status_code=400, detail="Rol inválido")
    
    new_user = create_user(
        email=user.email,
        username=user.username,
        password=user.password,
        full_name=user.full_name,
        role=user.role
    )
    return {"message": "Usuario creado exitosamente", "user": new_user}


@app.post("/api/auth/login")
async def login(user: UserLogin):
    """Iniciar sesión"""
    authenticated_user = authenticate_user(user.email, user.password)
    
    if not authenticated_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email o contraseña incorrectos"
        )
    
    access_token = create_access_token(
        data={"sub": str(authenticated_user["id"])},
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes)
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": authenticated_user["id"],
            "email": authenticated_user["email"],
            "username": authenticated_user["username"],
            "full_name": authenticated_user["full_name"],
            "role": authenticated_user["role"]
        }
    }


@app.get("/api/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    """Obtener usuario actual"""
    return {
        "id": current_user["id"],
        "email": current_user["email"],
        "username": current_user["username"],
        "full_name": current_user["full_name"],
        "role": current_user["role"]
    }


# ============== RUTAS DE USUARIOS ==============

@app.get("/api/users")
async def list_users(current_user: dict = Depends(get_current_coordinator)):
    """Listar todos los usuarios (solo coordinadores)"""
    conn = sqlite3.connect("cde_bim.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, email, username, full_name, role, is_active, created_at FROM users")
    users = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"users": users}


# ============== RUTAS DE PROYECTOS ==============

@app.post("/api/projects")
async def create_project(project: ProjectCreate, current_user: dict = Depends(get_current_coordinator)):
    """Crear nuevo proyecto (solo coordinadores)"""
    conn = sqlite3.connect("cde_bim.db")
    cursor = conn.cursor()
    
    # Verificar que el CUI no exista
    cursor.execute("SELECT id FROM projects WHERE cui = ?", (project.cui,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Ya existe un proyecto con este CUI")
    
    # Crear estructura en Dropbox
    dbx = get_dropbox_client()
    if dbx.is_connected():
        result = dbx.create_project_structure(project.cui, project.name)
        if not result["success"]:
            conn.close()
            raise HTTPException(status_code=500, detail=f"Error creando estructura en Dropbox: {result['error']}")
        dropbox_path = result["base_path"]
    else:
        dropbox_path = None
    
    # Guardar en base de datos
    cursor.execute("""
        INSERT INTO projects (cui, name, description, dropbox_path, created_by)
        VALUES (?, ?, ?, ?, ?)
    """, (project.cui, project.name, project.description, dropbox_path, current_user["id"]))
    
    conn.commit()
    project_id = cursor.lastrowid
    conn.close()
    
    return {
        "message": "Proyecto creado exitosamente",
        "project": {
            "id": project_id,
            "cui": project.cui,
            "name": project.name,
            "dropbox_path": dropbox_path
        }
    }


@app.get("/api/projects")
async def list_projects(current_user: dict = Depends(get_current_user)):
    """Listar todos los proyectos"""
    conn = sqlite3.connect("cde_bim.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.*, u.full_name as creator_name 
        FROM projects p 
        LEFT JOIN users u ON p.created_by = u.id
        ORDER BY p.created_at DESC
    """)
    projects = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"projects": projects}


@app.get("/api/projects/{project_id}")
async def get_project(project_id: int, current_user: dict = Depends(get_current_user)):
    """Obtener detalle de un proyecto"""
    conn = sqlite3.connect("cde_bim.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
    project = cursor.fetchone()
    conn.close()
    
    if not project:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    
    return dict(project)


# ============== RUTAS DE DOCUMENTOS ==============

@app.post("/api/documents/validate-name")
async def validate_document_name(filename: str = Form(...)):
    """Validar nomenclatura de archivo"""
    result = validate_nomenclature(filename)
    
    return {
        "is_valid": result.is_valid,
        "error_message": result.error_message,
        "fields": result.fields
    }


@app.post("/api/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    project_id: int = Form(...),
    current_user: dict = Depends(get_current_user)
):
    """Subir documento al CDE"""
    
    # Validar nomenclatura
    validation = validate_nomenclature(file.filename)
    if not validation.is_valid:
        raise HTTPException(
            status_code=400,
            detail=f"Nomenclatura inválida: {validation.error_message}"
        )
    
    fields = validation.fields
    
    # Obtener proyecto
    conn = sqlite3.connect("cde_bim.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
    project = cursor.fetchone()
    
    if not project:
        conn.close()
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    
    # Determinar carpeta según estado
    folder = get_folder_for_state(fields["estado"])
    
    # Verificar permisos (modeladores solo pueden subir a WIP)
    if current_user["role"] == "modelador" and folder != "1. WIP":
        conn.close()
        raise HTTPException(
            status_code=403,
            detail="Los modeladores solo pueden subir archivos a WIP (estado S0)"
        )
    
    # Subir a Dropbox
    dbx = get_dropbox_client()
    dropbox_path = None
    dropbox_id = None
    
    if dbx.is_connected() and project["dropbox_path"]:
        file_content = await file.read()
        dropbox_file_path = f"{project['dropbox_path']}/{folder}/{file.filename}"
        
        result = dbx.upload_file(
            io.BytesIO(file_content),
            dropbox_file_path
        )
        
        if not result["success"]:
            conn.close()
            raise HTTPException(status_code=500, detail=f"Error subiendo a Dropbox: {result['error']}")
        
        dropbox_path = result["path"]
        dropbox_id = result["id"]
        file_size = result["size"]
    else:
        file_size = file.size
    
    # Guardar en base de datos
    cursor.execute("""
        INSERT INTO documents (
            filename, original_filename, project_id, folder, state,
            dropbox_path, dropbox_id, file_size, file_type,
            nom_proyecto, nom_creador, nom_volumen, nom_nivel,
            nom_tipo_doc, nom_disciplina, nom_numero, nom_descripcion,
            nom_estado, nom_revision, uploaded_by
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        file.filename, file.filename, project_id, folder, fields["estado"],
        dropbox_path, dropbox_id, file_size, fields["extension"],
        fields["proyecto"], fields["creador"], fields["volumen"], fields["nivel"],
        fields["tipo_doc"], fields["disciplina"], fields["numero"], fields["descripcion"],
        fields["estado"], fields["revision"], current_user["id"]
    ))
    
    document_id = cursor.lastrowid
    
    # Registrar en historial
    cursor.execute("""
        INSERT INTO document_history (document_id, action, new_state, new_folder, performed_by)
        VALUES (?, 'upload', ?, ?, ?)
    """, (document_id, fields["estado"], folder, current_user["id"]))
    
    conn.commit()
    conn.close()
    
    return {
        "message": "Documento subido exitosamente",
        "document": {
            "id": document_id,
            "filename": file.filename,
            "folder": folder,
            "state": fields["estado"],
            "dropbox_path": dropbox_path
        }
    }


@app.get("/api/documents")
async def list_documents(
    project_id: Optional[int] = None,
    folder: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Listar documentos"""
    conn = sqlite3.connect("cde_bim.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    query = """
        SELECT d.*, u.full_name as uploader_name, p.cui as project_cui, p.name as project_name
        FROM documents d
        LEFT JOIN users u ON d.uploaded_by = u.id
        LEFT JOIN projects p ON d.project_id = p.id
        WHERE 1=1
    """
    params = []
    
    if project_id:
        query += " AND d.project_id = ?"
        params.append(project_id)
    
    if folder:
        query += " AND d.folder = ?"
        params.append(folder)
    
    query += " ORDER BY d.created_at DESC"
    
    cursor.execute(query, params)
    documents = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return {"documents": documents}


@app.get("/api/documents/{document_id}")
async def get_document(document_id: int, current_user: dict = Depends(get_current_user)):
    """Obtener detalle de un documento"""
    conn = sqlite3.connect("cde_bim.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT d.*, u.full_name as uploader_name
        FROM documents d
        LEFT JOIN users u ON d.uploaded_by = u.id
        WHERE d.id = ?
    """, (document_id,))
    document = cursor.fetchone()
    
    if not document:
        conn.close()
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    
    # Obtener historial
    cursor.execute("""
        SELECT h.*, u.full_name as performer_name
        FROM document_history h
        LEFT JOIN users u ON h.performed_by = u.id
        WHERE h.document_id = ?
        ORDER BY h.created_at DESC
    """, (document_id,))
    history = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    
    return {
        "document": dict(document),
        "history": history
    }


@app.get("/api/documents/{document_id}/download")
async def download_document(document_id: int, current_user: dict = Depends(get_current_user)):
    """Descargar documento"""
    conn = sqlite3.connect("cde_bim.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM documents WHERE id = ?", (document_id,))
    document = cursor.fetchone()
    conn.close()
    
    if not document:
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    
    if not document["dropbox_path"]:
        raise HTTPException(status_code=404, detail="Archivo no disponible en Dropbox")
    
    dbx = get_dropbox_client()
    result = dbx.download_file(document["dropbox_path"])
    
    if not result["success"]:
        raise HTTPException(status_code=500, detail=f"Error descargando: {result['error']}")
    
    return StreamingResponse(
        io.BytesIO(result["content"]),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename={document['filename']}"}
    )


# ============== RUTAS DE REVISIÓN ==============

@app.post("/api/reviews/request")
async def request_review(
    request: ReviewRequest,
    current_user: dict = Depends(get_current_user)
):
    """Solicitar revisión de un documento"""
    conn = sqlite3.connect("cde_bim.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Verificar documento
    cursor.execute("SELECT * FROM documents WHERE id = ?", (request.document_id,))
    document = cursor.fetchone()
    
    if not document:
        conn.close()
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    
    # Validar transición de estado
    current_state = document["state"]
    target_state = request.target_state.upper()
    
    if target_state not in VALID_STATES:
        conn.close()
        raise HTTPException(status_code=400, detail="Estado de destino inválido")
    
    # Crear solicitud de revisión
    cursor.execute("""
        INSERT INTO review_requests (document_id, requested_by, target_state, comment, status)
        VALUES (?, ?, ?, ?, 'pending')
    """, (request.document_id, current_user["id"], target_state, request.comment))
    
    request_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return {
        "message": "Solicitud de revisión creada",
        "request_id": request_id
    }


@app.get("/api/reviews/pending")
async def list_pending_reviews(current_user: dict = Depends(get_current_coordinator)):
    """Listar solicitudes de revisión pendientes (solo coordinadores)"""
    conn = sqlite3.connect("cde_bim.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT r.*, d.filename, d.state as current_state, u.full_name as requester_name
        FROM review_requests r
        JOIN documents d ON r.document_id = d.id
        JOIN users u ON r.requested_by = u.id
        WHERE r.status = 'pending'
        ORDER BY r.created_at DESC
    """)
    
    requests = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return {"requests": requests}


@app.post("/api/reviews/respond")
async def respond_review(
    response: ReviewResponse,
    current_user: dict = Depends(get_current_coordinator)
):
    """Responder a una solicitud de revisión (solo coordinadores)"""
    conn = sqlite3.connect("cde_bim.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Obtener solicitud
    cursor.execute("SELECT * FROM review_requests WHERE id = ?", (response.request_id,))
    review_request = cursor.fetchone()
    
    if not review_request:
        conn.close()
        raise HTTPException(status_code=404, detail="Solicitud no encontrada")
    
    if review_request["status"] != "pending":
        conn.close()
        raise HTTPException(status_code=400, detail="Esta solicitud ya fue procesada")
    
    # Obtener documento
    cursor.execute("SELECT * FROM documents WHERE id = ?", (review_request["document_id"],))
    document = cursor.fetchone()
    
    if response.approved:
        # Aprobar: cambiar estado y mover documento
        new_state = review_request["target_state"]
        new_folder = get_folder_for_state(new_state)
        old_folder = document["folder"]
        old_state = document["state"]
        
        # Mover en Dropbox si es necesario
        if document["dropbox_path"] and old_folder != new_folder:
            dbx = get_dropbox_client()
            if dbx.is_connected():
                # Obtener proyecto para la ruta
                cursor.execute("SELECT dropbox_path FROM projects WHERE id = ?", (document["project_id"],))
                project = cursor.fetchone()
                
                if project and project["dropbox_path"]:
                    new_dropbox_path = f"{project['dropbox_path']}/{new_folder}/{document['filename']}"
                    result = dbx.move_file(document["dropbox_path"], new_dropbox_path)
                    
                    if result["success"]:
                        cursor.execute(
                            "UPDATE documents SET dropbox_path = ? WHERE id = ?",
                            (new_dropbox_path, document["id"])
                        )
        
        # Actualizar documento
        cursor.execute("""
            UPDATE documents SET state = ?, folder = ?, nom_estado = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (new_state, new_folder, new_state, document["id"]))
        
        # Registrar en historial
        cursor.execute("""
            INSERT INTO document_history (document_id, action, old_state, new_state, old_folder, new_folder, comment, performed_by)
            VALUES (?, 'state_change', ?, ?, ?, ?, ?, ?)
        """, (document["id"], old_state, new_state, old_folder, new_folder, response.comment, current_user["id"]))
        
        # Actualizar solicitud
        cursor.execute("""
            UPDATE review_requests SET status = 'approved', review_comment = ?, assigned_to = ?, reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (response.comment, current_user["id"], response.request_id))
        
        message = f"Documento aprobado y movido a {new_folder}"
    else:
        # Rechazar
        cursor.execute("""
            UPDATE review_requests SET status = 'rejected', review_comment = ?, assigned_to = ?, reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (response.comment, current_user["id"], response.request_id))
        
        # Registrar en historial
        cursor.execute("""
            INSERT INTO document_history (document_id, action, comment, performed_by)
            VALUES (?, 'review_rejected', ?, ?)
        """, (document["id"], response.comment, current_user["id"]))
        
        message = "Solicitud rechazada"
    
    conn.commit()
    conn.close()
    
    return {"message": message}


# ============== RUTAS DE UTILIDADES ==============

@app.get("/api/nomenclature/options")
async def get_nomenclature_options():
    """Obtener opciones para la nomenclatura"""
    return {
        "doc_types": VALID_DOC_TYPES,
        "disciplines": VALID_DISCIPLINES,
        "states": VALID_STATES
    }


@app.get("/api/folders")
async def get_folders():
    """Obtener lista de carpetas del CDE"""
    return {"folders": settings.cde_folders}


@app.get("/api/health")
async def health_check():
    """Verificar estado del sistema"""
    dbx = get_dropbox_client()
    
    return {
        "status": "healthy",
        "dropbox_connected": dbx.is_connected(),
        "database": "connected"
    }


# ============== INICIALIZACIÓN ==============

@app.on_event("startup")
async def startup_event():
    """Tareas de inicio"""
    # Crear usuario admin por defecto si no existe
    conn = sqlite3.connect("cde_bim.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE email = ?", ("admin@cde-bim.local",))
    
    if not cursor.fetchone():
        cursor.execute("""
            INSERT INTO users (email, username, hashed_password, full_name, role)
            VALUES (?, ?, ?, ?, ?)
        """, (
            "admin@cde-bim.local",
            "admin",
            get_password_hash("admin123"),
            "Administrador",
            "coordinador"
        ))
        conn.commit()
        print("Usuario admin creado: admin@cde-bim.local / admin123")
    
    conn.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
