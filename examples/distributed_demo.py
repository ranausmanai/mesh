#!/usr/bin/env python3
"""
Distributed Mesh Demo

This demonstrates running agents on different "nodes" that communicate
via HTTP across the network.

Usage:
    Terminal 1: python3 distributed_demo.py --mode discovery
    Terminal 2: python3 distributed_demo.py --mode node --port 9001 --name coder-node
    Terminal 3: python3 distributed_demo.py --mode node --port 9002 --name research-node
    Terminal 4: python3 distributed_demo.py --mode client
"""
import asyncio
import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mesh.core.agent import Agent
from mesh.protocol.message import Capability, Task
from mesh.transport.http import DistributedAgentRouter
from mesh.discovery.service import DiscoveryService, DiscoveryClient
from mesh.agents.examples import CoderAgent, ResearcherAgent


DISCOVERY_URL = "http://localhost:8888"


async def run_discovery_service():
    """Run the central discovery service"""
    print("🔍 Starting Discovery Service on port 8888...")
    service = DiscoveryService(port=8888)
    await service.start()
    print("✅ Discovery Service running. Press Ctrl+C to stop.")
    
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping Discovery Service...")
        await service.stop()


async def run_agent_node(port: int, name: str):
    """Run an agent node with HTTP transport"""
    print(f"🖥️  Starting {name} on port {port}...")
    
    # Create router with HTTP transport
    router = DistributedAgentRouter()
    
    # Create agent
    if "coder" in name:
        agent = CoderAgent(name, router)
    elif "research" in name:
        agent = ResearcherAgent(name, router)
    else:
        agent = Agent(name, router)
        agent.add_capability(
            Capability("echo", "Echo back", {"msg": "string"}),
            lambda t: t.params.get("msg")
        )
    
    # Start HTTP transport
    endpoint = await router.start_transport(port=port)
    print(f"✅ Agent node started at {endpoint}")
    
    # Register with discovery service
    async with DiscoveryClient(DISCOVERY_URL) as client:
        success = await client.register(
            agent.agent_id,
            endpoint,
            agent.capabilities
        )
        if success:
            print(f"✅ Registered {agent.agent_id} with discovery service")
        
        # Send periodic heartbeats
        try:
            while True:
                await asyncio.sleep(30)
                await client.heartbeat(agent.agent_id)
                print(f"💓 Heartbeat sent for {agent.agent_id}")
        except KeyboardInterrupt:
            print(f"\n🛑 Stopping {name}...")
            await router.stop_transport()


async def run_client():
    """Run a client that uses distributed agents"""
    print("🎯 Starting distributed client...")
    
    router = DistributedAgentRouter()
    client_agent = Agent("distributed-client", router)
    
    # Start transport (for receiving callbacks)
    endpoint = await router.start_transport(port=0)
    print(f"✅ Client started at {endpoint}")
    
    # Discover agents
    async with DiscoveryClient(DISCOVERY_URL) as client:
        print("\n🔍 Discovering agents...")
        agents = await client.list_agents()
        
        if not agents:
            print("❌ No agents found. Start some agent nodes first!")
            return
        
        print(f"✅ Found {len(agents)} agent(s):")
        for a in agents:
            print(f"  • {a['agent_id']} at {a['endpoint']}")
            # Register with router
            router.register_remote(a['agent_id'], a['endpoint'])
        
        # Find coder and delegate task
        coders = await client.discover("code.generate")
        if coders:
            coder = coders[0]
            print(f"\n💻 Delegating to {coder['agent_id']}...")
            
            task = Task("code.generate", {
                "description": "hello world program",
                "language": "python"
            })
            
            result = await client_agent.delegate(coder['agent_id'], task)
            print(f"✅ Result:\n{result}")
        
        # Find researcher
        researchers = await client.discover("research.summarize")
        if researchers:
            researcher = researchers[0]
            print(f"\n📚 Delegating to {researcher['agent_id']}...")
            
            task = Task("research.summarize", {
                "topic": "mesh networking",
                "max_length": 100
            })
            
            result = await client_agent.delegate(researcher['agent_id'], task)
            print(f"✅ Result: {result}")
    
    await router.stop_transport()
    print("\n✅ Demo complete!")


def main():
    parser = argparse.ArgumentParser(description="Distributed Mesh Demo")
    parser.add_argument(
        "--mode",
        choices=["discovery", "node", "client"],
        required=True,
        help="Run mode"
    )
    parser.add_argument("--port", type=int, default=9001, help="Port for node mode")
    parser.add_argument("--name", default="agent-node", help="Name for node mode")
    
    args = parser.parse_args()
    
    if args.mode == "discovery":
        asyncio.run(run_discovery_service())
    elif args.mode == "node":
        asyncio.run(run_agent_node(args.port, args.name))
    elif args.mode == "client":
        asyncio.run(run_client())


if __name__ == "__main__":
    main()
