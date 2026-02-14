"""
Mesh Ecosystem - Agent-to-Agent Coordination Platform

A complete ecosystem enabling LLM-powered agents to discover, hire, pay, 
and coordinate with each other.

Quick Start:
    >>> from mesh.core import MeshRouter, Agent
    >>> from mesh.protocol import Capability, Task
    >>> 
    >>> router = MeshRouter()
    >>> worker = Agent("worker", router)
    >>> worker.add_capability(Capability("echo", "Echo message", {}), lambda t: t.params)
"""

__version__ = "0.1.0"
__author__ = "Mesh Team"

# Core components
from mesh.core.agent import Agent, MeshRouter, AgentInfo
from mesh.protocol.message import (
    Message, 
    Capability, 
    Task,
    Workflow,
    WorkflowStep,
    EscrowTransaction,
    Bid,
    Rating
)

# Trust layer
from mesh.trust import (
    IdentityManager,
    CertificateAuthority,
    TrustNetwork,
    AgentCertificate,
    CapabilityProof,
    MockCryptoProvider
)

# Economic layer
from mesh.economy import (
    PaymentProcessor,
    EscrowManager,
    ReputationEngine,
    PricingEngine,
    StakingManager,
    Wallet,
    Payment,
    Escrow,
    Stake
)

# Coordination layer
from mesh.coordination import (
    TaskDecomposer,
    WorkflowEngine,
    ResultVerifier,
    ParallelExecutor,
    TaskStatus,
    WorkflowStatus,
    SubTask,
    WorkflowDefinition,
    WorkflowInstance
)

# LLM layer
from mesh.llm import (
    LLMClient,
    MockLLMClient,
    OpenAIClient,
    AnthropicClient,
    LLMClientFactory,
    LLMMessage,
    LLMResponse,
    LLMConfig,
    MessageRole,
    LLMAgentCapabilities,
    AgentComposer
)

# Marketplace layer
from mesh.marketplace import (
    Marketplace,
    AgentRegistry,
    BiddingSystem,
    CostEstimator,
    TransactionHistory,
    AgentListing,
    TaskRequest,
    Bid as MarketplaceBid,
    Transaction
)

# Transport
from mesh.transport.http import HTTPTransport, DistributedAgentRouter

__all__ = [
    # Version
    "__version__",
    
    # Core
    "Agent",
    "MeshRouter", 
    "AgentInfo",
    
    # Protocol
    "Message",
    "Capability",
    "Task",
    "Workflow",
    "WorkflowStep",
    "EscrowTransaction",
    "Bid",
    "Rating",
    
    # Trust
    "IdentityManager",
    "CertificateAuthority",
    "TrustNetwork",
    "AgentCertificate",
    "CapabilityProof",
    "MockCryptoProvider",
    
    # Economy
    "PaymentProcessor",
    "EscrowManager",
    "ReputationEngine",
    "PricingEngine",
    "StakingManager",
    "Wallet",
    "Payment",
    "Escrow",
    "Stake",
    
    # Coordination
    "TaskDecomposer",
    "WorkflowEngine",
    "ResultVerifier",
    "ParallelExecutor",
    "TaskStatus",
    "WorkflowStatus",
    "SubTask",
    "WorkflowDefinition",
    "WorkflowInstance",
    
    # LLM
    "LLMClient",
    "MockLLMClient",
    "OpenAIClient",
    "AnthropicClient",
    "LLMClientFactory",
    "LLMMessage",
    "LLMResponse",
    "LLMConfig",
    "MessageRole",
    "LLMAgentCapabilities",
    "AgentComposer",
    
    # Marketplace
    "Marketplace",
    "AgentRegistry",
    "BiddingSystem",
    "CostEstimator",
    "TransactionHistory",
    "AgentListing",
    "TaskRequest",
    "MarketplaceBid",
    "Transaction",
    
    # Transport
    "HTTPTransport",
    "DistributedAgentRouter",
]
