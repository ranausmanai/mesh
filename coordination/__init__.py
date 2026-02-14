"""
Coordination Layer for Mesh
Provides task decomposition, workflow engine, and parallel execution
"""
import asyncio
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Set, Tuple
from datetime import datetime
from enum import Enum
import uuid

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mesh.coordination")


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class WorkflowStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class SubTask:
    """A subtask in a decomposed task"""
    subtask_id: str
    name: str
    capability: str
    params: Dict[str, Any]
    dependencies: List[str] = field(default_factory=list)
    estimated_duration: int = 60  # seconds
    priority: int = 5  # 1-10
    assigned_to: Optional[str] = None
    status: TaskStatus = TaskStatus.PENDING
    result: Any = None
    error: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "subtask_id": self.subtask_id,
            "name": self.name,
            "capability": self.capability,
            "params": self.params,
            "dependencies": self.dependencies,
            "estimated_duration": self.estimated_duration,
            "priority": self.priority,
            "assigned_to": self.assigned_to,
            "status": self.status.value,
            "result": self.result,
            "error": self.error,
            "started_at": self.started_at,
            "completed_at": self.completed_at
        }


@dataclass
class WorkflowDefinition:
    """Definition of a multi-step workflow"""
    workflow_id: str
    name: str
    description: str
    steps: List[SubTask]
    owner: str
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    global_timeout: int = 3600  # seconds
    
    def to_dict(self) -> Dict:
        return {
            "workflow_id": self.workflow_id,
            "name": self.name,
            "description": self.description,
            "steps": [s.to_dict() for s in self.steps],
            "owner": self.owner,
            "created_at": self.created_at,
            "global_timeout": self.global_timeout
        }


@dataclass
class WorkflowInstance:
    """A running instance of a workflow"""
    instance_id: str
    definition_id: str
    owner: str
    status: WorkflowStatus = WorkflowStatus.PENDING
    step_results: Dict[str, Any] = field(default_factory=dict)
    step_status: Dict[str, TaskStatus] = field(default_factory=dict)
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    current_step_ids: Set[str] = field(default_factory=set)
    failed_steps: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            "instance_id": self.instance_id,
            "definition_id": self.definition_id,
            "owner": self.owner,
            "status": self.status.value,
            "step_results": self.step_results,
            "step_status": {k: v.value for k, v in self.step_status.items()},
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "current_step_ids": list(self.current_step_ids),
            "failed_steps": self.failed_steps
        }


class TaskDecomposer:
    """
    Decomposes complex tasks into subtasks.
    Can use LLM or rule-based decomposition.
    """
    
    def __init__(self):
        self.decomposition_rules: Dict[str, Callable] = {}
        self.llm_client: Optional[Any] = None
    
    def register_rule(self, task_type: str, rule_fn: Callable):
        """Register a decomposition rule for a task type"""
        self.decomposition_rules[task_type] = rule_fn
    
    def set_llm_client(self, llm_client):
        """Set LLM client for intelligent decomposition"""
        self.llm_client = llm_client
    
    def decompose(self, task_name: str, task_params: Dict[str, Any],
                  task_type: Optional[str] = None) -> List[SubTask]:
        """
        Decompose a task into subtasks.
        First tries rule-based, then falls back to LLM if available.
        """
        # Try rule-based decomposition
        if task_type and task_type in self.decomposition_rules:
            return self.decomposition_rules[task_type](task_name, task_params)
        
        # Try LLM-based decomposition
        if self.llm_client:
            return self._llm_decompose(task_name, task_params)
        
        # Default: single subtask
        return [SubTask(
            subtask_id=f"sub_{uuid.uuid4().hex[:8]}",
            name=task_name,
            capability=task_type or "general.execute",
            params=task_params
        )]
    
    def _llm_decompose(self, task_name: str, task_params: Dict) -> List[SubTask]:
        """Use LLM to decompose task"""
        # Mock LLM decomposition - in production, use actual LLM
        # This is a simple rule-based fallback
        
        subtasks = []
        
        # Check for common patterns
        if "research" in task_name.lower() or "analyze" in task_name.lower():
            # Research workflow
            subtasks.extend([
                SubTask(
                    subtask_id=f"sub_{uuid.uuid4().hex[:8]}_1",
                    name="Gather Information",
                    capability="research.search",
                    params={"query": task_params.get("topic", task_name)},
                    estimated_duration=120
                ),
                SubTask(
                    subtask_id=f"sub_{uuid.uuid4().hex[:8]}_2",
                    name="Summarize Findings",
                    capability="research.summarize",
                    params={"topic": task_params.get("topic", task_name)},
                    dependencies=[subtasks[-1].subtask_id] if subtasks else [],
                    estimated_duration=60
                )
            ])
        
        elif "build" in task_name.lower() or "create" in task_name.lower():
            # Build workflow
            subtasks.extend([
                SubTask(
                    subtask_id=f"sub_{uuid.uuid4().hex[:8]}_1",
                    name="Design Architecture",
                    capability="design.architecture",
                    params={"requirements": task_params},
                    estimated_duration=180
                ),
                SubTask(
                    subtask_id=f"sub_{uuid.uuid4().hex[:8]}_2",
                    name="Generate Code",
                    capability="code.generate",
                    params={"description": task_params.get("description", task_name)},
                    dependencies=[subtasks[-1].subtask_id] if subtasks else [],
                    estimated_duration=300
                ),
                SubTask(
                    subtask_id=f"sub_{uuid.uuid4().hex[:8]}_3",
                    name="Test Implementation",
                    capability="code.test",
                    params={},
                    dependencies=[subtasks[-1].subtask_id] if len(subtasks) > 1 else [],
                    estimated_duration=120
                )
            ])
        
        else:
            # Default single task
            subtasks.append(SubTask(
                subtask_id=f"sub_{uuid.uuid4().hex[:8]}",
                name=task_name,
                capability=task_params.get("capability", "general.execute"),
                params=task_params
            ))
        
        return subtasks
    
    def analyze_dependencies(self, subtasks: List[SubTask]) -> Dict[str, List[str]]:
        """
        Analyze and suggest dependencies between subtasks.
        Returns a map of subtask_id -> list of prerequisite subtask_ids.
        """
        dependencies = {}
        
        # Build capability groups
        capability_order = {
            "research.search": 1,
            "research.summarize": 2,
            "design.architecture": 1,
            "code.generate": 2,
            "code.test": 3,
            "review.code": 3
        }
        
        for i, task in enumerate(subtasks):
            deps = []
            
            # Add explicit dependencies
            deps.extend(task.dependencies)
            
            # Infer dependencies based on capability order
            task_order = capability_order.get(task.capability, 0)
            for j, other_task in enumerate(subtasks[:i]):
                other_order = capability_order.get(other_task.capability, 0)
                if other_order < task_order and other_task.subtask_id not in deps:
                    # Potential dependency
                    deps.append(other_task.subtask_id)
            
            dependencies[task.subtask_id] = deps
        
        return dependencies
    
    def build_parallel_groups(self, subtasks: List[SubTask], 
                              dependencies: Dict[str, List[str]]) -> List[List[str]]:
        """
        Build groups of subtasks that can execute in parallel.
        Uses topological sorting.
        """
        remaining = set(st.subtask_id for st in subtasks)
        groups = []
        completed = set()
        
        while remaining:
            # Find tasks with all dependencies satisfied
            ready = []
            for task_id in remaining:
                deps = dependencies.get(task_id, [])
                if all(d in completed for d in deps):
                    ready.append(task_id)
            
            if not ready:
                # Circular dependency or bug
                logger.error("Could not resolve dependencies")
                break
            
            groups.append(ready)
            completed.update(ready)
            remaining -= set(ready)
        
        return groups


class WorkflowEngine:
    """
    Executes workflows with parallel subtask execution,
    dependency resolution, and error handling.
    """
    
    def __init__(self, mesh_router):
        self.router = mesh_router
        self.definitions: Dict[str, WorkflowDefinition] = {}
        self.instances: Dict[str, WorkflowInstance] = {}
        self.decomposer = TaskDecomposer()
        self.execution_hooks: List[Callable] = []
    
    def register_hook(self, hook: Callable):
        """Register a hook to be called on workflow events"""
        self.execution_hooks.append(hook)
    
    def create_workflow(self, name: str, description: str, 
                       steps: List[SubTask], owner: str) -> WorkflowDefinition:
        """Create a new workflow definition"""
        workflow_id = f"wf_{uuid.uuid4().hex[:12]}"
        
        definition = WorkflowDefinition(
            workflow_id=workflow_id,
            name=name,
            description=description,
            steps=steps,
            owner=owner
        )
        
        self.definitions[workflow_id] = definition
        logger.info(f"Created workflow definition: {workflow_id}")
        return definition
    
    def decompose_to_workflow(self, task_name: str, task_params: Dict,
                              task_type: str, owner: str) -> WorkflowDefinition:
        """Decompose a task and create a workflow from it"""
        subtasks = self.decomposer.decompose(task_name, task_params, task_type)
        dependencies = self.decomposer.analyze_dependencies(subtasks)
        
        # Add dependencies to subtasks
        for st in subtasks:
            st.dependencies = dependencies.get(st.subtask_id, [])
        
        return self.create_workflow(
            name=f"Decomposed: {task_name}",
            description=f"Auto-generated workflow for {task_name}",
            steps=subtasks,
            owner=owner
        )
    
    async def start_workflow(self, workflow_id: str, 
                            owner: str) -> WorkflowInstance:
        """Start a workflow instance"""
        if workflow_id not in self.definitions:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        definition = self.definitions[workflow_id]
        
        instance = WorkflowInstance(
            instance_id=f"inst_{uuid.uuid4().hex[:12]}",
            definition_id=workflow_id,
            owner=owner,
            status=WorkflowStatus.RUNNING,
            started_at=datetime.utcnow().isoformat()
        )
        
        # Initialize step statuses
        for step in definition.steps:
            instance.step_status[step.subtask_id] = TaskStatus.PENDING
        
        self.instances[instance.instance_id] = instance
        
        # Find initial steps (no dependencies)
        initial_steps = [
            step for step in definition.steps
            if not step.dependencies
        ]
        
        instance.current_step_ids = {s.subtask_id for s in initial_steps}
        
        logger.info(f"Started workflow instance: {instance.instance_id}")
        
        # Execute initial steps in parallel
        asyncio.create_task(self._execute_parallel_steps(instance, initial_steps))
        
        return instance
    
    async def _execute_parallel_steps(self, instance: WorkflowInstance, 
                                     steps: List[SubTask]):
        """Execute a group of steps in parallel"""
        tasks = [self._execute_step(instance, step) for step in steps]
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _execute_step(self, instance: WorkflowInstance, step: SubTask):
        """Execute a single workflow step"""
        step.status = TaskStatus.RUNNING
        step.started_at = datetime.utcnow().isoformat()
        instance.step_status[step.subtask_id] = TaskStatus.RUNNING
        
        # Find capable agents
        capable_agents = self.router.find_capable_agents(step.capability)
        
        if not capable_agents:
            logger.error(f"No agents found for capability: {step.capability}")
            step.status = TaskStatus.FAILED
            step.error = f"No agents available for {step.capability}"
            instance.step_status[step.subtask_id] = TaskStatus.FAILED
            instance.failed_steps.append(step.subtask_id)
            await self._handle_step_completion(instance, step)
            return
        
        # Assign to first capable agent (could use bidding in production)
        agent_info = capable_agents[0]
        step.assigned_to = agent_info.agent_id
        
        try:
            # Import here to avoid circular dependency
            from mesh.protocol.message import Task
            
            task = Task(
                capability=step.capability,
                params=step.params
            )
            
            # Delegate task
            result = await self.router.agents[instance.owner].delegate(
                agent_info.agent_id, task
            )
            
            step.result = result
            step.status = TaskStatus.COMPLETED
            step.completed_at = datetime.utcnow().isoformat()
            instance.step_status[step.subtask_id] = TaskStatus.COMPLETED
            instance.step_results[step.subtask_id] = result
            
            logger.info(f"Step {step.subtask_id} completed successfully")
            
        except Exception as e:
            logger.error(f"Step {step.subtask_id} failed: {e}")
            step.status = TaskStatus.FAILED
            step.error = str(e)
            instance.step_status[step.subtask_id] = TaskStatus.FAILED
            instance.failed_steps.append(step.subtask_id)
        
        await self._handle_step_completion(instance, step)
    
    async def _handle_step_completion(self, instance: WorkflowInstance, 
                                     completed_step: SubTask):
        """Handle step completion and trigger next steps"""
        definition = self.definitions[instance.definition_id]
        
        # Check if workflow is complete
        all_completed = all(
            status == TaskStatus.COMPLETED 
            for status in instance.step_status.values()
        )
        any_failed = any(
            status == TaskStatus.FAILED
            for status in instance.step_status.values()
        )
        
        if all_completed:
            instance.status = WorkflowStatus.COMPLETED
            instance.completed_at = datetime.utcnow().isoformat()
            logger.info(f"Workflow {instance.instance_id} completed successfully")
            
            # Call hooks
            for hook in self.execution_hooks:
                try:
                    await hook(instance)
                except Exception as e:
                    logger.error(f"Hook error: {e}")
            return
        
        if any_failed:
            # Check if we should continue or fail
            # For now, fail on first error
            instance.status = WorkflowStatus.FAILED
            instance.completed_at = datetime.utcnow().isoformat()
            logger.warning(f"Workflow {instance.instance_id} failed")
            return
        
        # Find next steps that are now ready
        next_steps = []
        for step in definition.steps:
            if instance.step_status[step.subtask_id] == TaskStatus.PENDING:
                # Check if all dependencies are completed
                deps_satisfied = all(
                    instance.step_status.get(dep) == TaskStatus.COMPLETED
                    for dep in step.dependencies
                )
                if deps_satisfied:
                    next_steps.append(step)
        
        if next_steps:
            instance.current_step_ids = {s.subtask_id for s in next_steps}
            asyncio.create_task(self._execute_parallel_steps(instance, next_steps))
    
    def get_instance_status(self, instance_id: str) -> Optional[Dict]:
        """Get status of a workflow instance"""
        if instance_id not in self.instances:
            return None
        
        instance = self.instances[instance_id]
        definition = self.definitions.get(instance.definition_id)
        
        return {
            "instance": instance.to_dict(),
            "definition": definition.to_dict() if definition else None,
            "progress": {
                "total_steps": len(definition.steps) if definition else 0,
                "completed": sum(1 for s in instance.step_status.values() 
                               if s == TaskStatus.COMPLETED),
                "failed": len(instance.failed_steps),
                "pending": sum(1 for s in instance.step_status.values() 
                             if s == TaskStatus.PENDING),
                "running": sum(1 for s in instance.step_status.values() 
                             if s == TaskStatus.RUNNING)
            }
        }
    
    async def cancel_workflow(self, instance_id: str) -> bool:
        """Cancel a running workflow"""
        if instance_id not in self.instances:
            return False
        
        instance = self.instances[instance_id]
        if instance.status not in [WorkflowStatus.PENDING, WorkflowStatus.RUNNING]:
            return False
        
        instance.status = WorkflowStatus.CANCELLED
        instance.completed_at = datetime.utcnow().isoformat()
        
        logger.info(f"Cancelled workflow {instance_id}")
        return True


class ResultVerifier:
    """
    Verifies results from agents to ensure quality and correctness.
    Can use multiple verification strategies.
    """
    
    def __init__(self):
        self.verification_strategies: Dict[str, Callable] = {}
        self.llm_client: Optional[Any] = None
    
    def register_strategy(self, capability: str, strategy: Callable):
        """Register a verification strategy for a capability"""
        self.verification_strategies[capability] = strategy
    
    def set_llm_client(self, llm_client):
        """Set LLM client for verification"""
        self.llm_client = llm_client
    
    async def verify(self, task: Any, result: Any, 
                    capability: str) -> Tuple[bool, float, str]:
        """
        Verify a result.
        Returns (is_valid, confidence_score, explanation).
        """
        # Try specific strategy
        if capability in self.verification_strategies:
            return await self.verification_strategies[capability](task, result)
        
        # Default verification strategies
        if capability.startswith("code."):
            return await self._verify_code(task, result)
        elif capability.startswith("research."):
            return await self._verify_research(task, result)
        elif capability.startswith("math."):
            return await self._verify_math(task, result)
        
        # Generic verification
        return self._generic_verify(task, result)
    
    async def _verify_code(self, task: Any, result: Any) -> Tuple[bool, float, str]:
        """Verify code results"""
        if not isinstance(result, str):
            return False, 0.0, "Code result should be a string"
        
        # Basic checks
        checks = {
            "has_content": len(result.strip()) > 0,
            "looks_like_code": any(kw in result for kw in ["def ", "class ", "import ", "="]),
            "no_syntax_error_marker": "SyntaxError" not in result and "Error:" not in result[:100]
        }
        
        score = sum(checks.values()) / len(checks)
        
        return score >= 0.5, score, f"Code verification: {sum(checks.values())}/{len(checks)} checks passed"
    
    async def _verify_research(self, task: Any, result: Any) -> Tuple[bool, float, str]:
        """Verify research results"""
        if not isinstance(result, str):
            return False, 0.0, "Research result should be a string"
        
        # Basic checks
        checks = {
            "has_content": len(result.strip()) > 20,
            "coherent": "." in result,
            "relevant": True  # Would need LLM to check relevance
        }
        
        score = sum(checks.values()) / len(checks)
        
        return score >= 0.5, score, f"Research verification: {sum(checks.values())}/{len(checks)} checks passed"
    
    async def _verify_math(self, task: Any, result: Any) -> Tuple[bool, float, str]:
        """Verify mathematical results"""
        # For math, we can often verify by recomputing
        try:
            if isinstance(result, (int, float)):
                # Check if result is reasonable (not NaN, Inf)
                import math
                if math.isnan(result) or math.isinf(result):
                    return False, 0.0, "Result is NaN or Inf"
                return True, 0.95, "Numeric result verified"
            
            return True, 0.7, "Non-numeric math result"
        except Exception as e:
            return False, 0.0, f"Verification error: {e}"
    
    def _generic_verify(self, task: Any, result: Any) -> Tuple[bool, float, str]:
        """Generic verification for unknown result types"""
        if result is None:
            return False, 0.0, "Result is None"
        
        if isinstance(result, str) and len(result.strip()) == 0:
            return False, 0.0, "Empty string result"
        
        return True, 0.5, "Generic verification passed (no specific checks)"
    
    async def cross_verify(self, task: Any, agents: List[str], 
                          capability: str, router) -> Tuple[Any, float, Dict]:
        """
        Get results from multiple agents and verify by comparison.
        Returns (consensus_result, confidence, details).
        """
        from mesh.protocol.message import Task
        
        results = []
        for agent_id in agents:
            try:
                task_obj = Task(capability=capability, params=task.params if hasattr(task, 'params') else task)
                result = await router.agents[list(router.agents.keys())[0]].delegate(agent_id, task_obj)
                results.append((agent_id, result))
            except Exception as e:
                logger.error(f"Cross-verify failed for {agent_id}: {e}")
        
        if len(results) < 2:
            return results[0][1] if results else None, 0.5, {"error": "Insufficient results"}
        
        # Simple consensus: pick most common result
        from collections import Counter
        result_counts = Counter(str(r[1]) for r in results)
        most_common = result_counts.most_common(1)[0]
        
        confidence = most_common[1] / len(results)
        consensus = [r[1] for r in results if str(r[1]) == most_common[0]][0]
        
        return consensus, confidence, {
            "total_agents": len(agents),
            "successful": len(results),
            "agreement": most_common[1],
            "confidence": confidence
        }


class ParallelExecutor:
    """
    Executes tasks in parallel with concurrency control.
    """
    
    def __init__(self, max_concurrent: int = 10):
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.results: Dict[str, Any] = {}
        self.errors: Dict[str, Exception] = {}
    
    async def execute(self, task_id: str, coro) -> Any:
        """Execute a coroutine with concurrency control"""
        async with self.semaphore:
            try:
                result = await coro
                self.results[task_id] = result
                return result
            except Exception as e:
                self.errors[task_id] = e
                raise
    
    async def execute_many(self, tasks: List[Tuple[str, Any]]) -> Dict[str, Any]:
        """
        Execute many tasks in parallel.
        tasks: List of (task_id, coroutine) tuples.
        """
        async def wrapper(task_id, coro):
            async with self.semaphore:
                try:
                    result = await coro
                    self.results[task_id] = result
                    return task_id, result, None
                except Exception as e:
                    self.errors[task_id] = e
                    return task_id, None, e
        
        # Execute all tasks
        coros = [wrapper(tid, coro) for tid, coro in tasks]
        completed = await asyncio.gather(*coros, return_exceptions=True)
        
        results = {}
        for item in completed:
            if isinstance(item, Exception):
                continue
            task_id, result, error = item
            if error is None:
                results[task_id] = result
        
        return results
    
    def get_results(self) -> Dict[str, Any]:
        """Get all successful results"""
        return self.results.copy()
    
    def get_errors(self) -> Dict[str, Exception]:
        """Get all errors"""
        return self.errors.copy()
