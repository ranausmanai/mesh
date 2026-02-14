"""
LLM Integration Layer for Mesh
Provides LLM client abstraction and LLM-powered agents
"""
import asyncio
import json
import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, AsyncIterator, Callable, Union
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mesh.llm")


class MessageRole(Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


@dataclass
class LLMMessage:
    """A message in an LLM conversation"""
    role: MessageRole
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "role": self.role.value,
            "content": self.content,
            **self.metadata
        }
    
    @classmethod
    def system(cls, content: str) -> "LLMMessage":
        return cls(role=MessageRole.SYSTEM, content=content)
    
    @classmethod
    def user(cls, content: str) -> "LLMMessage":
        return cls(role=MessageRole.USER, content=content)
    
    @classmethod
    def assistant(cls, content: str) -> "LLMMessage":
        return cls(role=MessageRole.ASSISTANT, content=content)


@dataclass
class LLMResponse:
    """Response from an LLM"""
    content: str
    model: str
    usage: Dict[str, int] = field(default_factory=dict)
    finish_reason: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "content": self.content,
            "model": self.model,
            "usage": self.usage,
            "finish_reason": self.finish_reason,
            **self.metadata
        }


@dataclass
class LLMConfig:
    """Configuration for LLM client"""
    model: str
    temperature: float = 0.7
    max_tokens: int = 2000
    top_p: float = 1.0
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    timeout: int = 60
    
    def to_dict(self) -> Dict:
        return {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": self.top_p,
            "frequency_penalty": self.frequency_penalty,
            "presence_penalty": self.presence_penalty
        }


class LLMClient(ABC):
    """Abstract base class for LLM clients"""
    
    @abstractmethod
    async def complete(self, messages: List[LLMMessage], 
                      config: Optional[LLMConfig] = None) -> LLMResponse:
        """Get completion from LLM"""
        pass
    
    @abstractmethod
    async def stream(self, messages: List[LLMMessage],
                    config: Optional[LLMConfig] = None) -> AsyncIterator[str]:
        """Stream completion from LLM"""
        pass
    
    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """Count tokens in text"""
        pass


class MockLLMClient(LLMClient):
    """Mock LLM client for testing"""
    
    def __init__(self, model: str = "mock-llm"):
        self.model = model
        self.responses: Dict[str, str] = {}
        self.default_response = "I'm a mock LLM. This is a default response."
    
    def set_response(self, prompt_pattern: str, response: str):
        """Set a canned response for a prompt pattern"""
        self.responses[prompt_pattern] = response
    
    async def complete(self, messages: List[LLMMessage],
                      config: Optional[LLMConfig] = None) -> LLMResponse:
        """Get mock completion"""
        prompt = messages[-1].content if messages else ""
        
        # Find matching response
        response = self.default_response
        for pattern, resp in self.responses.items():
            if pattern.lower() in prompt.lower():
                response = resp
                break
        
        # Simple mock logic based on prompt
        if "decompose" in prompt.lower() or "break down" in prompt.lower():
            response = self._mock_decompose(prompt)
        elif "summarize" in prompt.lower():
            response = self._mock_summarize(prompt)
        elif "code" in prompt.lower() or "python" in prompt.lower():
            response = self._mock_code(prompt)
        elif "price" in prompt.lower() or "cost" in prompt.lower():
            response = self._mock_price_estimate(prompt)
        
        return LLMResponse(
            content=response,
            model=self.model,
            usage={"prompt_tokens": len(prompt.split()), 
                   "completion_tokens": len(response.split()),
                   "total_tokens": len(prompt.split()) + len(response.split())}
        )
    
    async def stream(self, messages: List[LLMMessage],
                    config: Optional[LLMConfig] = None) -> AsyncIterator[str]:
        """Stream mock response"""
        response = await self.complete(messages, config)
        words = response.content.split()
        for word in words:
            yield word + " "
            await asyncio.sleep(0.01)
    
    def count_tokens(self, text: str) -> int:
        """Mock token count"""
        return len(text.split())
    
    def _mock_decompose(self, prompt: str) -> str:
        """Mock task decomposition"""
        return json.dumps({
            "subtasks": [
                {"name": "Research phase", "capability": "research.search", "estimated_duration": 120, "description": "Research the topic"},
                {"name": "Analysis phase", "capability": "research.analyze", "estimated_duration": 180, "description": "Analyze findings", "depends_on": ["Research phase"]},
                {"name": "Implementation", "capability": "code.generate", "estimated_duration": 300, "description": "Implement solution", "depends_on": ["Analysis phase"]},
                {"name": "Testing", "capability": "code.test", "estimated_duration": 120, "description": "Test implementation", "depends_on": ["Implementation"]}
            ]
        })
    
    def _mock_summarize(self, prompt: str) -> str:
        """Mock summarization"""
        return "This is a concise summary of the provided content. Key points include the main topic, supporting arguments, and conclusion."
    
    def _mock_code(self, prompt: str) -> str:
        """Mock code generation"""
        return '''```python
def example_function():
    """Generated code"""
    print("Hello from generated code!")
    return True
```'''
    
    def _mock_price_estimate(self, prompt: str) -> str:
        """Mock price estimation"""
        return json.dumps({
            "estimated_cost": 50.0,
            "currency": "USD",
            "confidence": 0.8,
            "breakdown": {
                "base_cost": 30.0,
                "complexity_premium": 10.0,
                "urgency_premium": 10.0
            }
        })


class OpenAIClient(LLMClient):
    """OpenAI API client"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o"):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.base_url = "https://api.openai.com/v1"
        
        if not self.api_key:
            logger.warning("No OpenAI API key provided")
    
    async def complete(self, messages: List[LLMMessage],
                      config: Optional[LLMConfig] = None) -> LLMResponse:
        """Get completion from OpenAI"""
        try:
            import openai
            
            client = openai.AsyncOpenAI(api_key=self.api_key)
            
            cfg = config or LLMConfig(model=self.model)
            
            response = await client.chat.completions.create(
                model=cfg.model or self.model,
                messages=[m.to_dict() for m in messages],
                temperature=cfg.temperature,
                max_tokens=cfg.max_tokens,
                top_p=cfg.top_p,
                frequency_penalty=cfg.frequency_penalty,
                presence_penalty=cfg.presence_penalty,
                timeout=cfg.timeout
            )
            
            return LLMResponse(
                content=response.choices[0].message.content,
                model=response.model,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                finish_reason=response.choices[0].finish_reason
            )
        except ImportError:
            logger.error("OpenAI package not installed")
            raise
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise
    
    async def stream(self, messages: List[LLMMessage],
                    config: Optional[LLMConfig] = None) -> AsyncIterator[str]:
        """Stream completion from OpenAI"""
        try:
            import openai
            
            client = openai.AsyncOpenAI(api_key=self.api_key)
            cfg = config or LLMConfig(model=self.model)
            
            stream = await client.chat.completions.create(
                model=cfg.model or self.model,
                messages=[m.to_dict() for m in messages],
                temperature=cfg.temperature,
                max_tokens=cfg.max_tokens,
                stream=True
            )
            
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"OpenAI streaming error: {e}")
            raise
    
    def count_tokens(self, text: str) -> int:
        """Count tokens using tiktoken"""
        try:
            import tiktoken
            encoding = tiktoken.encoding_for_model(self.model)
            return len(encoding.encode(text))
        except:
            # Fallback
            return len(text.split()) * 1.3


class AnthropicClient(LLMClient):
    """Anthropic Claude API client"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-sonnet-20240229"):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model
        
        if not self.api_key:
            logger.warning("No Anthropic API key provided")
    
    async def complete(self, messages: List[LLMMessage],
                      config: Optional[LLMConfig] = None) -> LLMResponse:
        """Get completion from Anthropic"""
        try:
            import anthropic
            
            client = anthropic.AsyncAnthropic(api_key=self.api_key)
            cfg = config or LLMConfig(model=self.model)
            
            # Convert messages to Anthropic format
            system_msg = None
            conversation = []
            
            for msg in messages:
                if msg.role == MessageRole.SYSTEM:
                    system_msg = msg.content
                else:
                    conversation.append({
                        "role": msg.role.value,
                        "content": msg.content
                    })
            
            response = await client.messages.create(
                model=cfg.model or self.model,
                max_tokens=cfg.max_tokens,
                temperature=cfg.temperature,
                system=system_msg,
                messages=conversation
            )
            
            return LLMResponse(
                content=response.content[0].text,
                model=response.model,
                usage={
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.input_tokens + response.usage.output_tokens
                }
            )
        except ImportError:
            logger.error("Anthropic package not installed")
            raise
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            raise
    
    async def stream(self, messages: List[LLMMessage],
                    config: Optional[LLMConfig] = None) -> AsyncIterator[str]:
        """Stream completion from Anthropic"""
        # Implementation similar to complete but with streaming
        try:
            import anthropic
            
            client = anthropic.AsyncAnthropic(api_key=self.api_key)
            cfg = config or LLMConfig(model=self.model)
            
            system_msg = None
            conversation = []
            for msg in messages:
                if msg.role == MessageRole.SYSTEM:
                    system_msg = msg.content
                else:
                    conversation.append({
                        "role": msg.role.value,
                        "content": msg.content
                    })
            
            async with client.messages.stream(
                model=cfg.model or self.model,
                max_tokens=cfg.max_tokens,
                messages=conversation,
                system=system_msg
            ) as stream:
                async for text in stream.text_stream:
                    yield text
        except Exception as e:
            logger.error(f"Anthropic streaming error: {e}")
            raise
    
    def count_tokens(self, text: str) -> int:
        """Estimate token count for Claude"""
        # Claude uses roughly 1 token per 4 characters for English
        return len(text) // 4


class LLMClientFactory:
    """Factory for creating LLM clients"""
    
    @staticmethod
    def create(provider: str, **kwargs) -> LLMClient:
        """Create an LLM client for the specified provider"""
        if provider.lower() == "openai":
            return OpenAIClient(**kwargs)
        elif provider.lower() == "anthropic":
            return AnthropicClient(**kwargs)
        elif provider.lower() == "mock":
            return MockLLMClient(**kwargs)
        else:
            raise ValueError(f"Unknown provider: {provider}")


class LLMAgentCapabilities:
    """
    LLM-powered capabilities that can be added to agents.
    These use LLM internally but expose as standard Mesh capabilities.
    """
    
    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
    
    async def decompose_task(self, task_description: str, 
                            complexity: str = "medium") -> Dict:
        """Use LLM to decompose a task into subtasks"""
        messages = [
            LLMMessage.system("""You are a task decomposition expert. 
Break down the given task into subtasks. Return JSON format:
{
  "subtasks": [
    {"name": "...", "capability": "...", "estimated_duration": minutes, "description": "..."}
  ]
}"""),
            LLMMessage.user(f"Task: {task_description}\nComplexity: {complexity}")
        ]
        
        response = await self.llm.complete(messages)
        
        # Try to extract JSON from the response
        content = response.content.strip()
        
        # Handle markdown code blocks
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # Return a default structure if parsing fails
            logger.warning(f"Failed to parse LLM decomposition response: {content[:100]}")
            return {
                "subtasks": [
                    {"name": "Task execution", "capability": "general.execute", "estimated_duration": 60, "description": task_description}
                ]
            }
    
    async def generate_code(self, description: str, 
                           language: str = "python") -> str:
        """Use LLM to generate code"""
        messages = [
            LLMMessage.system(f"You are an expert {language} programmer. Generate clean, well-documented code."),
            LLMMessage.user(f"Write {language} code for: {description}")
        ]
        
        response = await self.llm.complete(messages)
        return response.content
    
    async def analyze_sentiment(self, text: str) -> Dict:
        """Use LLM to analyze sentiment"""
        messages = [
            LLMMessage.system("Analyze sentiment. Return JSON: {\"sentiment\": \"positive|negative|neutral\", \"confidence\": 0-1, \"explanation\": \"...\"}"),
            LLMMessage.user(text)
        ]
        
        response = await self.llm.complete(messages)
        try:
            return json.loads(response.content)
        except:
            return {"sentiment": "neutral", "confidence": 0.5, "explanation": response.content}
    
    async def summarize(self, text: str, max_length: int = 200) -> str:
        """Use LLM to summarize text"""
        messages = [
            LLMMessage.system(f"Summarize the following text in {max_length} characters or less."),
            LLMMessage.user(text)
        ]
        
        response = await self.llm.complete(messages)
        return response.content[:max_length]
    
    async def estimate_cost(self, task_description: str, 
                           market_data: Dict = None) -> Dict:
        """Use LLM to estimate task cost"""
        context = json.dumps(market_data) if market_data else "No market data available"
        
        messages = [
            LLMMessage.system("""Estimate the cost of a task in USD. Consider complexity, time required, and market rates.
Return JSON: {"estimated_cost": number, "confidence": 0-1, "time_estimate_hours": number, "breakdown": {...}}"""),
            LLMMessage.user(f"Task: {task_description}\nMarket context: {context}")
        ]
        
        response = await self.llm.complete(messages)
        try:
            return json.loads(response.content)
        except:
            return {"estimated_cost": 50.0, "confidence": 0.5, "time_estimate_hours": 2}
    
    async def evaluate_quality(self, content: str, criteria: List[str]) -> Dict:
        """Use LLM to evaluate quality against criteria"""
        messages = [
            LLMMessage.system(f"""Evaluate the quality of the following content against these criteria: {', '.join(criteria)}
Return JSON: {{"scores": {{criterion: 0-10}}, "overall": 0-10, "feedback": "..."}}"""),
            LLMMessage.user(content)
        ]
        
        response = await self.llm.complete(messages)
        try:
            return json.loads(response.content)
        except:
            return {"scores": {}, "overall": 5, "feedback": response.content}


class AgentComposer:
    """
    Composes agents by combining LLM capabilities with delegation.
    Orchestrator agents use this to intelligently delegate tasks.
    """
    
    def __init__(self, llm_client: LLMClient, router):
        self.llm = llm_client
        self.router = router
        self.llm_caps = LLMAgentCapabilities(llm_client)
    
    async def plan_and_execute(self, goal: str, owner_agent) -> Dict:
        """
        Plan how to achieve a goal and execute the plan.
        Uses LLM to create a plan, then delegates to specialist agents.
        """
        # Step 1: Decompose goal into tasks
        decomposition = await self.llm_caps.decompose_task(goal)
        
        results = []
        
        # Step 2: Execute each subtask
        for subtask in decomposition.get("subtasks", []):
            # Find capable agents
            capable = self.router.find_capable_agents(subtask["capability"])
            
            if not capable:
                # Use LLM directly as fallback
                result = await self._llm_execute(subtask)
            else:
                # Delegate to specialist
                from mesh.protocol.message import Task
                task = Task(
                    capability=subtask["capability"],
                    params={"description": subtask.get("description", "")}
                )
                
                try:
                    result = await owner_agent.delegate(capable[0].agent_id, task)
                except Exception as e:
                    result = {"error": str(e)}
            
            results.append({
                "subtask": subtask,
                "result": result
            })
        
        # Step 3: Synthesize results
        synthesis = await self._synthesize_results(goal, results)
        
        return {
            "goal": goal,
            "plan": decomposition,
            "executions": results,
            "synthesis": synthesis
        }
    
    async def _llm_execute(self, subtask: Dict) -> Any:
        """Execute a subtask using LLM directly"""
        if subtask["capability"].startswith("code."):
            return await self.llm_caps.generate_code(subtask.get("description", ""))
        elif subtask["capability"].startswith("research."):
            return await self.llm_caps.summarize(subtask.get("description", ""))
        else:
            messages = [
                LLMMessage.system(f"Execute this task: {subtask['capability']}"),
                LLMMessage.user(subtask.get("description", ""))
            ]
            response = await self.llm.complete(messages)
            return response.content
    
    async def _synthesize_results(self, goal: str, results: List[Dict]) -> str:
        """Synthesize multiple results into final output"""
        summary = f"Goal: {goal}\n\nResults:\n"
        for i, r in enumerate(results, 1):
            summary += f"\n{i}. {r['subtask']['name']}: {str(r['result'])[:200]}..."
        
        messages = [
            LLMMessage.system("Synthesize these task results into a coherent final answer."),
            LLMMessage.user(summary)
        ]
        
        response = await self.llm.complete(messages)
        return response.content
    
    async def select_best_agent(self, capability: str, 
                                candidates: List[Any],
                                task_description: str) -> Optional[str]:
        """
        Use LLM to select the best agent for a task.
        Considers agent capabilities, reputation, and task fit.
        """
        if len(candidates) <= 1:
            return candidates[0].agent_id if candidates else None
        
        # Build context for LLM
        context = "Available agents:\n"
        for i, agent in enumerate(candidates):
            context += f"{i+1}. {agent.agent_id}\n"
            # Would include reputation, past performance, etc.
        
        context += f"\nTask: {task_description}\nCapability needed: {capability}"
        
        messages = [
            LLMMessage.system("Select the best agent for this task. Reply with just the agent ID."),
            LLMMessage.user(context)
        ]
        
        response = await self.llm.complete(messages)
        selected_id = response.content.strip()
        
        # Validate selection
        for agent in candidates:
            if agent.agent_id in selected_id or selected_id in agent.agent_id:
                return agent.agent_id
        
        # Fallback to first
        return candidates[0].agent_id


# Export main classes
__all__ = [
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
    "AgentComposer"
]
