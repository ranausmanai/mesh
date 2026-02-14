"""
Mesh Ecosystem - Working Examples
Demonstrates all layers of the system in action.
"""
import asyncio
import sys
import os

# Add mesh to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mesh.core.agent import MeshRouter, Agent
from mesh.protocol.message import Capability, Task
from mesh.trust import CertificateAuthority, MockCryptoProvider, TrustNetwork
from mesh.economy import PaymentProcessor, EscrowManager, ReputationEngine
from mesh.coordination import TaskDecomposer, WorkflowEngine
from mesh.llm import MockLLMClient, AgentComposer
from mesh.marketplace import AgentRegistry, BiddingSystem, Marketplace, AgentListing


async def example_1_simple_coordination():
    """
    Example 1: Two Agents Coordinating
    
    Demonstrates:
    - Basic agent creation
    - Capability advertisement
    - Task delegation
    - Result retrieval
    """
    print("\n" + "=" * 70)
    print("📚 EXAMPLE 1: Simple Agent Coordination")
    print("=" * 70)
    print("""
Scenario: A Research Assistant delegates research tasks to a Specialist
- Research Assistant needs information on Python
- Specialist agent has research capabilities
- Research Assistant delegates and receives results
""")
    
    # Create the mesh network
    router = MeshRouter()
    
    # Create the Research Specialist agent
    specialist = Agent("research-specialist", router)
    specialist.add_capability(
        Capability(
            name="research.facts",
            description="Get facts about a topic",
            params={"topic": "string", "count": "number"}
        ),
        lambda t: [
            f"Fact {i+1} about {t.params.get('topic', 'unknown')}: "
            f"This is interesting information."
            for i in range(t.params.get("count", 3))
        ]
    )
    
    specialist.add_capability(
        Capability(
            name="research.summarize",
            description="Summarize a topic",
            params={"topic": "string", "max_length": "number"}
        ),
        lambda t: f"Summary of {t.params.get('topic')}: "
                  f"A fascinating subject with rich history and applications."[
                      :t.params.get("max_length", 100)
                  ]
    )
    
    print(f"🤖 Created specialist: {specialist.agent_id}")
    print(f"   Capabilities: {[c.name for c in specialist.capabilities]}")
    
    # Create the Research Assistant (client)
    assistant = Agent("research-assistant", router)
    print(f"🤖 Created assistant: {assistant.agent_id}")
    
    # Discover capabilities
    print("\n🔍 Discovering capabilities...")
    response = await assistant.discover(specialist.agent_id)
    if response:
        caps = response.payload.get("capabilities", [])
        print(f"   Found {len(caps)} capabilities")
    
    # Delegate research task
    print("\n📤 Delegating research task...")
    task = Task(
        capability="research.facts",
        params={"topic": "Artificial Intelligence", "count": 3}
    )
    
    result = await assistant.delegate(specialist.agent_id, task)
    print(f"📥 Received result:")
    for fact in result:
        print(f"   • {fact}")
    
    # Delegate summarization task
    print("\n📤 Delegating summarization task...")
    summary_task = Task(
        capability="research.summarize",
        params={"topic": "Artificial Intelligence", "max_length": 80}
    )
    
    summary = await assistant.delegate(specialist.agent_id, summary_task)
    print(f"📥 Summary: {summary}")
    
    print("\n✅ Example 1 complete!")
    return True


async def example_2_trust_and_identity():
    """
    Example 2: Trust and Identity
    
    Demonstrates:
    - Certificate creation
    - CA-issued certificates
    - Message signing
    - Trust network
    """
    print("\n" + "=" * 70)
    print("🔐 EXAMPLE 2: Trust and Identity")
    print("=" * 70)
    print("""
Scenario: An enterprise client verifies identities before delegating
- Root CA issues certificates to trusted agents
- Client verifies certificates before work
- Trust network tracks reputation
""")
    
    # Setup trust infrastructure
    crypto = MockCryptoProvider()
    ca = CertificateAuthority("agent://enterprise-ca", crypto)
    trust_network = TrustNetwork()
    trust_network.register_ca(ca)
    
    router = MeshRouter(trust_network)
    router.require_verification = True  # Require signed messages
    
    # Create verified workers
    print("\n📜 Issuing certificates...")
    
    worker1 = Agent("verified-coder-1", router)
    cert1 = ca.issue_certificate(
        worker1.agent_id,
        capabilities=["code.generate", "code.review"]
    )
    worker1.identity.register_with_ca(ca, ["code.generate", "code.review"])
    
    worker2 = Agent("verified-coder-2", router)
    cert2 = ca.issue_certificate(
        worker2.agent_id,
        capabilities=["code.generate"]
    )
    worker2.identity.register_with_ca(ca, ["code.generate"])
    
    print(f"   ✅ {worker1.agent_id} certified")
    print(f"   ✅ {worker2.agent_id} certified")
    
    # Create client with verification
    client = Agent("enterprise-client", router)
    client_cert = ca.issue_certificate(client.agent_id, ["orchestrate"])
    client.identity.register_with_ca(ca, ["orchestrate"])
    
    print(f"   ✅ {client.agent_id} certified")
    
    # Set up trust relationships
    trust_network.set_trust(client.agent_id, worker1.agent_id, 0.9)
    trust_network.set_trust(client.agent_id, worker2.agent_id, 0.8)
    
    print("\n🤝 Trust relationships established:")
    print(f"   Trust(client→worker1): {trust_network.get_trust(client.agent_id, worker1.agent_id)}")
    print(f"   Trust(client→worker2): {trust_network.get_trust(client.agent_id, worker2.agent_id)}")
    
    # Add capabilities to workers
    worker1.add_capability(
        Capability("code.generate", "Generate Python code", {}),
        lambda t: f"# Generated by verified worker 1\nprint('Hello from {t.params}')"
    )
    
    worker2.add_capability(
        Capability("code.generate", "Generate Python code", {}),
        lambda t: f"# Generated by verified worker 2\nprint('Hello from {t.params}')"
    )
    
    # Client discovers and selects based on trust
    print("\n🔍 Client discovering trusted agents...")
    trusted = router.get_trusted_agents(client.agent_id, min_trust=0.8)
    print(f"   Found {len(trusted)} trusted agents")
    
    # Delegate to most trusted
    if trusted:
        target = trusted[0]  # worker1 has higher trust
        print(f"\n📤 Delegating to most trusted: {target}")
        
        task = Task("code.generate", {"feature": "hello_world"})
        result = await client.delegate(target, task)
        print(f"📥 Result:\n{result}")
    
    # Check reputation scores
    print("\n📊 Trust Network Reputation:")
    for agent_id in [worker1.agent_id, worker2.agent_id, client.agent_id]:
        rep = trust_network.compute_reputation(agent_id)
        print(f"   {agent_id}: {rep:.2f}")
    
    print("\n✅ Example 2 complete!")
    return True


async def example_3_economic_flow():
    """
    Example 3: Economic Flow with Payments
    
    Demonstrates:
    - Wallet management
    - Escrow creation and release
    - Reputation from ratings
    - Dynamic pricing
    """
    print("\n" + "=" * 70)
    print("💰 EXAMPLE 3: Economic Flow")
    print("=" * 70)
    print("""
Scenario: A client pays for work through escrow
- Client posts task with budget
- Workers bid on the task
- Client funds escrow when accepting bid
- Work is completed and escrow released
- Both parties rate each other
""")
    
    # Setup economic infrastructure
    router = MeshRouter()
    processor = PaymentProcessor()
    escrow_mgr = EscrowManager(processor)
    rep_engine = ReputationEngine()
    marketplace = Marketplace(escrow_mgr)
    
    # Create client with funds
    client = Agent("startup-client", router)
    client_wallet = processor.get_wallet(client.agent_id)
    client_wallet.deposit("USD", 5000.0)
    client_wallet.deposit("ETH", 10.0)
    
    print(f"\n💳 Client wallet:")
    print(f"   USD: ${client_wallet.get_total_balance('USD')}")
    print(f"   ETH: {client_wallet.get_total_balance('ETH')}")
    
    # Create worker agents with capabilities and pricing
    workers = []
    for i in range(3):
        worker = Agent(f"freelancer-{i}", router)
        worker.add_capability(
            Capability("web.develop", "Web development", {}),
            lambda t, idx=i: f"Website built by freelancer {idx}"
        )
        
        # Register in marketplace
        listing = AgentListing(
            agent_id=worker.agent_id,
            endpoint=worker.endpoint,
            capabilities=[{"name": "web.develop"}],
            reputation_score=0.6 + (i * 0.1),
            hourly_rate=50 + (i * 25),
            total_tasks_completed=i * 5
        )
        marketplace.registry.register(listing)
        workers.append(worker)
        
        # Fund worker wallet
        worker_wallet = processor.get_wallet(worker.agent_id)
        worker_wallet.deposit("USD", 100.0)
    
    print(f"\n👨‍💻 Registered {len(workers)} freelancers in marketplace")
    
    # Client posts a task
    print("\n📋 Posting task request...")
    request = marketplace.bidding.post_request(
        requester_id=client.agent_id,
        title="Build Landing Page",
        description="Create a modern landing page for our product",
        required_capabilities=["web.develop"],
        budget={"min": 200, "max": 800, "currency": "USD"},
        deadline="2024-12-31T23:59:59"
    )
    print(f"   Request ID: {request.request_id}")
    
    # Workers place bids
    print("\n🏷️  Workers placing bids...")
    bids = []
    for i, worker in enumerate(workers):
        bid = marketplace.bidding.place_bid(
            request.request_id,
            worker.agent_id,
            amount=300 + (i * 100),
            timeline=24 + (i * 12),
            proposal=f"I can deliver in {24 + (i * 12)} hours with high quality"
        )
        if bid:
            bids.append(bid)
            print(f"   {worker.agent_id}: ${bid.amount} ({bid.proposed_timeline}hrs)")
    
    # Get bid recommendations
    print("\n💡 Bid recommendations:")
    recommended = marketplace.bidding.recommend_bids(request.request_id, "best_value")
    for i, bid in enumerate(recommended[:3]):
        listing = marketplace.registry.get_listing(bid.bidder_id)
        print(f"   {i+1}. {bid.bidder_id}: ${bid.amount} "
              f"(reputation: {listing.reputation_score:.2f})")
    
    # Client accepts best bid
    best_bid = recommended[0]
    print(f"\n✅ Accepting bid from {best_bid.bidder_id}")
    marketplace.bidding.accept_bid(request.request_id, best_bid.bid_id)
    
    # Create and fund escrow
    print(f"\n🔒 Creating escrow for ${best_bid.amount}...")
    escrow = escrow_mgr.create_escrow(
        client.agent_id,
        best_bid.bidder_id,
        amount=best_bid.amount,
        currency="USD",
        task_id=request.request_id,
        conditions={"on_delivery": True}
    )
    
    funded = escrow_mgr.fund_escrow(escrow.escrow_id)
    if funded:
        print(f"   Escrow funded: {escrow.escrow_id}")
        print(f"   Client balance: ${client_wallet.get_balance('USD')}")
    
    # Work is completed, release escrow
    print("\n✅ Work completed, releasing escrow...")
    escrow_mgr.release_escrow(escrow.escrow_id)
    
    worker_wallet = processor.get_wallet(best_bid.bidder_id)
    print(f"   Worker received: ${worker_wallet.get_balance('USD')}")
    
    # Record completion and exchange ratings
    print("\n⭐ Exchanging ratings...")
    rep_engine.record_task_completion(
        request.request_id, best_bid.bidder_id, client.agent_id, True
    )
    
    # Client rates worker
    rep_engine.add_rating(
        client.agent_id, best_bid.bidder_id, request.request_id,
        score=5.0, review="Excellent work, delivered on time!"
    )
    
    # Worker rates client
    rep_engine.add_rating(
        best_bid.bidder_id, client.agent_id, request.request_id,
        score=4.5, review="Clear requirements, prompt payment"
    )
    
    # Check updated reputations
    print("\n📊 Updated reputations:")
    for agent_id in [client.agent_id, best_bid.bidder_id]:
        rep = rep_engine.get_reputation(agent_id)
        print(f"   {agent_id}: {rep['normalized_score']:.2f}/5 "
              f"({rep['verified_ratings']} verified ratings)")
    
    print("\n✅ Example 3 complete!")
    return True


async def example_4_workflow_orchestration():
    """
    Example 4: Complex Workflow Orchestration
    
    Demonstrates:
    - Task decomposition
    - Workflow creation
    - Parallel execution
    - Multi-agent coordination
    """
    print("\n" + "=" * 70)
    print("⚙️  EXAMPLE 4: Workflow Orchestration")
    print("=" * 70)
    print("""
Scenario: Building a complete software product
- Product Manager decomposes project into phases
- Different specialists handle each phase
- Phases execute in parallel where possible
- Results are combined into final product
""")
    
    # Setup
    router = MeshRouter()
    decomposer = TaskDecomposer()
    
    # Create specialist agents
    architect = Agent("system-architect", router)
    architect.add_capability(
        Capability("design.architecture", "Design system architecture", {}),
        lambda t: {
            "architecture": "microservices",
            "components": ["api", "frontend", "database"],
            "tech_stack": ["Python", "React", "PostgreSQL"]
        }
    )
    
    coder = Agent("senior-developer", router)
    coder.add_capability(
        Capability("code.generate", "Generate implementation", {}),
        lambda t: f"""
# Generated Code for: {t.params.get('description', 'feature')}
class Application:
    def __init__(self):
        self.components = []
    
    def run(self):
        print("Application running")
        return True
"""
    )
    
    tester = Agent("qa-engineer", router)
    tester.add_capability(
        Capability("code.test", "Test implementation", {}),
        lambda t: {
            "tests_passed": 15,
            "tests_failed": 0,
            "coverage": "87%",
            "status": "passed"
        }
    )
    
    designer = Agent("ui-designer", router)
    designer.add_capability(
        Capability("design.ui", "Design user interface", {}),
        lambda t: {
            "screens": ["home", "dashboard", "settings"],
            "style": "modern minimalist",
            "assets": ["logo.svg", "icons.png"]
        }
    )
    
    print("\n👥 Specialist team assembled:")
    for agent in [architect, coder, tester, designer]:
        caps = [c.name for c in agent.capabilities]
        print(f"   • {agent.agent_id}: {caps}")
    
    # Create orchestrator
    orchestrator = Agent("product-manager", router)
    print(f"\n🎯 Orchestrator: {orchestrator.agent_id}")
    
    # Decompose project
    print("\n🧩 Decomposing project...")
    project_goal = "Build SaaS Analytics Platform"
    subtasks = decomposer.decompose(
        project_goal,
        {"requirements": "Real-time analytics, user management, dashboards"},
        "build"
    )
    
    print(f"   Project decomposed into {len(subtasks)} subtasks:")
    for st in subtasks:
        print(f"   • {st.name} ({st.capability})")
    
    # Analyze dependencies
    dependencies = decomposer.analyze_dependencies(subtasks)
    parallel_groups = decomposer.build_parallel_groups(subtasks, dependencies)
    
    print(f"\n⚡ Parallel execution groups: {len(parallel_groups)}")
    for i, group in enumerate(parallel_groups):
        print(f"   Group {i+1}: {group}")
    
    # Execute workflow
    print("\n🚀 Executing workflow...")
    workflow_engine = WorkflowEngine(router)
    
    # Create workflow definition
    from mesh.coordination import SubTask, WorkflowDefinition
    workflow_def = workflow_engine.create_workflow(
        name="Analytics Platform Build",
        description="Complete build workflow",
        steps=subtasks,
        owner=orchestrator.agent_id
    )
    
    print(f"   Workflow created: {workflow_def.workflow_id}")
    
    # Start workflow execution
    instance = await workflow_engine.start_workflow(
        workflow_def.workflow_id,
        orchestrator.agent_id
    )
    
    print(f"   Instance started: {instance.instance_id}")
    print(f"   Status: {instance.status.value}")
    
    # Wait a moment for execution
    await asyncio.sleep(1)
    
    # Check progress
    status = workflow_engine.get_instance_status(instance.instance_id)
    if status:
        progress = status.get("progress", {})
        print(f"\n📊 Progress:")
        print(f"   Total: {progress.get('total_steps', 0)}")
        print(f"   Completed: {progress.get('completed', 0)}")
        print(f"   Failed: {progress.get('failed', 0)}")
        print(f"   Running: {progress.get('running', 0)}")
    
    print("\n✅ Example 4 complete!")
    return True


async def example_5_llm_powered_orchestration():
    """
    Example 5: LLM-Powered Orchestration
    
    Demonstrates:
    - LLM task decomposition
    - Intelligent agent selection
    - Result synthesis
    - Complex multi-step reasoning
    """
    print("\n" + "=" * 70)
    print("🤖 EXAMPLE 5: LLM-Powered Orchestration")
    print("=" * 70)
    print("""
Scenario: AI Project Manager uses LLM to coordinate complex project
- LLM decomposes high-level goal into actionable tasks
- LLM selects best agents for each subtask
- LLM synthesizes results into coherent output
""")
    
    # Setup
    router = MeshRouter()
    llm = MockLLMClient()
    
    # Create diverse specialist pool
    specialists = {
        "research": Agent("research-lead", router),
        "coding": Agent("tech-lead", router),
        "design": Agent("creative-director", router),
        "marketing": Agent("growth-hacker", router)
    }
    
    # Add capabilities
    specialists["research"].add_capability(
        Capability("market.research", "Research market trends", {}),
        lambda t: {
            "market_size": "$10B",
            "growth_rate": "25% YoY",
            "key_players": ["Company A", "Company B"],
            "opportunities": ["AI integration", "Mobile-first"]
        }
    )
    
    specialists["coding"].add_capability(
        Capability("tech.assessment", "Assess technical feasibility", {}),
        lambda t: {
            "feasible": True,
            "timeline": "6 months",
            "tech_stack": ["Python", "TensorFlow", "AWS"],
            "risks": ["Scaling", "Data privacy"]
        }
    )
    
    specialists["design"].add_capability(
        Capability("ux.research", "Research user experience", {}),
        lambda t: {
            "user_personas": ["Enterprise", "SMB", "Individual"],
            "pain_points": ["Complexity", "Cost", "Integration"],
            "design_principles": ["Simplicity", "Speed", "Reliability"]
        }
    )
    
    specialists["marketing"].add_capability(
        Capability("go-to-market", "Develop GTM strategy", {}),
        lambda t: {
            "channels": ["Product-led growth", "Enterprise sales"],
            "pricing": {"freemium": True, " tiers": 3},
            "launch_strategy": "Beta → Public → Enterprise"
        }
    )
    
    print("\n👥 Specialist pool:")
    for role, agent in specialists.items():
        caps = [c.name for c in agent.capabilities]
        print(f"   • {role}: {agent.agent_id}")
        print(f"     Capabilities: {caps}")
    
    # Create AI Orchestrator
    ai_orchestrator = Agent("ai-project-manager", router)
    composer = AgentComposer(llm, router)
    
    print(f"\n🎯 AI Orchestrator: {ai_orchestrator.agent_id}")
    
    # High-level goal
    goal = "Launch AI-powered customer support platform"
    print(f"\n🎯 Goal: {goal}")
    
    # Use LLM to decompose and plan
    print("\n🧠 LLM decomposing goal...")
    llm_caps = composer.llm_caps
    decomposition = await llm_caps.decompose_task(goal, complexity="high")
    
    print(f"   Decomposed into {len(decomposition.get('subtasks', []))} phases:")
    for subtask in decomposition.get('subtasks', []):
        print(f"   • {subtask.get('name')} ({subtask.get('capability')})")
    
    # Execute plan
    print("\n🚀 Executing plan...")
    result = await composer.plan_and_execute(goal, ai_orchestrator)
    
    print(f"\n📊 Execution Results:")
    print(f"   Goal: {result['goal']}")
    print(f"   Subtasks executed: {len(result['executions'])}")
    
    print(f"\n📝 Synthesis:")
    synthesis = result['synthesis']
    print(f"   {synthesis[:200]}...")
    
    # Show individual results
    print(f"\n📋 Individual Results:")
    for exec_result in result['executions']:
        subtask = exec_result['subtask']
        result_data = exec_result['result']
        print(f"   • {subtask.get('name')}:")
        if isinstance(result_data, dict):
            for key, value in list(result_data.items())[:3]:
                print(f"     - {key}: {str(value)[:50]}")
    
    print("\n✅ Example 5 complete!")
    return True


async def run_all_examples():
    """Run all examples"""
    print("\n" + "=" * 70)
    print("🌟 MESH ECOSYSTEM - WORKING EXAMPLES")
    print("=" * 70)
    print("""
These examples demonstrate the complete Mesh ecosystem:

1. Simple Coordination    - Two agents working together
2. Trust and Identity     - Certificates and verification
3. Economic Flow          - Payments, escrow, and reputation
4. Workflow Orchestration - Multi-phase project execution
5. LLM-Powered Orch.      - AI-driven coordination

Let's begin!
""")
    
    examples = [
        example_1_simple_coordination,
        example_2_trust_and_identity,
        example_3_economic_flow,
        example_4_workflow_orchestration,
        example_5_llm_powered_orchestration,
    ]
    
    results = []
    for i, example in enumerate(examples, 1):
        try:
            success = await example()
            results.append((i, success, None))
        except Exception as e:
            print(f"\n❌ Example {i} failed: {e}")
            import traceback
            traceback.print_exc()
            results.append((i, False, str(e)))
    
    # Summary
    print("\n" + "=" * 70)
    print("📊 EXAMPLES SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for _, success, _ in results if success)
    for i, success, error in results:
        status = "✅ PASS" if success else f"❌ FAIL: {error}"
        print(f"   Example {i}: {status}")
    
    print(f"\n   Total: {passed}/{len(examples)} examples passed")
    print("=" * 70)
    
    return passed == len(examples)


if __name__ == "__main__":
    success = asyncio.run(run_all_examples())
    sys.exit(0 if success else 1)
