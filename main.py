import json
from fastapi import FastAPI, HTTPException
from agents.chat_agent import chat_executor
from schemas import AppleWalletPayload, ChatRequest, OutlookEmailPayload, GastoAnalysis
from agents.financial_agent import agent_executor
from services.telegram import enviar_alerta
from services.drive import agregar_gasto
from utils.logger import logger


app = FastAPI(title="Python Financial Agent", version="1.0", description="Agente inteligente para analizar transacciones financieras y enviar alertas.")


def _procesar_respuesta(raw_output: str) -> GastoAnalysis:
    """Parsea y valida el JSON que devuelve el agente."""
    match = __import__("re").search(r"\{[\s\S]*\}", raw_output)
    if not match:
        logger.error("El agente no devolvió JSON válido: %s", raw_output[:200])
        raise ValueError(f"El agente no devolvió JSON válido: {raw_output[:200]}")

    data = json.loads(match.group())
    analisis = GastoAnalysis(**data)
    logger.info("Respuesta del agente parseada: es_gasto_valido=%s, comercio=%s, monto=%s",
                analisis.es_gasto_valido, analisis.comercio, analisis.monto)
    return analisis


async def _ejecutar_agente(datos: str) -> GastoAnalysis:
    """Ejecuta el agente y maneja errores de parsing."""
    logger.info("Invocando agente con datos: %s", datos[:150])
    result = await agent_executor.ainvoke({"input": datos})
    logger.debug("Output crudo del agente: %s", result["output"][:300])
    return _procesar_respuesta(result["output"])


@app.post("/webhook/apple-wallet")
async def apple_wallet(payload: AppleWalletPayload):
    logger.info("Webhook Apple Wallet recibido: comercio=%s, tarjeta=%s, cantidad=%s",
                payload.comercio, payload.tarjeta, payload.cantidad)
    try:
        datos = json.dumps(payload.model_dump(), ensure_ascii=True)
        analisis = await _ejecutar_agente(datos)

        if analisis.es_gasto_valido:
            logger.info("Gasto válido — enviando alerta y registrando en Drive: %s $%.2f",
                        analisis.comercio, analisis.monto)
            enviar_alerta(analisis.alerta_mensaje)
            agregar_gasto(analisis.comercio, analisis.monto)
        else:
            logger.info("Gasto no válido, no se toma acción: comercio=%s, monto=%s",
                        analisis.comercio, analisis.monto)

        return analisis

    except Exception as e:
        logger.exception("Error en webhook Apple Wallet: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/webhook/outlook")
async def outlook_email(payload: OutlookEmailPayload):
    logger.info("Webhook Outlook recibido: subject=%s, sender=%s", payload.subject, payload.sender)
    try:
        datos = json.dumps(payload.model_dump(), ensure_ascii=True, default=str)
        analisis = await _ejecutar_agente(datos)

        if analisis.es_gasto_valido:
            logger.info("Gasto válido — enviando alerta y registrando en Drive: %s $%.2f",
                        analisis.comercio, analisis.monto)
            enviar_alerta(analisis.alerta_mensaje)
            agregar_gasto(analisis.comercio, analisis.monto)
        else:
            logger.info("Gasto no válido, no se toma acción: comercio=%s, monto=%s",
                        analisis.comercio, analisis.monto)

        return analisis

    except Exception as e:
        logger.exception("Error en webhook Outlook: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        result = await chat_executor.ainvoke( 
            {"input": request.mensaje},
            config={"configurable": {"session_id": request.session_id}}
        )
        return {"respuesta": result["output"], "session_id": request.session_id}
    except Exception as e:
        logger.exception("Error en chat: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health():
    return {"status": "ok"}