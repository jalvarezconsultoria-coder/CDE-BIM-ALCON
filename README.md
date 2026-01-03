# CDE-BIM

Sistema de Gestión Documental BIM según ISO 19650

## 📋 Descripción

CDE-BIM es un Common Data Environment (Entorno de Datos Común) para gestionar documentación BIM siguiendo el estándar ISO 19650. Incluye:

- ✅ Validación automática de nomenclatura ISO 19650
- ✅ Flujo de estados: WIP → Compartido → Publicado → Archivado
- ✅ Roles: Modelador y Coordinador
- ✅ Integración con Dropbox Business
- ✅ Historial completo de cambios

## 🚀 Despliegue en Render

### Paso 1: Preparar el código

1. Crea una cuenta en GitHub (si no tienes): https://github.com
2. Crea un nuevo repositorio llamado `cde-bim`
3. Sube todos los archivos de este proyecto al repositorio

### Paso 2: Configurar Dropbox

1. Ve a https://www.dropbox.com/developers/apps
2. Crea una app con:
   - Scoped access
   - Full Dropbox
   - Nombre: `CDE-BIM`
3. En la pestaña "Permissions", habilita:
   - `files.metadata.read`
   - `files.metadata.write`
   - `files.content.read`
   - `files.content.write`
   - `sharing.read`
   - `sharing.write`
4. Guarda el **App key** y **App secret**
5. En la pestaña "Settings", genera un **Access Token** (para desarrollo) o configura OAuth

### Paso 3: Obtener Refresh Token de Dropbox

Para obtener el refresh token, ejecuta este proceso una vez:

1. Abre en tu navegador (reemplaza TU_APP_KEY):
```
https://www.dropbox.com/oauth2/authorize?client_id=TU_APP_KEY&response_type=code&token_access_type=offline
```

2. Autoriza la app y copia el código que te da

3. Ejecuta en terminal (reemplaza los valores):
```bash
curl https://api.dropbox.com/oauth2/token \
  -d code=CODIGO_QUE_COPIASTE \
  -d grant_type=authorization_code \
  -d client_id=TU_APP_KEY \
  -d client_secret=TU_APP_SECRET
```

4. De la respuesta, guarda el `refresh_token`

### Paso 4: Desplegar en Render

1. Ve a https://render.com y crea una cuenta
2. Click en "New" → "Web Service"
3. Conecta tu repositorio de GitHub
4. Configura:
   - **Name**: `cde-bim`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT`

5. En "Environment Variables", agrega:
   - `SECRET_KEY` = (genera una clave segura, ej: `openssl rand -hex 32`)
   - `DROPBOX_APP_KEY` = tu app key
   - `DROPBOX_APP_SECRET` = tu app secret  
   - `DROPBOX_REFRESH_TOKEN` = el refresh token obtenido

6. Click en "Create Web Service"

### Paso 5: Primer acceso

1. Espera a que Render termine el despliegue (2-3 minutos)
2. Abre la URL que te da Render (ej: `https://cde-bim.onrender.com`)
3. Inicia sesión con:
   - Email: `admin@cde-bim.local`
   - Contraseña: `admin123`
4. **¡IMPORTANTE!** Cambia la contraseña del admin creando un nuevo usuario coordinador

## 📁 Estructura del Proyecto

```
cde-bim/
├── backend/
│   ├── main.py           # Aplicación FastAPI
│   ├── config.py         # Configuración
│   ├── models.py         # Modelos de base de datos
│   ├── auth.py           # Autenticación
│   ├── nomenclature.py   # Validador ISO 19650
│   └── dropbox_client.py # Cliente Dropbox
├── frontend/
│   ├── css/
│   │   └── styles.css    # Estilos
│   └── js/
│       ├── api.js        # Cliente API
│       ├── auth.js       # Login
│       └── dashboard.js  # Dashboard
├── templates/
│   ├── index.html        # Página de login
│   └── dashboard.html    # Dashboard principal
├── requirements.txt      # Dependencias Python
├── render.yaml          # Configuración Render
└── README.md            # Este archivo
```

## 📝 Nomenclatura ISO 19650

Formato de archivos:
```
PROYECTO-CREADOR-VOLUMEN-NIVEL-TIPO-DISCIPLINA-NUM-DESC-ESTADO-REV.ext
```

Ejemplo:
```
20548-ICA-XXX-XXX-MET-ARQ-001-ReservorioApoyado-S0-P01.01.pdf
```

### Campos:
1. **PROYECTO**: Código CUI (números)
2. **CREADOR**: Organización (3-4 chars)
3. **VOLUMEN**: Área/sistema (2-3 chars)
4. **NIVEL**: Ubicación (3 chars)
5. **TIPO DOC**: Tipo documento (3 chars)
6. **DISCIPLINA**: Disciplina técnica (3 chars)
7. **NÚMERO**: Ordinal (3 dígitos)
8. **DESCRIPCIÓN**: Texto descriptivo
9. **ESTADO**: S0, S1-S5, A1-A6, AR
10. **REVISIÓN**: P01.01 o C01.01

## 👥 Roles

### Modelador
- Subir archivos a WIP (estado S0)
- Solicitar revisión de documentos
- Ver todos los documentos
- Descargar archivos

### Coordinador
- Todo lo del Modelador
- Aprobar/rechazar solicitudes
- Crear proyectos
- Crear usuarios
- Mover documentos entre estados

## 🔧 Desarrollo Local

```bash
# Clonar repositorio
git clone https://github.com/tu-usuario/cde-bim.git
cd cde-bim

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o: venv\Scripts\activate  # Windows

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tus credenciales

# Ejecutar
cd backend
uvicorn main:app --reload
```

## 📞 Soporte

Para dudas o problemas, contacta al desarrollador.

---
Desarrollado para gestión BIM según ISO 19650
