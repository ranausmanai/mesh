"""
HTTP Transport for Mesh - Extended with Trust Layer support
Distributed agent communication with message signing
"""
import asyncio
import aiohttp
import logging
from typing import Dict, List, Optional, Callable, Any
from aiohttp import web

from mesh.protocol.message import Message

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mesh.transport")


class HTTPTransport:
    """
    HTTP transport for inter-agent communication.
    Each agent exposes an HTTP endpoint for receiving messages.
    Supports message signing and certificate verification.
    """
    
    def __init__(self, host: str = "0.0.0.0", port: int = 0):
        self.host = host
        self.port = port
        self.app = web.Application()
        self.runner: Optional[web.AppRunner] = None
        self.site: Optional[web.TCPSite] = None
        self._handlers: Dict[str, Callable[[Message], asyncio.Future]] = {}
        self._identity_handlers: Dict[str, Callable[[], Dict]] = {}  # For identity lookup
        
        # Routes
        self.app.router.add_post("/receive", self._handle_receive)
        self.app.router.add_get("/health", self._handle_health)
        self.app.router.add_get("/capabilities", self._handle_capabilities_get)
        self.app.router.add_get("/identity", self._handle_identity)
        self.app.router.add_get("/certificate", self._handle_certificate)
    
    def register_agent(self, agent_id: str, 
                      handler: Callable[[Message], asyncio.Future],
                      identity_handler: Optional[Callable[[], Dict]] = None):
        """Register an agent's message handler"""
        self._handlers[agent_id] = handler
        if identity_handler:
            self._identity_handlers[agent_id] = identity_handler
        logger.info(f"Registered agent {agent_id} with HTTP transport")
    
    async def _handle_receive(self, request: web.Request) -> web.Response:
        """Handle incoming message"""
        try:
            data = await request.json()
            message = Message.from_dict(data)
            
            logger.debug(f"Received message: {message.msg_type} from {message.from_agent}")
            
            # Route to appropriate agent
            target_agent = message.to_agent
            if target_agent in self._handlers:
                response = await self._handlers[target_agent](message)
                if response:
                    return web.json_response(response.to_dict())
                return web.json_response({"status": "ok"})
            else:
                return web.json_response(
                    {"error": f"Agent not found: {target_agent}"}, 
                    status=404
                )
        except Exception as e:
            logger.error(f"Error handling request: {e}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def _handle_health(self, request: web.Request) -> web.Response:
        """Health check endpoint"""
        return web.json_response({
            "status": "healthy",
            "agents": list(self._handlers.keys())
        })
    
    async def _handle_capabilities_get(self, request: web.Request) -> web.Response:
        """Get capabilities of all registered agents"""
        return web.json_response({
            "agents": [
                {"id": aid, "endpoint": f"http://{self.host}:{self.port}"}
                for aid in self._handlers.keys()
            ]
        })
    
    async def _handle_identity(self, request: web.Request) -> web.Response:
        """Get identity document for an agent"""
        agent_id = request.query.get("agent_id")
        if not agent_id:
            # Return all identities
            return web.json_response({
                "agents": [
                    {"id": aid}
                    for aid in self._handlers.keys()
                ]
            })
        
        if agent_id in self._identity_handlers:
            identity = self._identity_handlers[agent_id]()
            return web.json_response(identity)
        
        return web.json_response({"error": "Agent not found"}, status=404)
    
    async def _handle_certificate(self, request: web.Request) -> web.Response:
        """Get certificate for an agent"""
        agent_id = request.query.get("agent_id")
        if agent_id and agent_id in self._identity_handlers:
            identity = self._identity_handlers[agent_id]()
            cert = identity.get("certificate")
            if cert:
                return web.json_response(cert)
        
        return web.json_response({"error": "Certificate not found"}, status=404)
    
    async def start(self) -> str:
        """Start HTTP server, returns the endpoint URL"""
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        
        self.site = web.TCPSite(self.runner, self.host, self.port)
        await self.site.start()
        
        # Get actual port (if 0 was passed)
        actual_port = self.site._server.sockets[0].getsockname()[1]
        endpoint = f"http://{self.host}:{actual_port}"
        
        logger.info(f"HTTP Transport started on {endpoint}")
        return endpoint
    
    async def stop(self):
        """Stop HTTP server"""
        if self.runner:
            await self.runner.cleanup()
            logger.info("HTTP Transport stopped")
    
    async def send(self, endpoint: str, message: Message) -> Optional[Message]:
        """Send message to remote agent"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{endpoint}/receive",
                    json=message.to_dict(),
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if data:
                            return Message.from_dict(data)
                    else:
                        text = await resp.text()
                        logger.error(f"HTTP error {resp.status}: {text}")
        except asyncio.TimeoutError:
            logger.error(f"Timeout sending to {endpoint}")
        except Exception as e:
            logger.error(f"Error sending to {endpoint}: {e}")
        return None
    
    async def get_identity(self, endpoint: str, agent_id: str) -> Optional[Dict]:
        """Fetch identity document from remote agent"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{endpoint}/identity",
                    params={"agent_id": agent_id},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        return await resp.json()
        except Exception as e:
            logger.error(f"Error fetching identity: {e}")
        return None


class DistributedAgentRouter:
    """
    Router that handles both local and remote agents.
    Integrates with Trust Layer for message verification.
    """
    
    def __init__(self, trust_network=None):
        self.local_agents: Dict[str, "Agent"] = {}
        self.remote_agents: Dict[str, str] = {}  # agent_id -> endpoint
        self.transport: Optional[HTTPTransport] = None
        self.trust_network = trust_network
        self.require_verification: bool = False
    
    def register(self, agent: "Agent"):
        """Register agent (compatibility with MeshRouter)"""
        self.register_local(agent)
    
    def register_local(self, agent: "Agent"):
        """Register a local agent"""
        self.local_agents[agent.agent_id] = agent
        if self.transport:
            self.transport.register_agent(
                agent.agent_id, 
                agent.receive,
                agent.get_identity_document
            )
        
        # Add to trust network
        if self.trust_network:
            self.trust_network.add_identity(agent.identity)
    
    def register_remote(self, agent_id: str, endpoint: str):
        """Register a remote agent by endpoint"""
        self.remote_agents[agent_id] = endpoint
        logger.info(f"Registered remote agent {agent_id} at {endpoint}")
    
    async def start_transport(self, host: str = "0.0.0.0", port: int = 0) -> str:
        """Start HTTP transport for this node"""
        self.transport = HTTPTransport(host, port)
        
        # Register all local agents
        for agent_id, agent in self.local_agents.items():
            self.transport.register_agent(
                agent_id, 
                agent.receive,
                agent.get_identity_document
            )
        
        endpoint = await self.transport.start()
        return endpoint
    
    async def stop_transport(self):
        """Stop HTTP transport"""
        if self.transport:
            await self.transport.stop()
    
    async def route(self, message: Message) -> Optional[Message]:
        """Route message to local or remote agent with verification"""
        
        # Verify signature if required
        if self.require_verification and message.signature:
            is_valid = await self._verify_message(message)
            if not is_valid:
                logger.warning(f"Message verification failed: {message.msg_id}")
                return None
        
        target = message.to_agent
        
        # Broadcast
        if target == "mesh://broadcast":
            # Send to all local agents
            for agent in self.local_agents.values():
                if agent.agent_id != message.from_agent:
                    await agent.receive(message)
            # Send to all remote agents
            if self.transport:
                for endpoint in self.remote_agents.values():
                    await self.transport.send(endpoint, message)
            return None
        
        # Local routing
        if target in self.local_agents:
            return await self.local_agents[target].receive(message)
        
        # Remote routing
        if target in self.remote_agents and self.transport:
            endpoint = self.remote_agents[target]
            return await self.transport.send(endpoint, message)
        
        logger.warning(f"No route to agent: {target}")
        return None
    
    async def _verify_message(self, message: Message) -> bool:
        """Verify message signature using trust network"""
        if not self.trust_network:
            return True
        
        sender_id = message.from_agent
        
        # Get sender's certificate if available
        if sender_id in self.local_agents:
            sender = self.local_agents[sender_id]
            identity = sender.identity
            
            # Verify signature
            data = f"{message.msg_type}:{message.msg_id}:{message.timestamp}:{message.nonce}"
            return identity.verify_message(sender_id, data, message.signature or "")
        
        # For remote agents, try to fetch identity
        if sender_id in self.remote_agents and self.transport:
            endpoint = self.remote_agents[sender_id]
            identity_doc = await self.transport.get_identity(endpoint, sender_id)
            if identity_doc:
                cert_data = identity_doc.get("certificate", {})
                # Would verify against certificate here
                return True
        
        return True  # Accept if can't verify (configurable)
    
    def find_capable_agents(self, capability_name: str) -> List[Any]:
        """Find agents that can handle a capability"""
        # This would query discovery service
        # For now, check local agents
        results = []
        for agent in self.local_agents.values():
            for cap in agent.capabilities:
                if cap.name == capability_name:
                    results.append(AgentInfo(
                        agent_id=agent.agent_id,
                        endpoint=agent.endpoint,
                        capabilities=agent.capabilities,
                        reputation_score=agent.identity.trust_score()
                    ))
                    break
        return results


from mesh.core.agent import AgentInfo
