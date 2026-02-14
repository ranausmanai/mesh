"""
Example Agents - Reference implementations
"""
import asyncio
from typing import Any
import sys
import os

# Handle imports for both module and direct execution
if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from core.agent import Agent
    from protocol.message import Capability, Task
else:
    try:
        from ..core.agent import Agent
        from ..protocol.message import Capability, Task
    except ImportError:
        from core.agent import Agent
        from protocol.message import Capability, Task


class CoderAgent(Agent):
    """Agent that can generate and execute code"""
    
    def __init__(self, agent_id: str, router):
        super().__init__(agent_id, router)
        
        # Add capabilities
        self.add_capability(
            Capability(
                name="code.generate",
                description="Generate Python code from description",
                params={"description": "string", "language": "string"}
            ),
            self._handle_code_generate
        )
        
        self.add_capability(
            Capability(
                name="code.execute",
                description="Execute Python code safely",
                params={"code": "string"}
            ),
            self._handle_code_execute
        )
    
    def _handle_code_generate(self, task: Task) -> str:
        """Generate simple code"""
        desc = task.params.get("description", "")
        lang = task.params.get("language", "python")
        
        # Simple template-based generation
        if "hello" in desc.lower() or "world" in desc.lower():
            return f"# {lang}\nprint('Hello, World!')"
        
        if "add" in desc.lower() or "sum" in desc.lower():
            return f"""# {lang}
def add(a, b):
    return a + b

result = add(5, 3)
print(f"Result: {{result}}")
"""
        
        return f"# {lang}\n# TODO: Implement: {desc}"
    
    def _handle_code_execute(self, task: Task) -> dict:
        """Execute code safely"""
        code = task.params.get("code", "")
        
        # Restricted execution environment
        safe_globals = {"__builtins__": {}}
        safe_locals = {}
        
        output = []
        
        try:
            exec(code, safe_globals, safe_locals)
            return {
                "success": True,
                "locals": {k: str(v) for k, v in safe_locals.items()},
                "output": output
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }


class ResearcherAgent(Agent):
    """Agent that can search and summarize information"""
    
    def __init__(self, agent_id: str, router):
        super().__init__(agent_id, router)
        
        self.add_capability(
            Capability(
                name="research.summarize",
                description="Summarize a topic concisely",
                params={"topic": "string", "max_length": "number"}
            ),
            self._handle_summarize
        )
        
        self.add_capability(
            Capability(
                name="research.facts",
                description="Get facts about a topic",
                params={"topic": "string", "count": "number"}
            ),
            self._handle_facts
        )
    
    def _handle_summarize(self, task: Task) -> str:
        """Generate a summary"""
        topic = task.params.get("topic", "")
        max_len = task.params.get("max_length", 100)
        
        # Simulated research
        summaries = {
            "ai": "AI is the simulation of human intelligence by machines.",
            "python": "Python is a high-level programming language known for readability.",
            "mesh": "Mesh networking enables decentralized peer-to-peer communication."
        }
        
        summary = summaries.get(topic.lower(), f"{topic} is an interesting subject.")
        return summary[:max_len]
    
    def _handle_facts(self, task: Task) -> list:
        """Get facts"""
        topic = task.params.get("topic", "")
        count = task.params.get("count", 3)
        
        facts_db = {
            "python": [
                "Created by Guido van Rossum in 1991",
                "Named after Monty Python",
                "Uses indentation for code blocks",
                "Has a massive standard library"
            ],
            "ai": [
                "First coined in 1956 at Dartmouth",
                "Machine learning is a subset of AI",
                "Neural networks mimic biological neurons"
            ]
        }
        
        facts = facts_db.get(topic.lower(), [f"Fact {i} about {topic}" for i in range(1, count + 1)])
        return facts[:count]


class OrchestratorAgent(Agent):
    """Agent that coordinates other agents"""
    
    def __init__(self, agent_id: str, router):
        super().__init__(agent_id, router)
        
        self.add_capability(
            Capability(
                name="orchestrate.build",
                description="Build a project by coordinating multiple agents",
                params={"project_type": "string", "requirements": "string"}
            ),
            self._handle_build
        )
    
    async def _handle_build(self, task: Task) -> dict:
        """Orchestrate a build by delegating to specialists"""
        project_type = task.params.get("project_type", "")
        requirements = task.params.get("requirements", "")
        
        results = {}
        
        # Find capable agents
        coders = self.router.find_capable_agents("code.generate")
        researchers = self.router.find_capable_agents("research.summarize")
        
        if coders:
            # Delegate code generation
            code_task = Task(
                capability="code.generate",
                params={"description": requirements, "language": "python"}
            )
            try:
                code_result = await self.delegate(coders[0].agent_id, code_task)
                results["code"] = code_result
            except Exception as e:
                results["code_error"] = str(e)
        
        if researchers:
            # Delegate research
            research_task = Task(
                capability="research.summarize",
                params={"topic": project_type, "max_length": 200}
            )
            try:
                research_result = await self.delegate(researchers[0].agent_id, research_task)
                results["research"] = research_result
            except Exception as e:
                results["research_error"] = str(e)
        
        return {
            "project_type": project_type,
            "delegated_to": len(results),
            "results": results
        }
