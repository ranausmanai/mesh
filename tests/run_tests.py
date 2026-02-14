#!/usr/bin/env python3
"""
Mesh verification - all tests
"""
import asyncio
import sys
import os

sys.path.insert(0, '/Users/usman/.openclaw/workspace')

from mesh.core.agent import MeshRouter, Agent
from mesh.protocol.message import Capability, Task, Message
from mesh.agents.examples import CoderAgent, ResearcherAgent, OrchestratorAgent


async def test_all():
    passed = 0
    failed = 0
    
    print("=" * 55)
    print("  🕸️  MESH FRAMEWORK - END-TO-END VERIFICATION")
    print("=" * 55)
    
    # Test 1
    print("\n🧪 TEST 1: Basic Messaging")
    try:
        router = MeshRouter()
        a1 = Agent("t1", router)
        a2 = Agent("t2", router)
        resp = await a1.send(Message.discover(a1.agent_id, a2.agent_id))
        assert resp.msg_type == "CAPABILITIES"
        print("✅ Agents can communicate")
        passed += 1
    except Exception as e:
        print(f"❌ {e}")
        failed += 1
    
    # Test 2
    print("\n🧪 TEST 2: Capability Discovery")
    try:
        router = MeshRouter()
        a1 = Agent("d1", router)
        a1.add_capability(Capability("echo", "Echo", {"m": "string"}), lambda t: t.params.get("m"))
        a2 = Agent("d2", router)
        resp = await a2.discover(a1.agent_id)
        assert len(resp.payload.get("capabilities", [])) == 1
        print(f"✅ Discovered: {resp.payload['capabilities'][0]['name']}")
        passed += 1
    except Exception as e:
        print(f"❌ {e}")
        failed += 1
    
    # Test 3
    print("\n🧪 TEST 3: Task Delegation")
    try:
        router = MeshRouter()
        w = Agent("w", router)
        w.add_capability(Capability("add", "Add", {"a": "n", "b": "n"}), lambda t: t.params.get("a", 0) + t.params.get("b", 0))
        c = Agent("c", router)
        result = await c.delegate(w.agent_id, Task("add", {"a": 5, "b": 3}))
        assert result == 8
        print(f"✅ 5 + 3 = {result}")
        passed += 1
    except Exception as e:
        print(f"❌ {e}")
        failed += 1
    
    # Test 4
    print("\n🧪 TEST 4: Coder Agent")
    try:
        router = MeshRouter()
        coder = CoderAgent("coder", router)
        client = Agent("client", router)
        result = await client.delegate(coder.agent_id, Task("code.generate", {"description": "hello", "language": "python"}))
        assert "Hello" in result
        print("✅ Coder generated code")
        passed += 1
    except Exception as e:
        print(f"❌ {e}")
        failed += 1
    
    # Test 5
    print("\n🧪 TEST 5: Researcher Agent")
    try:
        router = MeshRouter()
        r = ResearcherAgent("r", router)
        c = Agent("c", router)
        result = await c.delegate(r.agent_id, Task("research.summarize", {"topic": "python", "max_length": 50}))
        assert "Python" in result
        print(f"✅ {result}")
        passed += 1
    except Exception as e:
        print(f"❌ {e}")
        failed += 1
    
    # Test 6
    print("\n🧪 TEST 6: Orchestrator")
    try:
        router = MeshRouter()
        coder = CoderAgent("c", router)
        researcher = ResearcherAgent("r", router)
        orch = OrchestratorAgent("o", router)
        await orch.discover(coder.agent_id)
        await orch.discover(researcher.agent_id)
        assert len(router.find_capable_agents("code.generate")) > 0
        result = await orch._handle_build(Task("orchestrate.build", {"project_type": "ai", "requirements": "hello"}))
        assert "project_type" in result
        print(f"✅ Coordinated: {result['project_type']}")
        passed += 1
    except Exception as e:
        print(f"❌ {e}")
        import traceback
        traceback.print_exc()
        failed += 1
    
    # Test 7
    print("\n🧪 TEST 7: Error Handling")
    try:
        router = MeshRouter()
        a1 = Agent("e1", router)
        a2 = Agent("e2", router)
        try:
            await a1.delegate(a2.agent_id, Task("none", {}))
            print("❌ Should have failed")
            failed += 1
        except Exception:
            print("✅ Error handled")
            passed += 1
    except Exception as e:
        print(f"❌ {e}")
        failed += 1
    
    print("\n" + "=" * 55)
    print(f"  📊 RESULTS: {passed} passed, {failed} failed")
    print("=" * 55)
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(test_all())
    sys.exit(0 if success else 1)
