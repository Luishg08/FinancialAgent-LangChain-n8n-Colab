import io
import pandas as pd
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload
from google.oauth2 import service_account
from config import settings


_SCOPES = ["https://www.googleapis.com/auth/drive"]


def _get_drive_service():
    credentials = service_account.Credentials.from_service_account_file(
        "service_account.json",
        scopes=_SCOPES
    )
    return build("drive", "v3", credentials=credentials)


def descargar_csv() -> pd.DataFrame:
    """Descarga el CSV de gastos desde Google Drive y lo retorna como DataFrame."""
    try:
        service = _get_drive_service()
        request = service.files().get_media(fileId=settings.google_drive_file_id)

        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)

        done = False
        while not done:
            _, done = downloader.next_chunk()

        buffer.seek(0)
        return pd.read_csv(buffer)

    except Exception as e:
        raise RuntimeError(f"Error descargando CSV: {str(e)}")


def subir_csv(df: pd.DataFrame) -> bool:
    """Sube el DataFrame actualizado al mismo archivo CSV en Google Drive."""
    try:
        service = _get_drive_service()

        buffer = io.BytesIO()
        df.to_csv(buffer, index=False)
        buffer.seek(0)

        media = MediaIoBaseUpload(buffer, mimetype="text/csv")
        service.files().update(
            fileId=settings.google_drive_file_id,
            media_body=media
        ).execute()

        return True

    except Exception as e:
        print(f"Error subiendo CSV: {str(e)}")
        return False


def agregar_gasto(comercio: str, monto: float) -> bool:
    """Descarga el CSV, agrega una fila nueva y lo vuelve a subir."""
    try:
        df = descargar_csv()

        nueva_fila = {
            "Según un período": pd.Timestamp.now().strftime("%d/%m/%Y"),
            "Cuentas": monto,
            "Categoría": "Gastos personales 💸",
            "Nota": comercio,
            "COP": monto,
            "Ingreso/Gasto": "Gastos",
            "Importe": monto,
            "Moneda": "COP",
        }

        df = pd.concat([df, pd.DataFrame([nueva_fila])], ignore_index=True)
        return subir_csv(df)

    except Exception as e:
        print(f"Error agregando gasto: {str(e)}")
        return False