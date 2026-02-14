"""
Comprehensive Mesh Ecosystem Tests
Tests all layers: Trust, Economy, Coordination, LLM, and Marketplace
"""
import asyncio
import sys
import os

# Setup paths
TEST_DIR = os.path.dirname(os.path.abspath(__file__))
MESH_DIR = os.path.dirname(TEST_DIR)
WORKSPACE_DIR = os.path.dirname(MESH_DIR)

sys.path.insert(0, WORKSPACE_DIR)
sys.path.insert(0, MESH_DIR)

import mesh
from mesh.core.agent import MeshRouter, Agent
from mesh.protocol.message import Message, Capability, Task
from mesh.trust import IdentityManager, CertificateAuthority, TrustNetwork, MockCryptoProvider
from mesh.economy import PaymentProcessor, EscrowManager, ReputationEngine, PricingEngine, StakingManager
from mesh.coordination import TaskDecomposer, WorkflowEngine, ResultVerifier, ParallelExecutor
from mesh.llm import MockLLMClient, LLMAgentCapabilities, AgentComposer
from mesh.marketplace import AgentRegistry, BiddingSystem, CostEstimator, TransactionHistory, Marketplace, AgentListing, TaskRequest, Bid as MarketplaceBid, Transaction


# =============================================================================
# TRUST & IDENTITY LAYER TESTS
# =============================================================================

async def test_identity_management():
    """Test agent identity creation and certificates"""
    print("\n🔐 TEST: Identity Management")
    print("-" * 50)
    
    crypto = MockCryptoProvider()
    
    # Create identity
    identity = IdentityManager("agent://test-agent", crypto)
    cert = identity.create_self_signed_cert(["code.generate", "code.review"])
    
    assert cert is not None, "Certificate creation failed"
    assert cert.agent_id == "agent://test-agent"
    assert "code.generate" in cert.capabilities
    assert not cert.is_expired()
    
    valid, reason = cert.is_valid()
    assert valid, f"Certificate invalid: {reason}"
    
    print(f"  ✅ Self-signed certificate created")
    print(f"  📜 Certificate hash: {cert.hash()[:16]}...")
    print(f"  🔑 Public key: {cert.public_key[:32]}...")
    
    # Test signing
    data = "test message"
    signature = identity.sign_message(data)
    assert len(signature) > 0, "Signing failed"
    
    # Test verification
    verified = identity.verify_message("agent://test-agent", data, signature)
    assert verified, "Signature verification failed"
    
    print(f"  ✅ Message signing/verification works")
    
    return True


async def test_certificate_authority():
    """Test Certificate Authority operations"""
    print("\n📜 TEST: Certificate Authority")
    print("-" * 50)
    
    crypto = MockCryptoProvider()
    ca = CertificateAuthority("agent://root-ca", crypto)
    
    # Issue certificate
    cert = ca.issue_certificate(
        "agent://verified-agent",
        capabilities=["research.summarize", "research.facts"],
        validity_days=365
    )
    
    assert cert is not None
    assert cert.issuer == "agent://root-ca"
    
    # Verify certificate
    valid, reason = ca.verify_certificate(cert)
    assert valid, reason
    
    print(f"  ✅ CA-issued certificate created")
    print(f"  ✅ Certificate verified by CA")
    
    # Test revocation
    ca.revoke_certificate("agent://verified-agent", "Test revocation")
    valid, reason = ca.verify_certificate(cert)
    assert not valid, "Revoked certificate should be invalid"
    
    print(f"  ✅ Certificate revocation works")
    
    return True


async def test_trust_network():
    """Test trust network and reputation"""
    print("\n🕸️  TEST: Trust Network")
    print("-" * 50)
    
    network = TrustNetwork()
    
    # Create identities
    crypto = MockCryptoProvider()
    for i in range(3):
        identity = IdentityManager(f"agent://node-{i}", crypto)
        identity.create_self_signed_cert()
        network.add_identity(identity)
    
    # Set trust relationships
    network.set_trust("agent://node-0", "agent://node-1", 0.9)
    network.set_trust("agent://node-1", "agent://node-2", 0.8)
    network.set_trust("agent://node-2", "agent://node-0", 0.7)
    
    # Test trust retrieval
    trust_0_1 = network.get_trust("agent://node-0", "agent://node-1")
    assert trust_0_1 == 0.9
    
    print(f"  ✅ Trust relationships set")
    print(f"  📊 Trust(0→1): {trust_0_1}")
    
    # Test reputation computation
    rep_0 = network.compute_reputation("agent://node-0")
    assert rep_0 > 0
    
    print(f"  📈 Reputation(node-0): {rep_0:.2f}")
    
    # Test trusted path finding
    path = network.find_trusted_path("agent://node-0", "agent://node-2", min_trust=0.5)
    assert path is not None
    assert len(path) > 0
    
    print(f"  🔍 Trusted path found: {' → '.join(path)}")
    
    return True


# =============================================================================
# ECONOMIC LAYER TESTS
# =============================================================================

async def test_payment_system():
    """Test payment processing"""
    print("\n💳 TEST: Payment System")
    print("-" * 50)
    
    processor = PaymentProcessor()
    
    # Create wallets and deposit funds
    wallet1 = processor.get_wallet("agent://buyer")
    wallet2 = processor.get_wallet("agent://seller")
    
    wallet1.deposit("USD", 1000.0)
    wallet2.deposit("USD", 100.0)
    
    assert wallet1.get_balance("USD") == 1000.0
    print(f"  💰 Buyer wallet: ${wallet1.get_balance('USD')}")
    print(f"  💰 Seller wallet: ${wallet2.get_balance('USD')}")
    
    # Create and execute payment
    payment = processor.create_payment(
        "agent://buyer", "agent://seller",
        amount=100.0, currency="USD"
    )
    
    assert payment is not None
    success = processor.execute_payment(payment.payment_id)
    assert success
    
    assert wallet1.get_balance("USD") == 900.0
    assert wallet2.get_balance("USD") == 200.0
    
    print(f"  ✅ Payment executed: ${payment.amount}")
    print(f"  💰 Buyer balance: ${wallet1.get_balance('USD')}")
    print(f"  💰 Seller balance: ${wallet2.get_balance('USD')}")
    
    return True


async def test_escrow_system():
    """Test escrow functionality"""
    print("\n🔒 TEST: Escrow System")
    print("-" * 50)
    
    processor = PaymentProcessor()
    escrow_mgr = EscrowManager(processor)
    
    # Setup wallets
    buyer_wallet = processor.get_wallet("agent://buyer")
    seller_wallet = processor.get_wallet("agent://seller")
    buyer_wallet.deposit("USD", 500.0)
    seller_wallet.deposit("USD", 50.0)
    
    # Create and fund escrow
    escrow = escrow_mgr.create_escrow(
        "agent://buyer", "agent://seller",
        amount=200.0, currency="USD",
        task_id="task-123"
    )
    
    assert escrow is not None
    print(f"  📦 Escrow created: {escrow.escrow_id}")
    
    funded = escrow_mgr.fund_escrow(escrow.escrow_id)
    assert funded
    assert escrow.status == "funded"
    print(f"  🔒 Escrow funded: ${escrow.amount}")
    
    # Release escrow
    released = escrow_mgr.release_escrow(escrow.escrow_id)
    assert released
    assert escrow.status == "released"
    
    print(f"  ✅ Escrow released to seller")
    print(f"  💰 Seller balance: ${seller_wallet.get_balance('USD')}")
    
    return True


async def test_reputation_system():
    """Test reputation and ratings"""
    print("\n⭐ TEST: Reputation System")
    print("-" * 50)
    
    rep_engine = ReputationEngine()
    
    # Record task completions
    rep_engine.record_task_completion("task-1", "agent://worker", "agent://requester", True)
    rep_engine.record_task_completion("task-2", "agent://worker", "agent://requester", True)
    
    # Add verified rating
    rep_engine.add_rating(
        "agent://requester", "agent://worker", "task-1",
        score=5.0, review="Excellent work!"
    )
    
    # Add unverified rating (should count less)
    rep_engine.add_rating(
        "agent://stranger", "agent://worker", "task-999",
        score=3.0, review="Okay"
    )
    
    # Check reputation
    rep = rep_engine.get_reputation("agent://worker")
    
    assert rep["total_ratings"] == 2
    assert rep["verified_ratings"] == 1
    assert rep["score"] > 0
    
    print(f"  ⭐ Reputation score: {rep['normalized_score']:.2f}/5")
    print(f"  📊 Total ratings: {rep['total_ratings']} (verified: {rep['verified_ratings']})")
    
    return True


async def test_pricing_engine():
    """Test dynamic pricing"""
    print("\n💰 TEST: Pricing Engine")
    print("-" * 50)
    
    rep_engine = ReputationEngine()
    pricing = PricingEngine(rep_engine)
    
    # Set base rates
    pricing.set_base_rate("agent://coder-1", "code.generate", 50.0)
    pricing.set_base_rate("agent://coder-2", "code.generate", 75.0)
    
    # Record demand
    pricing.record_demand("code.generate", quantity=50)
    
    # Estimate cost
    estimate = pricing.estimate_cost("agent://coder-1", "code.generate", complexity=1.5)
    
    assert "estimated_price" in estimate
    assert estimate["estimated_price"] > 0
    
    print(f"  💵 Base rate: ${estimate['base_rate']}/hr")
    print(f"  💵 Estimated price: ${estimate['estimated_price']}")
    print(f"  📈 Reputation multiplier: {estimate['reputation_multiplier']:.2f}x")
    print(f"  📈 Demand multiplier: {estimate['demand_multiplier']:.2f}x")
    
    return True


async def test_staking():
    """Test staking and slashing"""
    print("\n🥩 TEST: Staking System")
    print("-" * 50)
    
    processor = PaymentProcessor()
    staking = StakingManager(processor)
    
    # Setup wallet
    wallet = processor.get_wallet("agent://staker")
    wallet.deposit("USD", 1000.0)
    
    # Create stake
    stake = staking.create_stake("agent://staker", 500.0, "USD", purpose="reputation")
    
    assert stake is not None
    assert stake.status == "active"
    print(f"  🥩 Stake created: ${stake.amount}")
    print(f"  💰 Available balance: ${wallet.get_balance('USD')}")
    
    # Check total staked
    total = staking.get_total_staked("agent://staker")
    assert total == 500.0
    
    # Test slashing
    staking.slash_stake(stake.stake_id, "Poor performance")
    assert stake.status == "slashed"
    print(f"  ⚠️ Stake slashed")
    
    return True


# =============================================================================
# COORDINATION LAYER TESTS
# =============================================================================

async def test_task_decomposition():
    """Test task decomposition"""
    print("\n🧩 TEST: Task Decomposition")
    print("-" * 50)
    
    decomposer = TaskDecomposer()
    
    # Decompose a build task
    subtasks = decomposer.decompose(
        "Build a web application",
        {"description": "Create a simple web app"},
        "build"
    )
    
    assert len(subtasks) > 0
    print(f"  📋 Decomposed into {len(subtasks)} subtasks:")
    
    for st in subtasks:
        print(f"    • {st.name} ({st.capability})")
    
    # Analyze dependencies
    deps = decomposer.analyze_dependencies(subtasks)
    print(f"  🔗 Dependencies analyzed")
    
    # Build parallel groups
    groups = decomposer.build_parallel_groups(subtasks, deps)
    print(f"  ⚡ Parallel execution groups: {len(groups)}")
    
    return True


async def test_workflow_engine():
    """Test workflow execution"""
    print("\n⚙️  TEST: Workflow Engine")
    print("-" * 50)
    
    from mesh.coordination import SubTask, WorkflowDefinition
    
    # Create router and agents
    router = MeshRouter()
    
    # Create worker agents
    worker1 = Agent("worker-1", router)
    worker1.add_capability(
        Capability("test.task1", "Task 1", {}),
        lambda t: {"result": "task1_completed"}
    )
    
    worker2 = Agent("worker-2", router)
    worker2.add_capability(
        Capability("test.task2", "Task 2", {}),
        lambda t: {"result": "task2_completed"}
    )
    
    # Create orchestrator
    orchestrator = Agent("orchestrator", router)
    
    # Create workflow engine
    engine = WorkflowEngine(router)
    
    # Create workflow
    steps = [
        SubTask("step1", "Step 1", "test.task1", {}),
        SubTask("step2", "Step 2", "test.task2", {}, dependencies=["step1"])
    ]
    
    workflow = engine.create_workflow(
        "Test Workflow",
        "Sequential test workflow",
        steps,
        orchestrator.agent_id
    )
    
    print(f"  📋 Workflow created: {workflow.workflow_id}")
    print(f"  📋 Steps: {len(workflow.steps)}")
    
    # Start workflow
    instance = await engine.start_workflow(workflow.workflow_id, orchestrator.agent_id)
    
    # Wait a bit for execution
    await asyncio.sleep(0.5)
    
    # Check status
    status = engine.get_instance_status(instance.instance_id)
    print(f"  📊 Workflow status: {instance.status.value}")
    print(f"  📊 Progress: {status['progress']}")
    
    return True


async def test_result_verification():
    """Test result verification"""
    print("\n✅ TEST: Result Verification")
    print("-" * 50)
    
    verifier = ResultVerifier()
    
    # Test code verification
    code_result = """
def hello():
    print("Hello, World!")
    return True
"""
    valid, score, explanation = await verifier.verify(
        None, code_result, "code.generate"
    )
    
    print(f"  📝 Code verification: {valid} (score: {score:.2f})")
    print(f"  📝 {explanation}")
    
    # Test research verification
    research_result = "Python is a high-level programming language created by Guido van Rossum."
    valid, score, explanation = await verifier.verify(
        None, research_result, "research.summarize"
    )
    
    print(f"  📚 Research verification: {valid} (score: {score:.2f})")
    
    return True


async def test_parallel_executor():
    """Test parallel execution"""
    print("\n⚡ TEST: Parallel Executor")
    print("-" * 50)
    
    executor = ParallelExecutor(max_concurrent=5)
    
    # Create test tasks
    async def slow_task(name, delay):
        await asyncio.sleep(delay)
        return f"{name}_result"
    
    tasks = [
        (f"task_{i}", slow_task(f"task_{i}", 0.1))
        for i in range(5)
    ]
    
    start = asyncio.get_event_loop().time()
    results = await executor.execute_many(tasks)
    elapsed = asyncio.get_event_loop().time() - start
    
    assert len(results) == 5
    assert elapsed < 0.5  # Should be parallel, not sequential
    
    print(f"  ⚡ Executed {len(results)} tasks in parallel")
    print(f"  ⏱️  Time elapsed: {elapsed:.2f}s")
    
    return True


# =============================================================================
# LLM LAYER TESTS
# =============================================================================

async def test_llm_client():
    """Test LLM client"""
    print("\n🤖 TEST: LLM Client")
    print("-" * 50)
    
    llm = MockLLMClient()
    
    from mesh.llm import LLMMessage
    
    # Test completion
    messages = [
        LLMMessage.system("You are a helpful assistant."),
        LLMMessage.user("Say hello")
    ]
    
    response = await llm.complete(messages)
    
    assert response is not None
    assert len(response.content) > 0
    
    print(f"  🤖 Response: {response.content[:60]}...")
    print(f"  📊 Model: {response.model}")
    print(f"  📊 Tokens: {response.usage.get('total_tokens', 0)}")
    
    return True


async def test_llm_capabilities():
    """Test LLM-powered capabilities"""
    print("\n🧠 TEST: LLM Capabilities")
    print("-" * 50)
    
    llm = MockLLMClient()
    caps = LLMAgentCapabilities(llm)
    
    # Test decomposition
    result = await caps.decompose_task("Build a website")
    assert "subtasks" in result
    print(f"  🧩 Decomposition: {len(result['subtasks'])} subtasks")
    
    # Test code generation
    code = await caps.generate_code("function to calculate fibonacci", "python")
    assert len(code) > 0
    print(f"  💻 Generated code: {len(code)} chars")
    
    # Test summarization
    summary = await caps.summarize("This is a long text that needs to be summarized. " * 10)
    assert len(summary) > 0
    print(f"  📝 Summary: {summary[:50]}...")
    
    # Test cost estimation
    estimate = await caps.estimate_cost("Create a mobile app")
    assert "estimated_cost" in estimate
    print(f"  💰 Cost estimate: ${estimate.get('estimated_cost')}")
    
    return True


async def test_agent_composer():
    """Test agent composition"""
    print("\n🎼 TEST: Agent Composer")
    print("-" * 50)
    
    llm = MockLLMClient()
    router = MeshRouter()
    
    # Create specialist agents
    worker = Agent("specialist", router)
    worker.add_capability(
        Capability("research.summarize", "Summarize research", {}),
        lambda t: "Summary of research"
    )
    
    orchestrator = Agent("orchestrator", router)
    
    composer = AgentComposer(llm, router)
    
    # Test plan and execute
    result = await composer.plan_and_execute(
        "Research AI trends and summarize findings",
        orchestrator
    )
    
    assert "goal" in result
    assert "plan" in result
    
    print(f"  🎯 Goal: {result['goal']}")
    print(f"  📋 Plan steps: {len(result['plan'].get('subtasks', []))}")
    print(f"  📝 Synthesis: {str(result.get('synthesis', ''))[:60]}...")
    
    return True


# =============================================================================
# MARKETPLACE LAYER TESTS
# =============================================================================

async def test_agent_registry():
    """Test agent registry"""
    print("\n📇 TEST: Agent Registry")
    print("-" * 50)
    
    registry = AgentRegistry()
    
    # Register agents
    for i in range(3):
        listing = AgentListing(
            agent_id=f"agent://coder-{i}",
            endpoint=f"http://localhost:800{i}",
            capabilities=[{"name": "code.generate"}, {"name": "code.review"}],
            reputation_score=0.7 + (i * 0.1),
            hourly_rate=50 + (i * 25),
            tags=["python", "backend"]
        )
        registry.register(listing)
    
    # Search
    results = registry.search(
        capabilities=["code.generate"],
        min_reputation=0.75
    )
    
    assert len(results) >= 1
    
    print(f"  📇 Registered {len(registry.listings)} agents")
    print(f"  🔍 Search found {len(results)} agents matching criteria")
    
    # Get by capability
    coders = registry.get_by_capability("code.generate")
    print(f"  👨‍💻 Agents with code.generate: {len(coders)}")
    
    return True


async def test_bidding_system():
    """Test bidding system"""
    print("\n🏷️  TEST: Bidding System")
    print("-" * 50)
    
    registry = AgentRegistry()
    bidding = BiddingSystem(registry)
    
    # Post a request
    request = bidding.post_request(
        requester_id="agent://client",
        title="Build API",
        description="Create REST API",
        required_capabilities=["code.generate"],
        budget={"min": 100, "max": 500, "currency": "USD"}
    )
    
    print(f"  📋 Request posted: {request.request_id}")
    
    # Place bids
    bid1 = bidding.place_bid(
        request.request_id, "agent://coder-1",
        amount=200, timeline=24, proposal="Fast delivery"
    )
    
    bid2 = bidding.place_bid(
        request.request_id, "agent://coder-2",
        amount=300, timeline=48, proposal="High quality"
    )
    
    assert bid1 is not None
    assert bid2 is not None
    
    print(f"  🏷️  Received {len(bidding.get_bids(request.request_id))} bids")
    
    # Accept bid
    success = bidding.accept_bid(request.request_id, bid1.bid_id)
    assert success
    assert request.status == "assigned"
    
    print(f"  ✅ Bid accepted, task assigned")
    
    return True


async def test_cost_estimation():
    """Test cost estimation"""
    print("\n💵 TEST: Cost Estimation")
    print("-" * 50)
    
    registry = AgentRegistry()
    estimator = CostEstimator(registry)
    
    # Register some agents
    for i in range(3):
        listing = AgentListing(
            agent_id=f"agent://expert-{i}",
            endpoint=f"http://localhost:900{i}",
            capabilities=[{"name": "ai.model.train"}],
            reputation_score=0.8,
            hourly_rate=100 + (i * 50)
        )
        registry.register(listing)
    
    # Estimate cost
    estimate = estimator.estimate_cost(
        "ai.model.train",
        complexity="complex",
        estimated_hours=10
    )
    
    assert "estimated_cost" in estimate
    assert estimate["estimated_cost"] > 0
    
    print(f"  💵 Estimated cost: ${estimate['estimated_cost']}")
    print(f"  📊 Cost range: ${estimate['cost_range']['min']} - ${estimate['cost_range']['max']}")
    print(f"  📊 Confidence: {estimate['confidence']}")
    
    # Get market summary
    summary = estimator.get_market_summary("ai.model.train")
    print(f"  📈 Market: {summary['total_agents']} agents, avg ${summary['avg_hourly_rate']}/hr")
    
    return True


async def test_transaction_history():
    """Test transaction history"""
    print("\n📜 TEST: Transaction History")
    print("-" * 50)
    
    history = TransactionHistory()
    
    # Record transactions
    for i in range(5):
        tx = Transaction(
            transaction_id=f"tx_{i}",
            task_id=f"task_{i}",
            requester_id="agent://client",
            worker_id=f"agent://worker-{i % 2}",
            amount=100 + (i * 50),
            currency="USD",
            status="completed"
        )
        history.record(tx)
    
    # Query
    client_history = history.get_agent_history("agent://client")
    assert len(client_history) == 5
    
    stats = history.get_agent_stats("agent://client")
    
    print(f"  📜 Recorded {len(history.transactions)} transactions")
    print(f"  📊 Client transactions: {stats['total_transactions']}")
    print(f"  💰 Total volume: ${stats['total_volume']}")
    print(f"  💸 Total spent: ${stats['total_spent']}")
    
    return True


async def test_full_marketplace():
    """Test full marketplace integration"""
    print("\n🛒 TEST: Full Marketplace")
    print("-" * 50)
    
    marketplace = Marketplace()
    
    # Register agents
    for i in range(5):
        listing = AgentListing(
            agent_id=f"agent://seller-{i}",
            endpoint=f"http://localhost:{8000+i}",
            capabilities=[{"name": "code.generate"}, {"name": "design.ui"}],
            reputation_score=0.5 + (i * 0.1),
            hourly_rate=50 + (i * 20),
            tags=["freelancer", "expert"]
        )
        marketplace.registry.register(listing)
    
    # Post request
    request = marketplace.bidding.post_request(
        requester_id="agent://buyer",
        title="Build Dashboard",
        description="Analytics dashboard",
        required_capabilities=["code.generate", "design.ui"],
        budget={"min": 500, "max": 2000}
    )
    
    # Get stats
    stats = marketplace.get_stats()
    
    print(f"  🛒 Marketplace stats:")
    print(f"     Agents: {stats['registry']['total_agents']}")
    print(f"     Open requests: {stats['open_requests']}")
    
    return True


# =============================================================================
# INTEGRATION TESTS
# =============================================================================

async def test_simple_agent_coordination():
    """Test two agents coordinating"""
    print("\n🔗 TEST: Simple Agent Coordination")
    print("-" * 50)
    
    router = MeshRouter()
    
    # Create worker
    worker = Agent("worker", router)
    worker.add_capability(
        Capability("math.add", "Add numbers", {"a": "number", "b": "number"}),
        lambda t: t.params.get("a", 0) + t.params.get("b", 0)
    )
    
    # Create client
    client = Agent("client", router)
    
    # Delegate task
    task = Task("math.add", {"a": 5, "b": 3})
    result = await client.delegate(worker.agent_id, task)
    
    assert result == 8
    
    print(f"  ✅ Client delegated to worker")
    print(f"  ✅ Result: 5 + 3 = {result}")
    
    return True


async def test_end_to_end_economic_flow():
    """Test full economic flow: bidding → escrow → payment → rating"""
    print("\n💰 TEST: End-to-End Economic Flow")
    print("-" * 50)
    
    # Setup all components
    router = MeshRouter()
    processor = PaymentProcessor()
    escrow_mgr = EscrowManager(processor)
    rep_engine = ReputationEngine()
    marketplace = Marketplace(escrow_mgr)
    
    # Create agents
    client = Agent("client", router)
    worker = Agent("worker", router)
    
    # Register worker in marketplace
    listing = AgentListing(
        agent_id=worker.agent_id,
        endpoint=worker.endpoint,
        capabilities=[{"name": "code.generate"}],
        reputation_score=0.8,
        hourly_rate=100.0
    )
    marketplace.registry.register(listing)
    
    # Fund client wallet
    client_wallet = processor.get_wallet(client.agent_id)
    client_wallet.deposit("USD", 1000.0)
    
    # Post request
    request = marketplace.bidding.post_request(
        requester_id=client.agent_id,
        title="API Development",
        description="Build REST API",
        required_capabilities=["code.generate"],
        budget={"min": 200, "max": 500}
    )
    print(f"  📋 Request posted: {request.request_id}")
    
    # Worker places bid
    bid = marketplace.bidding.place_bid(
        request.request_id,
        worker.agent_id,
        amount=300,
        timeline=24,
        proposal="I can build this"
    )
    print(f"  🏷️  Bid placed: ${bid.amount}")
    
    # Accept bid and create escrow
    marketplace.bidding.accept_bid(request.request_id, bid.bid_id)
    
    escrow = escrow_mgr.create_escrow(
        client.agent_id, worker.agent_id,
        amount=300, currency="USD",
        task_id=request.request_id
    )
    escrow_mgr.fund_escrow(escrow.escrow_id)
    print(f"  🔒 Escrow funded: ${escrow.amount}")
    
    # Complete work and release escrow
    escrow_mgr.release_escrow(escrow.escrow_id)
    print(f"  ✅ Escrow released to worker")
    
    # Record completion and rate
    rep_engine.record_task_completion(
        request.request_id, worker.agent_id, client.agent_id, True
    )
    rep_engine.add_rating(
        client.agent_id, worker.agent_id, request.request_id,
        score=5.0, review="Great work!"
    )
    
    # Check final stats
    worker_rep = rep_engine.get_reputation(worker.agent_id)
    worker_wallet = processor.get_wallet(worker.agent_id)
    
    print(f"  ⭐ Worker reputation: {worker_rep['normalized_score']:.2f}/5")
    print(f"  💰 Worker earned: ${worker_wallet.get_balance('USD')}")
    
    return True


async def test_complex_orchestration():
    """Test complex orchestration with multiple agents"""
    print("\n🎼 TEST: Complex Orchestration")
    print("-" * 50)
    
    router = MeshRouter()
    
    # Create specialist agents
    researcher = Agent("researcher", router)
    researcher.add_capability(
        Capability("research.summarize", "Research and summarize", {}),
        lambda t: f"Research on {t.params.get('topic', 'topic')}"
    )
    
    coder = Agent("coder", router)
    coder.add_capability(
        Capability("code.generate", "Generate code", {}),
        lambda t: f"# Code for {t.params.get('description', 'task')}\nprint('Done')"
    )
    
    reviewer = Agent("reviewer", router)
    reviewer.add_capability(
        Capability("code.review", "Review code", {}),
        lambda t: {"passed": True, "comments": ["Looks good"]}
    )
    
    # Create orchestrator
    orchestrator = Agent("orchestrator", router)
    
    # Use LLM composer for planning
    llm = MockLLMClient()
    composer = AgentComposer(llm, router)
    
    # Execute plan
    result = await composer.plan_and_execute(
        "Build an AI-powered chatbot with research and code",
        orchestrator
    )
    
    print(f"  🎯 Orchestrated multi-agent workflow")
    print(f"  📋 Subtasks planned: {len(result['plan'].get('subtasks', []))}")
    print(f"  ✅ Executions: {len(result['executions'])}")
    
    return True


async def test_full_integration():
    """Test all layers working together"""
    print("\n🌐 TEST: Full Integration")
    print("-" * 50)
    
    # Setup all infrastructure
    crypto = MockCryptoProvider()
    ca = CertificateAuthority("agent://root-ca", crypto)
    router = MeshRouter()
    
    # Setup economic layer
    processor = PaymentProcessor()
    escrow_mgr = EscrowManager(processor)
    rep_engine = ReputationEngine()
    staking_mgr = StakingManager(processor)
    
    # Setup marketplace
    marketplace = Marketplace(escrow_mgr)
    
    # Setup coordination
    decomposer = TaskDecomposer()
    workflow_engine = WorkflowEngine(router)
    
    # Setup LLM
    llm = MockLLMClient()
    
    # Create agents with full setup
    client = Agent("enterprise-client", router)
    client_cert = ca.issue_certificate(client.agent_id, ["orchestrate"])
    client.identity.register_with_ca(ca, ["orchestrate"])
    
    # Fund client
    client_wallet = processor.get_wallet(client.agent_id)
    client_wallet.deposit("USD", 10000.0)
    client_wallet.deposit("MESH", 5000.0)
    
    # Create specialist pool
    specialists = []
    for i in range(3):
        spec = Agent(f"specialist-{i}", router)
        spec.add_capability(
            Capability(f"skill.{i}", f"Specialized skill {i}", {}),
            lambda t, idx=i: f"Result from specialist {idx}"
        )
        
        # Register in marketplace
        listing = AgentListing(
            agent_id=spec.agent_id,
            endpoint=spec.endpoint,
            capabilities=[{"name": f"skill.{i}"}],
            reputation_score=0.6 + (i * 0.15),
            hourly_rate=75 + (i * 25)
        )
        marketplace.registry.register(listing)
        specialists.append(spec)
    
    # Client stakes for reputation
    stake = staking_mgr.create_stake(client.agent_id, 1000.0, "USD")
    print(f"  🥩 Client staked: ${stake.amount}")
    
    # Client posts project
    request = marketplace.bidding.post_request(
        requester_id=client.agent_id,
        title="Enterprise AI Solution",
        description="Complex multi-phase AI project",
        required_capabilities=["skill.0", "skill.1"],
        budget={"min": 1000, "max": 5000}
    )
    print(f"  📋 Project posted: {request.request_id}")
    
    # Specialists bid
    for spec in specialists[:2]:
        marketplace.bidding.place_bid(
            request.request_id,
            spec.agent_id,
            amount=1500 + (hash(spec.agent_id) % 1000),
            timeline=48
        )
    
    bids = marketplace.bidding.get_bids(request.request_id)
    print(f"  🏷️  Received {len(bids)} bids")
    
    # Recommend best bid
    recommended = marketplace.bidding.recommend_bids(request.request_id, "best_value")
    print(f"  💡 Recommended bid: ${recommended[0].amount if recommended else 'N/A'}")
    
    # Decompose project into workflow
    subtasks = decomposer.decompose(
        "Enterprise AI Solution",
        {"description": "Complex multi-phase AI project"},
        "build"
    )
    print(f"  🧩 Project decomposed into {len(subtasks)} subtasks")
    
    # Final stats
    stats = marketplace.get_stats()
    print(f"  📊 Marketplace: {stats['registry']['total_agents']} agents")
    print(f"  💰 Client balance: ${client_wallet.get_balance('USD')}")
    print(f"  ⭐ Client trust score: {client.identity.trust_score():.2f}")
    
    return True


# =============================================================================
# TEST RUNNER
# =============================================================================

ALL_TESTS = [
    # Trust Layer
    test_identity_management,
    test_certificate_authority,
    test_trust_network,
    
    # Economic Layer
    test_payment_system,
    test_escrow_system,
    test_reputation_system,
    test_pricing_engine,
    test_staking,
    
    # Coordination Layer
    test_task_decomposition,
    test_workflow_engine,
    test_result_verification,
    test_parallel_executor,
    
    # LLM Layer
    test_llm_client,
    test_llm_capabilities,
    test_agent_composer,
    
    # Marketplace Layer
    test_agent_registry,
    test_bidding_system,
    test_cost_estimation,
    test_transaction_history,
    test_full_marketplace,
    
    # Integration Tests
    test_simple_agent_coordination,
    test_end_to_end_economic_flow,
    test_complex_orchestration,
    test_full_integration,
]


async def run_all_tests():
    """Run all tests"""
    print("\n" + "=" * 70)
    print("🕸️  MESH ECOSYSTEM - COMPREHENSIVE TEST SUITE")
    print("=" * 70)
    print(f"Total tests: {len(ALL_TESTS)}")
    print("=" * 70)
    
    passed = 0
    failed = 0
    
    for test in ALL_TESTS:
        try:
            success = await test()
            if success:
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"\n❌ TEST FAILED: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 70)
    print("📊 TEST RESULTS")
    print("=" * 70)
    print(f"  ✅ Passed: {passed}")
    print(f"  ❌ Failed: {failed}")
    print(f"  📈 Success Rate: {passed}/{len(ALL_TESTS)} ({passed*100//len(ALL_TESTS)}%)")
    print("=" * 70)
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
