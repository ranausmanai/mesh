#!/usr/bin/env python3
"""
Mesh Demo - Build a project with coordinated agents

This demonstrates:
1. Creating specialist agents
2. Discovery of capabilities
3. Task delegation between agents
4. Orchestration of multiple agents
"""
import asyncio
import sys
sys.path.insert(0, '/Users/usman/.openclaw/workspace')

from mesh.core.agent import MeshRouter, Agent
from mesh.protocol.message import Capability, Task
from mesh.agents.examples import CoderAgent, ResearcherAgent, OrchestratorAgent


async def demo():
    print("🕸️  MESH DEMO: Building an AI Project\n")
    print("=" * 50)
    
    # Create the mesh router
    router = MeshRouter()
    
    # Create specialist agents
    print("\n📦 Creating specialist agents...")
    coder = CoderAgent("senior-developer", router)
    researcher = ResearcherAgent("tech-lead", router)
    orchestrator = OrchestratorAgent("project-manager", router)
    
    print(f"  • {coder.agent_id}")
    print(f"  • {researcher.agent_id}")
    print(f"  • {orchestrator.agent_id}")
    
    # Discover capabilities
    print("\n🔍 Discovering capabilities...")
    await orchestrator.discover(coder.agent_id)
    await orchestrator.discover(researcher.agent_id)
    
    coders = router.find_capable_agents("code.generate")
    researchers = router.find_capable_agents("research.summarize")
    
    print(f"  • Found {len(coders)} coder(s)")
    print(f"  • Found {len(researchers)} researcher(s)")
    
    # Demonstrate direct delegation
    print("\n💻 Direct delegation: Generate code")
    client = Agent("user-proxy", router)
    
    code_result = await client.delegate(
        coder.agent_id,
        Task("code.generate", {
            "description": "Calculate fibonacci numbers",
            "language": "python"
        })
    )
    print(f"  Generated code:\n{code_result[:150]}...")
    
    # Demonstrate research
    print("\n📚 Direct delegation: Research")
    research_result = await client.delegate(
        researcher.agent_id,
        Task("research.facts", {
            "topic": "python",
            "count": 3
        })
    )
    print(f"  Facts: {research_result}")
    
    # Demonstrate orchestration
    print("\n🎭 Orchestrated build (coordinated by project manager)")
    build_result = await orchestrator._handle_build(
        Task("orchestrate.build", {
            "project_type": "ai-assistant",
            "requirements": "Create a greeting function"
        })
    )
    
    print(f"  Project: {build_result['project_type']}")
    print(f"  Delegated tasks: {build_result['delegated_to']}")
    if 'research' in build_result.get('results', {}):
        print(f"  Research: {build_result['results']['research'][:60]}...")
    if 'code' in build_result.get('results', {}):
        print(f"  Code: {build_result['results']['code'][:60]}...")
    
    # Show message logs
    print("\n📊 Message Statistics")
    print(f"  Orchestrator sent/received: {len(orchestrator.get_message_log())} messages")
    print(f"  Coder sent/received: {len(coder.get_message_log())} messages")
    print(f"  Researcher sent/received: {len(researcher.get_message_log())} messages")
    
    print("\n" + "=" * 50)
    print("✅ Demo complete!")


if __name__ == "__main__":
    asyncio.run(demo())
