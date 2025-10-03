from fastapi import FastAPI, HTTPException, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import requests
import json
import uuid

# === CONFIGURACIÓN SUPABASE ===
SUPABASE_URL = "https://mjcjmdmzklyehpbjhpnm.supabase.co"
SUPABASE_API_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1qY2ptZG16a2x5ZWhwYmpocG5tIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTg5OTQyODMsImV4cCI6MjA3NDU3MDI4M30.PRiRULJyMolZctNjd8h98u8sTcNlGpUm_h3i1AoDDGo"

HEADERS = {
    "apikey": SUPABASE_API_KEY,
    "Authorization": f"Bearer {SUPABASE_API_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

# === SCHEMAS ===
class UsuarioCreate(BaseModel):
    nombre_completo: str
    correo_electronico: str
    telefono: str
    foto_ruta: Optional[str] = None

class UsuarioUpdate(BaseModel):
    nombre_completo: Optional[str] = None
    correo_electronico: Optional[str] = None
    telefono: Optional[str] = None
    foto_ruta: Optional[str] = None

# === APP FASTAPI ===
app = FastAPI(
    title="API Usuarios - Supabase REST",
    description="API para gestionar usuarios vía Supabase REST API (anon key)",
    version="2.0.1"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# === ENDPOINTS ===

@app.get("/")
def root():
    return {"message": "API conectada a Supabase REST con anon key", "status": "healthy"}

# GET todos los usuarios
@app.get("/usuarios")
def get_usuarios():
    url = f"{SUPABASE_URL}/rest/v1/usuarios?select=*"
    response = requests.get(url, headers=HEADERS)

    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail=response.text)

    try:
        return response.json()
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Respuesta inválida de Supabase")

# GET usuario por ID
@app.get("/usuarios/{id_usuario}")
def get_usuario(id_usuario: int):
    url = f"{SUPABASE_URL}/rest/v1/usuarios?id_usuario=eq.{id_usuario}&select=*"
    response = requests.get(url, headers=HEADERS)

    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail=response.text)

    data = response.json()
    if not data:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    return data[0]

# POST crear usuario
@app.post("/usuarios")
def crear_usuario(usuario: UsuarioCreate):
    url = f"{SUPABASE_URL}/rest/v1/usuarios"
    response = requests.post(url, headers=HEADERS, json=usuario.dict())

    if response.status_code not in (200, 201):
        raise HTTPException(status_code=response.status_code, detail=response.text)

    return response.json()

# PUT actualizar usuario
@app.put("/usuarios/{id_usuario}")
def actualizar_usuario(id_usuario: int, usuario: UsuarioUpdate):
    url = f"{SUPABASE_URL}/rest/v1/usuarios?id_usuario=eq.{id_usuario}"
    response = requests.patch(url, headers=HEADERS, json=usuario.dict(exclude_none=True))

    if response.status_code not in (200, 204):
        raise HTTPException(status_code=response.status_code, detail=response.text)

    return response.json() if response.text else {"message": "Usuario actualizado"}

# DELETE eliminar usuario
@app.delete("/usuarios/{id_usuario}")
def eliminar_usuario(id_usuario: int):
    url = f"{SUPABASE_URL}/rest/v1/usuarios?id_usuario=eq.{id_usuario}"
    response = requests.delete(url, headers=HEADERS)

    if response.status_code != 204:
        raise HTTPException(status_code=response.status_code, detail=response.text)

    return {"message": "Usuario eliminado exitosamente"}

# POST subir imagen
@app.post("/upload-image")
async def upload_image(file: UploadFile = File(...)):
    try:
        # Leer archivo en memoria
        contents = await file.read()

        # Nombre único
        file_name = f"foto_{uuid.uuid4()}.jpg"

        # Headers para Storage
        headers_storage = {
            "apikey": SUPABASE_API_KEY,
            "Authorization": f"Bearer {SUPABASE_API_KEY}",
            "Content-Type": file.content_type or "image/jpeg",
            "Content-Length": str(len(contents))
        }

        # URL para subir archivo al bucket `fotos_usuarios`
        storage_url = f"{SUPABASE_URL}/storage/v1/object/fotos_usuarios/{file_name}"

        # Subida a Supabase Storage con PUT
        response = requests.put(storage_url, headers=headers_storage, data=contents)

        if response.status_code not in (200, 201):
            raise HTTPException(
                status_code=response.status_code,
                detail=f"Error al subir imagen: {response.text}"
            )

        # Construir URL pública
        public_url = f"{SUPABASE_URL}/storage/v1/object/public/fotos_usuarios/{file_name}"

        return {
            "url": public_url,
            "filename": file_name,
            "message": "Imagen subida exitosamente"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al procesar imagen: {str(e)}")
