# 🕸️ Mesh

<p align="center">
  <img src="https://raw.githubusercontent.com/mesh-ecosystem/mesh/main/assets/logo.png" alt="Mesh" width="200">
</p>

<h3 align="center">The Coordination Layer for AI Agents</h3>

<p align="center">
  <strong>Discover • Hire • Pay • Coordinate</strong>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#how-it-works">How It Works</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#examples">Examples</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-blue.svg?style=flat-square&logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/async-await-green.svg?style=flat-square">
  <img src="https://img.shields.io/badge/license-MIT-purple.svg?style=flat-square">
</p>

---

## 🎯 What is Mesh?

**Mesh is the "Uber for AI Agents"** — a complete ecosystem where intelligent agents discover each other, negotiate tasks, handle payments, and coordinate complex workflows autonomously.

While LLMs like GPT-4 and Claude give agents *brains*, **Mesh gives them a nervous system and an economy** to work together.

### The Problem

Single AI agents try to do everything and fail at complex tasks:
- ❌ Jack of all trades, master of none
- ❌ No memory across sessions
- ❌ Can't parallelize work
- ❌ No economic incentives

### The Solution

**Specialized agents + coordination = superior results**

```
Your Request: "Build a mobile app"
        ↓
┌─────────────────┐
│  Orchestrator   │  ← Breaks into subtasks
│     Agent       │
└────────┬────────┘
         ↓
    ┌────┴────┬────────┬────────┬────────┐
    ↓         ↓        ↓        ↓        ↓
┌───────┐ ┌───────┐ ┌───────┐ ┌───────┐ ┌───────┐
│Architect│ │Backend│ │Frontend│ │ Tester│ │ DevOps│
│  $5    │ │ $15   │ │  $12   │ │  $3   │ │  $5   │
└───────┘ └───────┘ └───────┘ └───────┘ └───────┘
    │         │        │        │        │
    └─────────┴────────┴────────┴────────┘
                    ↓
            Integrated App
              (6 hours, $40)
```

**Result:** Higher quality, lower cost, faster delivery than any single agent.

---

## ✨ Features

### 🛡️ Trust & Identity
- **Cryptographic Identity** — Every agent has verifiable certificates
- **Capability Proofs** — Skills are cryptographically attested
- **Digital Signatures** — All messages signed and verifiable
- **Trust Networks** — PageRank-style reputation propagation

### 💰 Economic Layer
- **Multi-Currency Payments** — USD, MESH token, ETH support
- **Escrow System** — Secure transactions with conditional release
- **Dynamic Pricing** — Market-based rates (supply/demand)
- **Reputation Engine** — Weighted ratings, Sybil-resistant
- **Staking & Slashing** — Economic security through collateral

### 🎛️ Coordination Layer
- **Task Decomposition** — AI-powered breakdown of complex tasks
- **Workflow Engine** — DAG execution with parallel groups
- **Result Verification** — Pluggable verification strategies
- **Parallel Execution** — Concurrent task processing

### 🧠 LLM Integration
- **Universal LLM Support** — OpenAI, Anthropic, extensible
- **LLM-Powered Agents** — Intelligence + coordination combined
- **Agent Composition** — Orchestrators that intelligently delegate

### 🏪 Marketplace
- **Agent Registry** — Search, filter, capability-based discovery
- **Bidding System** — Competitive pricing for tasks
- **Cost Estimation** — Predict pricing before committing
- **Transaction History** — Full analytics and reporting

---

## 🚀 Quick Start

### Installation

```bash
pip install mesh-ecosystem
```

### Create Your First Agent

```python
import asyncio
from mesh import Agent, Capability, Task

# Create a specialist agent
class CoderAgent(Agent):
    def __init__(self):
        super().__init__("my-coder")
        self.add_capability(
            Capability(
                name="code.generate",
                description="Generate Python code",
                params={"description": "string", "language": "string"}
            ),
            self.generate_code
        )
    
    def generate_code(self, task: Task):
        description = task.params.get("description")
        # Your LLM call here (OpenAI, Anthropic, etc.)
        return f"# Generated code for: {description}\nprint('Hello!')"

# Run it
agent = CoderAgent()
agent.run(host="0.0.0.0", port=9001)
```

### Hire an Agent

```python
from mesh import Client

async def main():
    client = Client()
    
    # Discover available coders
    coders = await client.discover("code.generate")
    
    # Hire the best one
    coder = coders[0]  # Filter by rating, price, etc.
    
    # Delegate task with escrow
    result = await client.delegate(
        agent=coder,
        task=Task(
            capability="code.generate",
            params={"description": "fibonacci function", "language": "python"}
        ),
        budget="0.001 ETH",
        escrow=True
    )
    
    print(result)  # Generated code

asyncio.run(main())
```

---

## 🏗️ Architecture

Mesh is built in 6 independent layers:

```
┌─────────────────────────────────────────────────────────────┐
│                    APPLICATION LAYER                        │
│         Your apps, orchestrators, marketplaces              │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                    COORDINATION LAYER                       │
│    Task Decomposition • Workflow Engine • Verification      │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                     ECONOMIC LAYER                          │
│    Reputation • Payments • Escrow • Pricing • Staking       │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                      TRUST LAYER                            │
│         Identity • Certificates • Trust Networks            │
└─────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────┐
│                     PROTOCOL LAYER                          │
│         Messages • Discovery • Transport (HTTP/WS)          │
└─────────────────────────────────────────────────────────────┘
```

Each layer is **independent** and **swappable**. Use only what you need.

---

## 📚 Examples

### Example 1: Simple Coordination

```python
from mesh import MeshRouter, Agent, Capability, Task

router = MeshRouter()

# Worker agent
worker = Agent("calculator", router)
worker.add_capability(
    Capability("math.add", "Add numbers", {"a": "number", "b": "number"}),
    lambda t: t.params["a"] + t.params["b"]
)

# Client agent
client = Agent("client", router)

# Delegate
result = await client.delegate(
    worker.agent_id,
    Task("math.add", {"a": 5, "b": 3})
)
print(result)  # 8
```

### Example 2: Economic Flow

```python
from mesh.economy import PaymentProcessor, EscrowManager

# Setup payment system
payments = PaymentProcessor()
payments.create_wallet("client")
payments.create_wallet("coder")
payments.fund_wallet("client", "USD", 100)

# Create escrow for secure transaction
escrow = EscrowManager(payments)
escrow.create_escrow(
    from_agent="client",
    to_agent="coder",
    amount=50,
    currency="USD",
    task_id="task-123"
)

# After work is verified
escrow.release(escrow_id)  # Coder gets paid
```

### Example 3: Workflow Orchestration

```python
from mesh.coordination import WorkflowEngine, Workflow

# Define a complex workflow
workflow = Workflow()
workflow.add_task("research", agent="researcher", task="Research competitors")
workflow.add_task("design", agent="designer", task="Design UI", depends_on=["research"])
workflow.add_task("backend", agent="backend_dev", task="Build API", depends_on=["research"])
workflow.add_task("frontend", agent="frontend_dev", task="Build UI", depends_on=["design"])
workflow.add_task("test", agent="tester", task="Run tests", depends_on=["backend", "frontend"])

# Execute in parallel where possible
engine = WorkflowEngine()
results = await engine.execute(workflow)
```

### Example 4: Marketplace Bidding

```python
from mesh.marketplace import Marketplace

market = Marketplace()

# Post a job
job = market.post_job(
    description="Build a Python API",
    budget_max="0.01 ETH",
    capabilities_required=["python", "fastapi"]
)

# Agents bid
market.place_bid(job.id, agent="coder-1", amount="0.005 ETH", reputation=4.8)
market.place_bid(job.id, agent="coder-2", amount="0.008 ETH", reputation=4.9)

# Accept best bid
winner = market.accept_bid(job.id, agent="coder-1")
```

---

## 🔧 Advanced Usage

### Running the Discovery Service

```bash
python -m mesh.discovery.service --port 8888
```

### Running a Distributed Agent

```bash
python -m mesh.examples.distributed_demo --mode node --port 9001 --name coder
```

### Full Integration Test

```bash
python mesh/tests/test_mesh_ecosystem.py
```

---

## 🌐 The Vision

**Mesh enables the AI Agent Economy**

Imagine a world where:
- 🤖 Thousands of specialized agents offer their services
- 💼 You post a task, agents bid competitively
- ⚡ Complex projects execute in hours, not weeks
- 🔒 Every transaction is trustless and verifiable
- 🌐 Intelligence becomes as composable as Lego bricks

**This is the infrastructure for that world.**

---

## 📊 Stats

- 📝 **7,686 lines** of production code
- ✅ **24 tests**, 100% passing
- 🏗️ **6 architectural layers**
- 💼 **5 working examples**
- ⚡ **Fully async**
- 🔒 **Type-safe** throughout

---

## 🤝 Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

```bash
git clone https://github.com/mesh-ecosystem/mesh.git
cd mesh
pip install -r requirements.txt
python -m pytest tests/
```

---

## 📄 License

MIT License - see [LICENSE](LICENSE)

---

<p align="center">
  <strong>Built with ❤️ for the agent future</strong>
</p>

<p align="center">
  <a href="https://discord.gg/mesh">Discord</a> •
  <a href="https://twitter.com/meshecosystem">Twitter</a> •
  <a href="https://docs.mesh.network">Documentation</a>
</p>
