"""
Integración con Dropbox Business para CDE-BIM
"""
import dropbox
from dropbox.files import WriteMode, FolderMetadata, FileMetadata
from dropbox.exceptions import ApiError, AuthError
from typing import Optional, List, Dict, BinaryIO
import os

from config import get_settings

settings = get_settings()


class DropboxClient:
    """Cliente para interactuar con Dropbox Business"""
    
    def __init__(self):
        self.dbx = None
        self._connect()
    
    def _connect(self):
        """Establecer conexión con Dropbox"""
        try:
            if settings.dropbox_refresh_token:
                # Usar refresh token para obtener access token
                self.dbx = dropbox.Dropbox(
                    oauth2_refresh_token=settings.dropbox_refresh_token,
                    app_key=settings.dropbox_app_key,
                    app_secret=settings.dropbox_app_secret
                )
            else:
                raise Exception("No se ha configurado el refresh token de Dropbox")
            
            # Verificar conexión
            self.dbx.users_get_current_account()
            print("Conexión con Dropbox establecida correctamente")
            
        except AuthError as e:
            print(f"Error de autenticación con Dropbox: {e}")
            self.dbx = None
        except Exception as e:
            print(f"Error conectando con Dropbox: {e}")
            self.dbx = None
    
    def is_connected(self) -> bool:
        """Verificar si está conectado"""
        return self.dbx is not None
    
    def create_project_structure(self, project_cui: str, project_name: str) -> Dict:
        """
        Crear estructura de carpetas para un proyecto
        
        Estructura:
        /CDE-BIM/
          └── {CUI}_{ProjectName}/
              ├── 0. DATOS PREVIOS/
              ├── 1. WIP/
              ├── 2. COMPARTIDO/
              ├── 3. PUBLICADO/
              ├── 4. ARCHIVADO/
              └── 5. RECURSOS/
        """
        if not self.is_connected():
            return {"success": False, "error": "No conectado a Dropbox"}
        
        # Limpiar nombre del proyecto para usar en ruta
        clean_name = "".join(c for c in project_name if c.isalnum() or c in (' ', '-', '_')).strip()
        clean_name = clean_name.replace(' ', '_')[:50]  # Limitar longitud
        
        base_path = f"/CDE-BIM/{project_cui}_{clean_name}"
        
        try:
            # Crear carpeta base del proyecto
            try:
                self.dbx.files_create_folder_v2(base_path)
            except ApiError as e:
                if e.error.is_path() and e.error.get_path().is_conflict():
                    pass  # La carpeta ya existe, continuar
                else:
                    raise e
            
            # Crear subcarpetas del CDE
            folders_created = []
            for folder in settings.cde_folders:
                folder_path = f"{base_path}/{folder}"
                try:
                    self.dbx.files_create_folder_v2(folder_path)
                    folders_created.append(folder_path)
                except ApiError as e:
                    if e.error.is_path() and e.error.get_path().is_conflict():
                        folders_created.append(folder_path)  # Ya existe
                    else:
                        raise e
            
            return {
                "success": True,
                "base_path": base_path,
                "folders": folders_created
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def upload_file(self, file_data: BinaryIO, dropbox_path: str, overwrite: bool = False) -> Dict:
        """Subir archivo a Dropbox"""
        if not self.is_connected():
            return {"success": False, "error": "No conectado a Dropbox"}
        
        try:
            mode = WriteMode.overwrite if overwrite else WriteMode.add
            
            result = self.dbx.files_upload(
                file_data.read(),
                dropbox_path,
                mode=mode
            )
            
            return {
                "success": True,
                "path": result.path_display,
                "id": result.id,
                "size": result.size,
                "modified": result.server_modified.isoformat()
            }
            
        except ApiError as e:
            return {"success": False, "error": str(e)}
    
    def download_file(self, dropbox_path: str) -> Dict:
        """Descargar archivo de Dropbox"""
        if not self.is_connected():
            return {"success": False, "error": "No conectado a Dropbox"}
        
        try:
            metadata, response = self.dbx.files_download(dropbox_path)
            
            return {
                "success": True,
                "content": response.content,
                "metadata": {
                    "name": metadata.name,
                    "size": metadata.size,
                    "modified": metadata.server_modified.isoformat()
                }
            }
            
        except ApiError as e:
            return {"success": False, "error": str(e)}
    
    def move_file(self, from_path: str, to_path: str) -> Dict:
        """Mover archivo dentro de Dropbox"""
        if not self.is_connected():
            return {"success": False, "error": "No conectado a Dropbox"}
        
        try:
            result = self.dbx.files_move_v2(from_path, to_path)
            
            return {
                "success": True,
                "new_path": result.metadata.path_display
            }
            
        except ApiError as e:
            return {"success": False, "error": str(e)}
    
    def list_folder(self, dropbox_path: str) -> Dict:
        """Listar contenido de una carpeta"""
        if not self.is_connected():
            return {"success": False, "error": "No conectado a Dropbox"}
        
        try:
            result = self.dbx.files_list_folder(dropbox_path)
            
            items = []
            for entry in result.entries:
                item = {
                    "name": entry.name,
                    "path": entry.path_display,
                    "type": "folder" if isinstance(entry, FolderMetadata) else "file"
                }
                if isinstance(entry, FileMetadata):
                    item["size"] = entry.size
                    item["modified"] = entry.server_modified.isoformat()
                    item["id"] = entry.id
                
                items.append(item)
            
            return {
                "success": True,
                "items": items
            }
            
        except ApiError as e:
            return {"success": False, "error": str(e)}
    
    def delete_file(self, dropbox_path: str) -> Dict:
        """Eliminar archivo de Dropbox"""
        if not self.is_connected():
            return {"success": False, "error": "No conectado a Dropbox"}
        
        try:
            self.dbx.files_delete_v2(dropbox_path)
            return {"success": True}
            
        except ApiError as e:
            return {"success": False, "error": str(e)}
    
    def get_shared_link(self, dropbox_path: str) -> Dict:
        """Obtener enlace compartido para un archivo"""
        if not self.is_connected():
            return {"success": False, "error": "No conectado a Dropbox"}
        
        try:
            # Intentar crear nuevo enlace
            result = self.dbx.sharing_create_shared_link_with_settings(dropbox_path)
            return {
                "success": True,
                "url": result.url
            }
        except ApiError as e:
            # Si ya existe un enlace, obtenerlo
            if e.error.is_shared_link_already_exists():
                links = self.dbx.sharing_list_shared_links(dropbox_path, direct_only=True)
                if links.links:
                    return {
                        "success": True,
                        "url": links.links[0].url
                    }
            return {"success": False, "error": str(e)}


# Instancia global del cliente
_dropbox_client: Optional[DropboxClient] = None


def get_dropbox_client() -> DropboxClient:
    """Obtener instancia del cliente Dropbox"""
    global _dropbox_client
    if _dropbox_client is None:
        _dropbox_client = DropboxClient()
    return _dropbox_client
