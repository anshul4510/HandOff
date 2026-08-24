from fastapi import WebSocket
from typing import Dict, List, Any
import json
import logging

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        # Map issue_id -> list of active WebSockets
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, issue_id: str, websocket: WebSocket):
        await websocket.accept()
        if issue_id not in self.active_connections:
            self.active_connections[issue_id] = []
        self.active_connections[issue_id].append(websocket)
        logger.info(f"WebSocket connected to issue {issue_id}. Total connections for issue: {len(self.active_connections[issue_id])}")

    def disconnect(self, issue_id: str, websocket: WebSocket):
        if issue_id in self.active_connections:
            try:
                self.active_connections[issue_id].remove(websocket)
                if not self.active_connections[issue_id]:
                    del self.active_connections[issue_id]
                logger.info(f"WebSocket disconnected from issue {issue_id}")
            except ValueError:
                pass

    async def broadcast_to_issue(self, issue_id: str, message: Dict[str, Any]):
        """
        Send a JSON message to all clients connected to a specific issue's channel.
        """
        if issue_id in self.active_connections:
            dead_connections = []
            msg_str = json.dumps(message)
            for connection in self.active_connections[issue_id]:
                try:
                    await connection.send_text(msg_str)
                except Exception as e:
                    logger.warning(f"Error sending message to socket: {e}")
                    dead_connections.append(connection)
            
            # Clean up dead connections
            for dead in dead_connections:
                self.disconnect(issue_id, dead)

manager = ConnectionManager()
