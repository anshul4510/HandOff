from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
from app.websocket.manager import manager
from app.auth.security import decode_access_token
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.websocket("/issues/{issue_id}")
async def issue_websocket_endpoint(websocket: WebSocket, issue_id: str, token: str = Query(None)):
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
        
    payload = decode_access_token(token)
    if payload is None or not payload.get("sub"):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(issue_id, websocket)
    try:
        while True:
            # We don't expect messages from the client right now, but we must
            # listen to keep the connection alive and detect disconnects.
            data = await websocket.receive_text()
            logger.debug(f"Received message from client on issue {issue_id}: {data}")
    except WebSocketDisconnect:
        manager.disconnect(issue_id, websocket)
