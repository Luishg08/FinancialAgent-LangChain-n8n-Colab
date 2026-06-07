from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class AppleWalletPayload(BaseModel):
    tarjeta: str
    comercio: str
    cantidad: str
    nombre: str
    transaccion: str
    moneda: str = "COP"

class OutlookEmailPayload(BaseModel):
    subject: str
    sender: str
    body_preview: str
    received_at: Optional[datetime] = None


class GastoAnalysis(BaseModel):
    es_gasto_valido: bool
    comercio: str
    monto: float
    alerta_mensaje: str
    
class ChatRequest(BaseModel):
    session_id: str
    mensaje: str