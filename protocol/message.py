"""
Mesh Protocol - Extended with trust, economic, and coordination message types
"""
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
import json


@dataclass
class Capability:
    """A capability an agent can advertise"""
    name: str
    description: str
    params: Dict[str, str]
    cost: Dict[str, Any] = field(default_factory=lambda: {"type": "free"})
    # Trust extension
    verified_by: Optional[str] = None  # Agent ID of verifier
    certification_proof: Optional[str] = None  # Signature/proof of capability
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "description": self.description,
            "params": self.params,
            "cost": self.cost,
            "verified_by": self.verified_by,
            "certification_proof": self.certification_proof
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "Capability":
        return cls(**data)


@dataclass  
class Task:
    """A task to delegate"""
    capability: str
    params: Dict[str, Any]
    # Economic extension
    budget: Optional[Dict[str, Any]] = None  # Payment budget
    escrow_id: Optional[str] = None  # Associated escrow
    deadline: Optional[str] = None  # ISO timestamp deadline
    priority: int = 1  # 1-10 priority level
    
    def to_dict(self) -> Dict:
        return {
            "capability": self.capability,
            "params": self.params,
            "budget": self.budget,
            "escrow_id": self.escrow_id,
            "deadline": self.deadline,
            "priority": self.priority
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "Task":
        return cls(**data)


@dataclass
class Message:
    """Base message envelope with trust extensions"""
    msg_type: str
    msg_id: str
    from_agent: str
    to_agent: str
    timestamp: str
    payload: Dict[str, Any] = field(default_factory=dict)
    # Trust extension
    signature: Optional[str] = None  # Digital signature
    certificate_hash: Optional[str] = None  # Hash of sender's certificate
    nonce: Optional[str] = None  # Prevent replay attacks
    
    def __post_init__(self):
        if not self.msg_id:
            self.msg_id = str(uuid.uuid4())
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
        if not self.nonce:
            self.nonce = str(uuid.uuid4())[:16]
    
    def to_dict(self) -> Dict:
        return {
            "type": self.msg_type,
            "id": self.msg_id,
            "from": self.from_agent,
            "to": self.to_agent,
            "timestamp": self.timestamp,
            "signature": self.signature,
            "certificate_hash": self.certificate_hash,
            "nonce": self.nonce,
            **self.payload
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_dict(cls, data: Dict) -> "Message":
        core_fields = {"type", "id", "from", "to", "timestamp", "signature", "certificate_hash", "nonce"}
        payload = {k: v for k, v in data.items() if k not in core_fields}
        return cls(
            msg_type=data["type"],
            msg_id=data.get("id", str(uuid.uuid4())),
            from_agent=data["from"],
            to_agent=data["to"],
            timestamp=data.get("timestamp", datetime.utcnow().isoformat()),
            signature=data.get("signature"),
            certificate_hash=data.get("certificate_hash"),
            nonce=data.get("nonce"),
            payload=payload
        )
    
    @classmethod
    def discover(cls, from_agent: str, to_agent: str) -> "Message":
        return cls("DISCOVER", "", from_agent, to_agent, "", {})
    
    @classmethod
    def capabilities(cls, from_agent: str, to_agent: str, caps: List[Capability]) -> "Message":
        return cls("CAPABILITIES", "", from_agent, to_agent, "", 
                   {"capabilities": [c.to_dict() for c in caps]})
    
    @classmethod
    def task(cls, from_agent: str, to_agent: str, task_obj: Task, callback: str) -> "Message":
        return cls("TASK", "", from_agent, to_agent, "",
                   {"task": task_obj.to_dict(), "callback": callback})
    
    @classmethod
    def result(cls, from_agent: str, to_agent: str, task_id: str, 
               status: str, result: Any = None, error: str = None) -> "Message":
        return cls("RESULT", "", from_agent, to_agent, "",
                   {"taskId": task_id, "status": status, "result": result, "error": error})
    
    @classmethod
    def heartbeat(cls, from_agent: str) -> "Message":
        return cls("HEARTBEAT", "", from_agent, "mesh://broadcast", "", {})
    
    # Economic messages
    @classmethod
    def bid(cls, from_agent: str, to_agent: str, task_id: str, 
            price: Dict[str, Any], timeframe: int) -> "Message":
        """Bid on a task"""
        return cls("BID", "", from_agent, to_agent, "",
                   {"task_id": task_id, "price": price, "timeframe": timeframe})
    
    @classmethod
    def payment(cls, from_agent: str, to_agent: str, payment_id: str,
                amount: Dict[str, Any], escrow_release: Optional[str] = None) -> "Message":
        """Send payment or release escrow"""
        return cls("PAYMENT", "", from_agent, to_agent, "",
                   {"payment_id": payment_id, "amount": amount, "escrow_release": escrow_release})
    
    @classmethod
    def rating(cls, from_agent: str, to_agent: str, task_id: str,
               score: float, review: str = "") -> "Message":
        """Rate an agent after task completion"""
        return cls("RATING", "", from_agent, to_agent, "",
                   {"task_id": task_id, "score": score, "review": review})
    
    # Coordination messages
    @classmethod
    def workflow_create(cls, from_agent: str, to_agent: str, 
                        workflow_id: str, tasks: List[Dict]) -> "Message":
        """Create a multi-step workflow"""
        return cls("WORKFLOW_CREATE", "", from_agent, to_agent, "",
                   {"workflow_id": workflow_id, "tasks": tasks})
    
    @classmethod
    def workflow_status(cls, from_agent: str, to_agent: str,
                        workflow_id: str, status: str, progress: Dict) -> "Message":
        """Update workflow status"""
        return cls("WORKFLOW_STATUS", "", from_agent, to_agent, "",
                   {"workflow_id": workflow_id, "status": status, "progress": progress})
    
    @classmethod
    def subtask_result(cls, from_agent: str, to_agent: str, 
                       parent_task_id: str, subtask_id: str,
                       status: str, result: Any = None) -> "Message":
        """Result from a subtask in a workflow"""
        return cls("SUBTASK_RESULT", "", from_agent, to_agent, "",
                   {"parent_task_id": parent_task_id, "subtask_id": subtask_id,
                    "status": status, "result": result})


@dataclass
class TaskDecomposition:
    """Result of decomposing a complex task into subtasks"""
    original_task: Task
    subtasks: List[Task]
    dependencies: Dict[str, List[str]]  # subtask_id -> list of prerequisite subtask_ids
    parallel_groups: List[List[str]]  # Groups that can execute in parallel
    
    def to_dict(self) -> Dict:
        return {
            "original_task": self.original_task.to_dict(),
            "subtasks": [t.to_dict() for t in self.subtasks],
            "dependencies": self.dependencies,
            "parallel_groups": self.parallel_groups
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "TaskDecomposition":
        return cls(
            original_task=Task.from_dict(data["original_task"]),
            subtasks=[Task.from_dict(t) for t in data["subtasks"]],
            dependencies=data["dependencies"],
            parallel_groups=data["parallel_groups"]
        )


@dataclass
class WorkflowStep:
    """A single step in a workflow"""
    step_id: str
    task: Task
    assigned_to: Optional[str] = None
    status: str = "pending"  # pending, running, completed, failed
    result: Any = None
    error: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "step_id": self.step_id,
            "task": self.task.to_dict(),
            "assigned_to": self.assigned_to,
            "status": self.status,
            "result": self.result,
            "error": self.error,
            "started_at": self.started_at,
            "completed_at": self.completed_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "WorkflowStep":
        return cls(
            step_id=data["step_id"],
            task=Task.from_dict(data["task"]),
            assigned_to=data.get("assigned_to"),
            status=data.get("status", "pending"),
            result=data.get("result"),
            error=data.get("error"),
            started_at=data.get("started_at"),
            completed_at=data.get("completed_at")
        )


@dataclass
class Workflow:
    """A multi-step workflow with dependencies"""
    workflow_id: str
    owner: str
    steps: Dict[str, WorkflowStep]
    dependencies: Dict[str, List[str]]  # step_id -> prerequisite step_ids
    status: str = "pending"  # pending, running, completed, failed
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "workflow_id": self.workflow_id,
            "owner": self.owner,
            "steps": {k: v.to_dict() for k, v in self.steps.items()},
            "dependencies": self.dependencies,
            "status": self.status,
            "created_at": self.created_at,
            "completed_at": self.completed_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "Workflow":
        return cls(
            workflow_id=data["workflow_id"],
            owner=data["owner"],
            steps={k: WorkflowStep.from_dict(v) for k, v in data["steps"].items()},
            dependencies=data["dependencies"],
            status=data.get("status", "pending"),
            created_at=data.get("created_at"),
            completed_at=data.get("completed_at")
        )


@dataclass
class EscrowTransaction:
    """An escrow transaction for secure payments"""
    escrow_id: str
    from_agent: str
    to_agent: str
    amount: Dict[str, Any]  # {"currency": "USD", "amount": 100.0}
    status: str = "pending"  # pending, funded, released, disputed, refunded
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    funded_at: Optional[str] = None
    released_at: Optional[str] = None
    task_id: Optional[str] = None
    conditions: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "escrow_id": self.escrow_id,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "amount": self.amount,
            "status": self.status,
            "created_at": self.created_at,
            "funded_at": self.funded_at,
            "released_at": self.released_at,
            "task_id": self.task_id,
            "conditions": self.conditions
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "EscrowTransaction":
        return cls(**data)


@dataclass
class Bid:
    """A bid on a task"""
    bid_id: str
    task_id: str
    bidder: str
    price: Dict[str, Any]
    timeframe: int  # Estimated hours
    proposal: str = ""
    status: str = "active"  # active, accepted, rejected, expired
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict:
        return {
            "bid_id": self.bid_id,
            "task_id": self.task_id,
            "bidder": self.bidder,
            "price": self.price,
            "timeframe": self.timeframe,
            "proposal": self.proposal,
            "status": self.status,
            "created_at": self.created_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "Bid":
        return cls(**data)


@dataclass
class Rating:
    """A rating/review between agents"""
    rating_id: str
    from_agent: str
    to_agent: str
    task_id: str
    score: float  # 1.0 to 5.0
    review: str
    verified: bool = False  # Whether the rater actually worked with the ratee
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict:
        return {
            "rating_id": self.rating_id,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "task_id": self.task_id,
            "score": self.score,
            "review": self.review,
            "verified": self.verified,
            "created_at": self.created_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "Rating":
        return cls(**data)
