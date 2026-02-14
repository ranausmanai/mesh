"""
Core Mesh - Enhanced Agent with Trust, Economic, and Coordination layers
"""
import asyncio
import json
import logging
from typing import Dict, List, Callable, Optional, Any, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import sys
import os

# Handle imports for both module and direct execution
if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from protocol.message import Message, Capability, Task
    from trust import IdentityManager, MockCryptoProvider, TrustNetwork
    from economy import PaymentProcessor, EscrowManager, ReputationEngine, PricingEngine, StakingManager
else:
    try:
        from ..protocol.message import Message, Capability, Task
        from ..trust import IdentityManager, MockCryptoProvider, TrustNetwork
        from ..economy import PaymentProcessor, EscrowManager, ReputationEngine, PricingEngine, StakingManager
    except ImportError:
        from protocol.message import Message, Capability, Task
        from trust import IdentityManager, MockCryptoProvider, TrustNetwork
        from economy import PaymentProcessor, EscrowManager, ReputationEngine, PricingEngine, StakingManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mesh.core")


@dataclass
class AgentInfo:
    """Information about a discovered agent"""
    agent_id: str
    endpoint: str
    capabilities: List[Capability] = field(default_factory=list)
    last_seen: datetime = field(default_factory=datetime.utcnow)
    reputation_score: float = 0.5
    
    def is_alive(self, timeout_seconds: int = 60) -> bool:
        return datetime.utcnow() - self.last_seen < timedelta(seconds=timeout_seconds)


class MeshRouter:
    """Routes messages between agents with trust verification"""
    
    def __init__(self, trust_network: Optional[TrustNetwork] = None):
        self.agents: Dict[str, "Agent"] = {}
        self.discovered: Dict[str, AgentInfo] = {}
        self.middleware: List[Callable[[Message], Optional[Message]]] = []
        self.trust_network = trust_network or TrustNetwork()
        self.require_verification: bool = False  # Set True to require signed messages
    
    def register(self, agent: "Agent"):
        """Register an agent with the router"""
        self.agents[agent.agent_id] = agent
        self.trust_network.add_identity(agent.identity)
        logger.info(f"Registered agent: {agent.agent_id}")
    
    def unregister(self, agent_id: str):
        """Remove an agent from the router"""
        if agent_id in self.agents:
            del self.agents[agent_id]
            logger.info(f"Unregistered agent: {agent_id}")
    
    async def route(self, message: Message) -> Optional[Message]:
        """Route a message to its destination with verification"""
        
        # Verify signature if required
        if self.require_verification and message.signature:
            is_valid = self._verify_message(message)
            if not is_valid:
                logger.warning(f"Message signature verification failed: {message.msg_id}")
                return None
        
        # Apply middleware
        for mw in self.middleware:
            message = mw(message)
            if message is None:
                return None
        
        target = message.to_agent
        
        # Broadcast
        if target == "mesh://broadcast":
            for agent in self.agents.values():
                if agent.agent_id != message.from_agent:
                    await agent.receive(message)
            return None
        
        # Direct routing
        if target in self.agents:
            return await self.agents[target].receive(message)
        
        # External agent (not in this process)
        if target in self.discovered:
            info = self.discovered[target]
            if info.is_alive():
                # Would make HTTP request to external endpoint
                logger.info(f"Would route to external agent: {target} at {info.endpoint}")
                return None
        
        logger.warning(f"No route to agent: {target}")
        return None
    
    def _verify_message(self, message: Message) -> bool:
        """Verify message signature"""
        sender_id = message.from_agent
        
        # Get sender's identity if known
        if sender_id in self.agents:
            identity = self.agents[sender_id].identity
            data = f"{message.msg_type}:{message.msg_id}:{message.timestamp}:{message.nonce}"
            return identity.verify_message(sender_id, data, message.signature or "")
        
        # Try to verify using discovered info
        return True  # Accept if can't verify (configurable)
    
    def update_discovery(self, agent_id: str, endpoint: str, capabilities: List[Capability],
                        reputation_score: float = 0.5):
        """Update discovery table"""
        self.discovered[agent_id] = AgentInfo(
            agent_id=agent_id,
            endpoint=endpoint,
            capabilities=capabilities,
            last_seen=datetime.utcnow(),
            reputation_score=reputation_score
        )
    
    def find_capable_agents(self, capability_name: str, 
                           min_reputation: float = 0.0) -> List[AgentInfo]:
        """Find agents that can handle a capability"""
        results = []
        for info in self.discovered.values():
            if info.is_alive() and info.reputation_score >= min_reputation:
                for cap in info.capabilities:
                    if cap.name == capability_name:
                        results.append(info)
                        break
        
        # Sort by reputation
        results.sort(key=lambda x: x.reputation_score, reverse=True)
        return results
    
    def get_trusted_agents(self, agent_id: str, min_trust: float = 0.5) -> List[str]:
        """Get agents trusted by a specific agent"""
        trusted = []
        for other_id in self.agents.keys():
            if other_id != agent_id:
                trust = self.trust_network.get_trust(agent_id, other_id)
                if trust >= min_trust:
                    trusted.append(other_id)
        return trusted


class Agent:
    """
    Enhanced Agent with Trust, Economic, and Coordination capabilities.
    """
    
    def __init__(self, agent_id: str, router: MeshRouter, endpoint: str = None):
        self.agent_id = f"agent://{agent_id}"
        self.router = router
        self.endpoint = endpoint or f"http://localhost:0/{agent_id}"
        self.capabilities: List[Capability] = []
        self.handlers: Dict[str, Callable[[Task], Any]] = {}
        self.pending_tasks: Dict[str, asyncio.Future] = {}
        self.message_log: List[Message] = []
        
        # Trust layer
        self.identity = IdentityManager(self.agent_id)
        self.identity.create_self_signed_cert([c.name for c in self.capabilities])
        
        # Economic layer (will be set externally)
        self.wallet_id: Optional[str] = None
        self.reputation_score: float = 0.5
        
        # Auto-register
        router.register(self)
    
    def add_capability(self, capability: Capability, handler: Callable[[Task], Any]):
        """Add a capability with its handler"""
        self.capabilities.append(capability)
        self.handlers[capability.name] = handler
        
        # Update certificate
        if self.identity.certificate:
            if capability.name not in self.identity.certificate.capabilities:
                self.identity.certificate.capabilities.append(capability.name)
        
        logger.info(f"Agent {self.agent_id} added capability: {capability.name}")
    
    async def receive(self, message: Message) -> Optional[Message]:
        """Handle incoming messages"""
        self.message_log.append(message)
        
        if message.msg_type == "DISCOVER":
            return self._handle_discover(message)
        
        elif message.msg_type == "CAPABILITIES":
            return self._handle_capabilities(message)
        
        elif message.msg_type == "TASK":
            return await self._handle_task(message)
        
        elif message.msg_type == "RESULT":
            return self._handle_result(message)
        
        elif message.msg_type == "HEARTBEAT":
            return None
        
        elif message.msg_type == "BID":
            return await self._handle_bid(message)
        
        elif message.msg_type == "PAYMENT":
            return await self._handle_payment(message)
        
        elif message.msg_type == "RATING":
            return await self._handle_rating(message)
        
        return None
    
    def _handle_discover(self, message: Message) -> Message:
        """Respond with capabilities"""
        response = Message.capabilities(self.agent_id, message.from_agent, self.capabilities)
        
        # Sign the response
        data = f"{response.msg_type}:{response.msg_id}:{response.timestamp}:{response.nonce}"
        response.signature = self.identity.sign_message(data)
        response.certificate_hash = self.identity.certificate.hash() if self.identity.certificate else None
        
        return response
    
    def _handle_capabilities(self, message: Message) -> None:
        """Update discovery table with remote capabilities"""
        caps = [Capability.from_dict(c) for c in message.payload.get("capabilities", [])]
        
        # Get reputation from trust network
        rep = self.router.trust_network.compute_reputation(message.from_agent)
        
        self.router.update_discovery(message.from_agent, "", caps, rep)
        logger.info(f"Discovered {len(caps)} capabilities from {message.from_agent}")
    
    async def _handle_task(self, message: Message) -> Optional[Message]:
        """Execute a delegated task"""
        from mesh.protocol.message import Task
        
        task_data = message.payload.get("task", {})
        task = Task.from_dict(task_data)
        
        handler = self.handlers.get(task.capability)
        if not handler:
            return Message.result(
                self.agent_id, message.from_agent, message.msg_id,
                "error", error=f"Capability not found: {task.capability}"
            )
        
        try:
            # Execute handler
            if asyncio.iscoroutinefunction(handler):
                result = await handler(task)
            else:
                result = handler(task)
            
            return Message.result(
                self.agent_id, message.from_agent, message.msg_id,
                "success", result=result
            )
        except Exception as e:
            logger.error(f"Task execution failed: {e}")
            return Message.result(
                self.agent_id, message.from_agent, message.msg_id,
                "error", error=str(e)
            )
    
    def _handle_result(self, message: Message) -> None:
        """Handle task result"""
        task_id = message.payload.get("taskId")
        if task_id in self.pending_tasks:
            future = self.pending_tasks.pop(task_id)
            if message.payload.get("status") == "success":
                future.set_result(message.payload.get("result"))
            else:
                future.set_exception(Exception(message.payload.get("error")))
    
    async def _handle_bid(self, message: Message) -> Optional[Message]:
        """Handle bid message (default: no-op)"""
        logger.debug(f"Received bid from {message.from_agent}")
        return None
    
    async def _handle_payment(self, message: Message) -> Optional[Message]:
        """Handle payment message (default: no-op)"""
        logger.info(f"Received payment notification from {message.from_agent}")
        return None
    
    async def _handle_rating(self, message: Message) -> Optional[Message]:
        """Handle rating message (default: no-op)"""
        score = message.payload.get("score", 0)
        logger.info(f"Received rating {score}/5 from {message.from_agent}")
        return None
    
    async def send(self, message: Message, sign: bool = True) -> Optional[Message]:
        """Send a message through the router"""
        if sign:
            # Sign the message
            data = f"{message.msg_type}:{message.msg_id}:{message.timestamp}:{message.nonce}"
            message.signature = self.identity.sign_message(data)
            message.certificate_hash = self.identity.certificate.hash() if self.identity.certificate else None
        
        return await self.router.route(message)
    
    async def discover(self, target_agent: str) -> Optional[Message]:
        """Query capabilities of another agent"""
        msg = Message.discover(self.agent_id, target_agent)
        response = await self.send(msg)
        
        # Process the response to update discovery table
        if response and response.msg_type == "CAPABILITIES":
            caps = [Capability.from_dict(c) for c in response.payload.get("capabilities", [])]
            
            # Verify certificate if present
            if response.certificate_hash:
                valid, reason = self.router.trust_network.verify_identity(
                    response.from_agent, 
                    AgentCertificate(agent_id=response.from_agent, public_key="", 
                                   issued_at="", expires_at="", issuer="")
                )
                if not valid:
                    logger.warning(f"Certificate verification failed for {response.from_agent}: {reason}")
            
            rep = self.router.trust_network.compute_reputation(response.from_agent)
            self.router.update_discovery(response.from_agent, "", caps, rep)
        
        return response
    
    async def delegate(self, target_agent: str, task: Task) -> Any:
        """Delegate a task and wait for result"""
        task_id = str(id(task))
        future = asyncio.get_event_loop().create_future()
        self.pending_tasks[task_id] = future
        
        callback = f"{self.agent_id}/callback/{task_id}"
        msg = Message.task(self.agent_id, target_agent, task, callback)
        msg.msg_id = task_id
        
        response = await self.send(msg)
        
        # If response came back immediately (local routing), process it
        if response and response.msg_type == "RESULT":
            self.pending_tasks.pop(task_id, None)
            if response.payload.get("status") == "success":
                return response.payload.get("result")
            else:
                raise Exception(response.payload.get("error"))
        
        # Otherwise wait for async callback
        try:
            result = await asyncio.wait_for(future, timeout=30.0)
            return result
        except asyncio.TimeoutError:
            self.pending_tasks.pop(task_id, None)
            raise TimeoutError(f"Task delegation to {target_agent} timed out")
    
    async def heartbeat(self):
        """Send periodic heartbeat"""
        msg = Message.heartbeat(self.agent_id)
        await self.send(msg, sign=False)
    
    def get_message_log(self) -> List[Message]:
        """Get message history for debugging"""
        return self.message_log.copy()
    
    def get_identity_document(self) -> Dict:
        """Get identity document for sharing"""
        return self.identity.get_identity_document()
    
    def sign_data(self, data: str) -> str:
        """Sign data with agent's key"""
        return self.identity.sign_message(data)


__all__ = ["Agent", "MeshRouter", "AgentInfo"]
