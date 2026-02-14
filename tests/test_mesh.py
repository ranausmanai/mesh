"""
End-to-end Mesh verification tests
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

from mesh.core.agent import MeshRouter, Agent
from mesh.protocol.message import Capability, Task, Message
from mesh.agents.examples import CoderAgent, ResearcherAgent, OrchestratorAgent


async def test_basic_messaging():
    """Test 1: Two agents can communicate"""
    print("\n🧪 TEST 1: Basic Messaging")
    print("-" * 40)
    
    router = MeshRouter()
    agent1 = Agent("test-agent-1", router)
    agent2 = Agent("test-agent-2", router)
    
    # Send a message
    msg = Message.discover(agent1.agent_id, agent2.agent_id)
    response = await agent1.send(msg)
    
    assert response is not None, "Expected a response"
    assert response.msg_type == "CAPABILITIES", f"Expected CAPABILITIES, got {response.msg_type}"
    
    print("✅ Agents can communicate")
    return True


async def test_capability_discovery():
    """Test 2: Agents can discover each other's capabilities"""
    print("\n🧪 TEST 2: Capability Discovery")
    print("-" * 40)
    
    router = MeshRouter()
    
    # Create agent with capabilities
    agent1 = Agent("discoverable", router)
    agent1.add_capability(
        Capability("test.echo", "Echo a message", {"msg": "string"}),
        lambda t: t.params.get("msg")
    )
    
    agent2 = Agent("discoverer", router)
    
    # Discover
    response = await agent2.discover(agent1.agent_id)
    
    assert response is not None, "Expected capabilities response"
    caps = response.payload.get("capabilities", [])
    assert len(caps) == 1, f"Expected 1 capability, got {len(caps)}"
    assert caps[0]["name"] == "test.echo", f"Expected test.echo, got {caps[0]['name']}"
    
    print(f"✅ Discovered capability: {caps[0]['name']}")
    return True


async def test_task_delegation():
    """Test 3: One agent can delegate a task to another"""
    print("\n🧪 TEST 3: Task Delegation")
    print("-" * 40)
    
    router = MeshRouter()
    
    # Create worker agent
    worker = Agent("worker", router)
    worker.add_capability(
        Capability("math.add", "Add two numbers", {"a": "number", "b": "number"}),
        lambda t: t.params.get("a", 0) + t.params.get("b", 0)
    )
    
    # Create client agent
    client = Agent("client", router)
    
    # Delegate task
    task = Task("math.add", {"a": 5, "b": 3})
    result = await client.delegate(worker.agent_id, task)
    
    assert result == 8, f"Expected 8, got {result}"
    
    print(f"✅ Task delegation works: 5 + 3 = {result}")
    return True


async def test_coder_agent():
    """Test 4: Coder agent generates code"""
    print("\n🧪 TEST 4: Coder Agent")
    print("-" * 40)
    
    router = MeshRouter()
    coder = CoderAgent("coder", router)
    client = Agent("client", router)
    
    # Test code generation
    task = Task("code.generate", {"description": "hello world program", "language": "python"})
    result = await client.delegate(coder.agent_id, task)
    
    assert "Hello, World!" in result, f"Expected hello world code, got: {result}"
    
    print(f"✅ Coder agent generated:\n{result}")
    return True


async def test_researcher_agent():
    """Test 5: Researcher agent provides information"""
    print("\n🧪 TEST 5: Researcher Agent")
    print("-" * 40)
    
    router = MeshRouter()
    researcher = ResearcherAgent("researcher", router)
    client = Agent("client", router)
    
    # Test summarization
    task = Task("research.summarize", {"topic": "python", "max_length": 100})
    result = await client.delegate(researcher.agent_id, task)
    
    assert "Python" in result, f"Expected Python summary, got: {result}"
    
    print(f"✅ Researcher returned: {result}")
    return True


async def test_orchestrator_delegation():
    """Test 6: Orchestrator coordinates multiple agents"""
    print("\n🧪 TEST 6: Orchestrator Agent")
    print("-" * 40)
    
    router = MeshRouter()
    
    # Create specialist agents
    coder = CoderAgent("coder", router)
    researcher = ResearcherAgent("researcher", router)
    orchestrator = OrchestratorAgent("orchestrator", router)
    
    # Give orchestrator time to discover (in real impl would be automatic)
    await orchestrator.discover(coder.agent_id)
    await orchestrator.discover(researcher.agent_id)
    
    # Verify discovery worked
    coders = router.find_capable_agents("code.generate")
    researchers = router.find_capable_agents("research.summarize")
    
    assert len(coders) > 0, "Should find coder agent"
    assert len(researchers) > 0, "Should find researcher agent"
    
    print(f"✅ Found {len(coders)} coder(s) and {len(researchers)} researcher(s)")
    
    # Test orchestration
    task = Task("orchestrate.build", {
        "project_type": "ai",
        "requirements": "Create a hello world program"
    })
    
    # Note: orchestrator._handle_build is async, need to call it properly
    result = await orchestrator._handle_build(task)
    
    assert "project_type" in result, "Expected project info in result"
    print(f"✅ Orchestrator coordinated build for: {result['project_type']}")
    
    return True


async def test_error_handling():
    """Test 7: Errors are handled gracefully"""
    print("\n🧪 TEST 7: Error Handling")
    print("-" * 40)
    
    router = MeshRouter()
    agent1 = Agent("agent1", router)
    agent2 = Agent("agent2", router)
    
    # Try to delegate to non-existent capability
    task = Task("nonexistent.capability", {})
    
    try:
        result = await agent1.delegate(agent2.agent_id, task)
        # Should have errored - agent2 doesn't have this capability
        print("❌ Should have failed")
        return False
    except Exception as e:
        print(f"✅ Error handled gracefully: {type(e).__name__}")
        return True


async def run_all_tests():
    """Run all tests"""
    print("\n" + "=" * 50)
    print("🕸️  MESH FRAMEWORK - END-TO-END VERIFICATION")
    print("=" * 50)
    
    tests = [
        test_basic_messaging,
        test_capability_discovery,
        test_task_delegation,
        test_coder_agent,
        test_researcher_agent,
        test_orchestrator_delegation,
        test_error_handling,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            success = await test()
            if success:
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 50)
    print(f"📊 RESULTS: {passed} passed, {failed} failed")
    print("=" * 50)
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
