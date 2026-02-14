#!/usr/bin/env python3
"""
Simple Mesh verification - synchronous style for reliability
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from mesh.core.agent import MeshRouter, Agent
from mesh.protocol.message import Capability, Task, Message
from mesh.agents.examples import CoderAgent, ResearcherAgent, OrchestratorAgent


def log_test(name):
    print(f"\n🧪 {name}")
    print("-" * 40)


def log_pass(msg):
    print(f"✅ {msg}")


def log_fail(msg):
    print(f"❌ {msg}")


async def test_basic_messaging():
    """Test 1: Two agents can communicate"""
    log_test("TEST 1: Basic Messaging")
    
    router = MeshRouter()
    agent1 = Agent("test-agent-1", router)
    agent2 = Agent("test-agent-2", router)
    
    msg = Message.discover(agent1.agent_id, agent2.agent_id)
    response = await agent1.send(msg)
    
    if response and response.msg_type == "CAPABILITIES":
        log_pass("Agents can communicate")
        return True
    else:
        log_fail("Expected CAPABILITIES response")
        return False


async def test_capability_discovery():
    """Test 2: Agents can discover capabilities"""
    log_test("TEST 2: Capability Discovery")
    
    router = MeshRouter()
    agent1 = Agent("discoverable", router)
    agent1.add_capability(
        Capability("test.echo", "Echo a message", {"msg": "string"}),
        lambda t: t.params.get("msg")
    )
    agent2 = Agent("discoverer", router)
    
    response = await agent2.discover(agent1.agent_id)
    caps = response.payload.get("capabilities", [])
    
    if len(caps) == 1 and caps[0]["name"] == "test.echo":
        log_pass(f"Discovered: {caps[0]['name']}")
        return True
    else:
        log_fail(f"Unexpected capabilities: {caps}")
        return False


async def test_task_delegation():
    """Test 3: Task delegation works"""
    log_test("TEST 3: Task Delegation")
    
    router = MeshRouter()
    worker = Agent("worker", router)
    worker.add_capability(
        Capability("math.add", "Add numbers", {"a": "number", "b": "number"}),
        lambda t: t.params.get("a", 0) + t.params.get("b", 0)
    )
    client = Agent("client", router)
    
    result = await client.delegate(worker.agent_id, Task("math.add", {"a": 5, "b": 3}))
    
    if result == 8:
        log_pass(f"5 + 3 = {result}")
        return True
    else:
        log_fail(f"Expected 8, got {result}")
        return False


async def test_coder_agent():
    """Test 4: Coder agent"""
    log_test("TEST 4: Coder Agent")
    
    router = MeshRouter()
    coder = CoderAgent("coder", router)
    client = Agent("client", router)
    
    result = await client.delegate(coder.agent_id, Task("code.generate", {
        "description": "hello world",
        "language": "python"
    }))
    
    if "Hello" in result:
        log_pass("Generated code")
        print(f"   Code preview:\n{result[:80]}...")
        return True
    else:
        log_fail(f"Unexpected result: {result}")
        return False


async def test_researcher_agent():
    """Test 5: Researcher agent"""
    log_test("TEST 5: Researcher Agent")
    
    router = MeshRouter()
    researcher = ResearcherAgent("researcher", router)
    client = Agent("client", router)
    
    result = await client.delegate(researcher.agent_id, Task("research.summarize", {
        "topic": "python",
        "max_length": 100
    }))
    
    if "Python" in result:
        log_pass(f"Result: {result}")
        return True
    else:
        log_fail(f"Unexpected result: {result}")
        return False


async def test_orchestrator():
    """Test 6: Orchestrator coordinates multiple agents"""
    log_test("TEST 6: Orchestrator Agent")
    
    router = MeshRouter()
    coder = CoderAgent("coder", router)
    researcher = ResearcherAgent("researcher", router)
    orchestrator = OrchestratorAgent("orchestrator", router)
    
    # Discover specialists
    await orchestrator.discover(coder.agent_id)
    await orchestrator.discover(researcher.agent_id)
    
    coders = router.find_capable_agents("code.generate")
    researchers = router.find_capable_agents("research.summarize")
    
    if not (len(coders) > 0 and len(researchers) > 0):
        log_fail("Discovery failed")
        return False
    
    log_pass(f"Found {len(coders)} coder(s), {len(researchers)} researcher(s)")
    
    # Test orchestration
    result = await orchestrator._handle_build(Task("orchestrate.build", {
        "project_type": "ai",
        "requirements": "Create a hello world"
    }))
    
    if "project_type" in result:
        log_pass(f"Coordinated: {result['project_type']}")
        return True
    else:
        log_fail("Missing project info")
        return False


async def test_error_handling():
    """Test 7: Error handling"""
    log_test("TEST 7: Error Handling")
    
    router = MeshRouter()
    agent1 = Agent("agent1", router)
    agent2 = Agent("agent2", router)
    
    try:
        await agent1.delegate(agent2.agent_id, Task("nonexistent", {}))
        log_fail("Should have raised an error")
        return False
    except Exception as e:
        log_pass(f"Error handled: {type(e).__name__}")
        return True


async def main():
    print("\n" + "=" * 55)
    print("  🕸️  MESH FRAMEWORK - END-TO-END VERIFICATION")
    print("=" * 55)
    
    tests = [
        test_basic_messaging,
        test_capability_discovery,
        test_task_delegation,
        test_coder_agent,
        test_researcher_agent,
        test_orchestrator,
        test_error_handling,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            result = await asyncio.wait_for(test(), timeout=10.0)
            if result:
                passed += 1
            else:
                failed += 1
        except asyncio.TimeoutError:
            log_fail(f"{test.__name__} timed out")
            failed += 1
        except Exception as e:
            log_fail(f"{test.__name__} error: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 55)
    print(f"  📊 RESULTS: {passed} passed, {failed} failed")
    print("=" * 55)
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
