"""
Discovery Service for Mesh
Central registry for agent lookup (or use mDNS for decentralized)
"""
import asyncio
import logging
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import aiohttp
from aiohttp import web

from mesh.protocol.message import Capability

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mesh.discovery")


@dataclass
class AgentRegistration:
    """Registered agent info"""
    agent_id: str
    endpoint: str
    capabilities: List[Capability] = field(default_factory=list)
    last_heartbeat: datetime = field(default_factory=datetime.utcnow)
    
    def is_alive(self, timeout_seconds: int = 60) -> bool:
        return datetime.utcnow() - self.last_heartbeat < timedelta(seconds=timeout_seconds)


class DiscoveryService:
    """
    Central discovery service for agent registration and lookup.
    In production, this could be replaced with mDNS or a distributed hash table.
    """
    
    def __init__(self, host: str = "0.0.0.0", port: int = 8888):
        self.host = host
        self.port = port
        self.registrations: Dict[str, AgentRegistration] = {}
        self.app = web.Application()
        self.runner: Optional[web.AppRunner] = None
        
        # Routes
        self.app.router.add_post("/register", self._handle_register)
        self.app.router.add_post("/heartbeat", self._handle_heartbeat)
        self.app.router.add_get("/agents", self._handle_list_agents)
        self.app.router.add_get("/agents/{agent_id}", self._handle_get_agent)
        self.app.router.add_get("/discover", self._handle_discover)
    
    async def _handle_register(self, request: web.Request) -> web.Response:
        """Register an agent"""
        try:
            data = await request.json()
            reg = AgentRegistration(
                agent_id=data["agent_id"],
                endpoint=data["endpoint"],
                capabilities=[
                    Capability(**cap) for cap in data.get("capabilities", [])
                ]
            )
            self.registrations[reg.agent_id] = reg
            logger.info(f"Registered agent: {reg.agent_id} at {reg.endpoint}")
            return web.json_response({"status": "registered"})
        except Exception as e:
            logger.error(f"Registration error: {e}")
            return web.json_response({"error": str(e)}, status=400)
    
    async def _handle_heartbeat(self, request: web.Request) -> web.Response:
        """Receive agent heartbeat"""
        try:
            data = await request.json()
            agent_id = data["agent_id"]
            if agent_id in self.registrations:
                self.registrations[agent_id].last_heartbeat = datetime.utcnow()
                return web.json_response({"status": "ok"})
            return web.json_response({"error": "Agent not found"}, status=404)
        except Exception as e:
            return web.json_response({"error": str(e)}, status=400)
    
    async def _handle_list_agents(self, request: web.Request) -> web.Response:
        """List all registered agents"""
        # Clean up dead agents
        alive = {
            aid: reg for aid, reg in self.registrations.items() 
            if reg.is_alive()
        }
        return web.json_response({
            "agents": [
                {
                    "agent_id": reg.agent_id,
                    "endpoint": reg.endpoint,
                    "capabilities": [cap.to_dict() for cap in reg.capabilities],
                    "last_heartbeat": reg.last_heartbeat.isoformat()
                }
                for reg in alive.values()
            ]
        })
    
    async def _handle_get_agent(self, request: web.Request) -> web.Response:
        """Get specific agent info"""
        agent_id = request.match_info["agent_id"]
        if agent_id in self.registrations:
            reg = self.registrations[agent_id]
            if reg.is_alive():
                return web.json_response({
                    "agent_id": reg.agent_id,
                    "endpoint": reg.endpoint,
                    "capabilities": [cap.to_dict() for cap in reg.capabilities]
                })
        return web.json_response({"error": "Agent not found"}, status=404)
    
    async def _handle_discover(self, request: web.Request) -> web.Response:
        """Discover agents by capability"""
        capability = request.query.get("capability")
        if not capability:
            return web.json_response({"error": "capability query param required"}, status=400)
        
        matching = []
        for reg in self.registrations.values():
            if reg.is_alive():
                for cap in reg.capabilities:
                    if cap.name == capability:
                        matching.append({
                            "agent_id": reg.agent_id,
                            "endpoint": reg.endpoint,
                            "capability": cap.to_dict()
                        })
                        break
        
        return web.json_response({"agents": matching})
    
    async def start(self):
        """Start discovery service"""
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, self.host, self.port)
        await site.start()
        logger.info(f"Discovery Service started on http://{self.host}:{self.port}")
    
    async def stop(self):
        """Stop discovery service"""
        if self.runner:
            await self.runner.cleanup()


class DiscoveryClient:
    """Client for interacting with discovery service"""
    
    def __init__(self, discovery_url: str):
        self.discovery_url = discovery_url
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        self._session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, *args):
        if self._session:
            await self._session.close()
    
    async def register(self, agent_id: str, endpoint: str, capabilities: List[Capability]):
        """Register agent with discovery service"""
        async with self._session.post(
            f"{self.discovery_url}/register",
            json={
                "agent_id": agent_id,
                "endpoint": endpoint,
                "capabilities": [cap.to_dict() for cap in capabilities]
            }
        ) as resp:
            return resp.status == 200
    
    async def heartbeat(self, agent_id: str):
        """Send heartbeat to discovery service"""
        async with self._session.post(
            f"{self.discovery_url}/heartbeat",
            json={"agent_id": agent_id}
        ) as resp:
            return resp.status == 200
    
    async def discover(self, capability: str) -> List[Dict]:
        """Discover agents by capability"""
        async with self._session.get(
            f"{self.discovery_url}/discover",
            params={"capability": capability}
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                return data.get("agents", [])
            return []
    
    async def get_agent(self, agent_id: str) -> Optional[Dict]:
        """Get agent info by ID"""
        async with self._session.get(
            f"{self.discovery_url}/agents/{agent_id}"
        ) as resp:
            if resp.status == 200:
                return await resp.json()
            return None
    
    async def list_agents(self) -> List[Dict]:
        """List all registered agents"""
        async with self._session.get(f"{self.discovery_url}/agents") as resp:
            if resp.status == 200:
                data = await resp.json()
                return data.get("agents", [])
            return []
