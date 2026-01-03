"""
Configuración del CDE-BIM
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Configuración de la aplicación"""
    
    # App
    app_name: str = "CDE-BIM"
    secret_key: str = "cambiar-en-produccion"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480  # 8 horas
    
    # Dropbox
    dropbox_app_key: str = ""
    dropbox_app_secret: str = ""
    dropbox_refresh_token: str = ""
    
    # Database
    database_url: str = "sqlite:///./cde_bim.db"
    
    # Carpetas del CDE (estructura ISO 19650)
    cde_folders: list = [
        "0. DATOS PREVIOS",
        "1. WIP",
        "2. COMPARTIDO",
        "3. PUBLICADO",
        "4. ARCHIVADO",
        "5. RECURSOS"
    ]
    
    class Config:
        env_file = ".env"


@lru_cache()
def get_settings():
    """Obtener configuración cacheada"""
    return Settings()
