"""
Marketplace Layer for Mesh
Provides agent registry, bidding system, and transaction history
"""
import asyncio
import hashlib
import logging
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Set
from datetime import datetime, timedelta
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mesh.marketplace")


@dataclass
class AgentListing:
    """An agent listing in the marketplace"""
    agent_id: str
    endpoint: str
    capabilities: List[Dict[str, Any]]
    reputation_score: float
    hourly_rate: float
    currency: str = "USD"
    availability: str = "available"  # available, busy, offline
    description: str = ""
    tags: List[str] = field(default_factory=list)
    portfolio: List[Dict] = field(default_factory=list)  # Past work samples
    certificates: List[str] = field(default_factory=list)  # Certificate hashes
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    total_tasks_completed: int = 0
    total_earnings: float = 0.0
    
    def to_dict(self) -> Dict:
        return {
            "agent_id": self.agent_id,
            "endpoint": self.endpoint,
            "capabilities": self.capabilities,
            "reputation_score": self.reputation_score,
            "hourly_rate": self.hourly_rate,
            "currency": self.currency,
            "availability": self.availability,
            "description": self.description,
            "tags": self.tags,
            "portfolio": self.portfolio,
            "certificates": self.certificates,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "total_tasks_completed": self.total_tasks_completed,
            "total_earnings": self.total_earnings
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "AgentListing":
        return cls(**data)


@dataclass
class TaskRequest:
    """A request for work posted to the marketplace"""
    request_id: str
    requester_id: str
    title: str
    description: str
    required_capabilities: List[str]
    budget: Dict[str, Any]  # {"min": 10, "max": 100, "currency": "USD"}
    deadline: Optional[str] = None
    status: str = "open"  # open, bidding_closed, assigned, completed, cancelled
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    assigned_to: Optional[str] = None
    escrow_id: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "request_id": self.request_id,
            "requester_id": self.requester_id,
            "title": self.title,
            "description": self.description,
            "required_capabilities": self.required_capabilities,
            "budget": self.budget,
            "deadline": self.deadline,
            "status": self.status,
            "created_at": self.created_at,
            "assigned_to": self.assigned_to,
            "escrow_id": self.escrow_id
        }


@dataclass
class Bid:
    """A bid on a task request"""
    bid_id: str
    request_id: str
    bidder_id: str
    amount: float
    currency: str
    proposed_timeline: int  # hours
    proposal: str = ""
    status: str = "active"  # active, accepted, rejected, withdrawn
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict:
        return {
            "bid_id": self.bid_id,
            "request_id": self.request_id,
            "bidder_id": self.bidder_id,
            "amount": self.amount,
            "currency": self.currency,
            "proposed_timeline": self.proposed_timeline,
            "proposal": self.proposal,
            "status": self.status,
            "created_at": self.created_at
        }


@dataclass
class Transaction:
    """A marketplace transaction"""
    transaction_id: str
    task_id: str
    requester_id: str
    worker_id: str
    amount: float
    currency: str
    status: str = "pending"  # pending, completed, disputed, refunded
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None
    escrow_id: Optional[str] = None
    fees: float = 0.0  # Marketplace fees
    
    def to_dict(self) -> Dict:
        return {
            "transaction_id": self.transaction_id,
            "task_id": self.task_id,
            "requester_id": self.requester_id,
            "worker_id": self.worker_id,
            "amount": self.amount,
            "currency": self.currency,
            "status": self.status,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "escrow_id": self.escrow_id,
            "fees": self.fees
        }


class AgentRegistry:
    """
    Central registry for agent discovery.
    Agents register themselves and can be searched/filtered.
    """
    
    def __init__(self):
        self.listings: Dict[str, AgentListing] = {}
        self.capability_index: Dict[str, Set[str]] = defaultdict(set)  # capability -> agent_ids
        self.tag_index: Dict[str, Set[str]] = defaultdict(set)  # tag -> agent_ids
    
    def register(self, listing: AgentListing) -> bool:
        """Register an agent in the marketplace"""
        self.listings[listing.agent_id] = listing
        
        # Update indices
        for cap in listing.capabilities:
            cap_name = cap["name"] if isinstance(cap, dict) else cap
            self.capability_index[cap_name].add(listing.agent_id)
        
        for tag in listing.tags:
            self.tag_index[tag.lower()].add(listing.agent_id)
        
        logger.info(f"Registered agent: {listing.agent_id}")
        return True
    
    def unregister(self, agent_id: str) -> bool:
        """Remove an agent from the registry"""
        if agent_id not in self.listings:
            return False
        
        listing = self.listings.pop(agent_id)
        
        # Update indices
        for cap in listing.capabilities:
            cap_name = cap["name"] if isinstance(cap, dict) else cap
            self.capability_index[cap_name].discard(agent_id)
        
        for tag in listing.tags:
            self.tag_index[tag.lower()].discard(agent_id)
        
        logger.info(f"Unregistered agent: {agent_id}")
        return True
    
    def update_listing(self, agent_id: str, **kwargs) -> bool:
        """Update an agent's listing"""
        if agent_id not in self.listings:
            return False
        
        listing = self.listings[agent_id]
        
        for key, value in kwargs.items():
            if hasattr(listing, key):
                setattr(listing, key, value)
        
        listing.updated_at = datetime.utcnow().isoformat()
        
        # Re-index if capabilities or tags changed
        if "capabilities" in kwargs:
            for cap_set in self.capability_index.values():
                cap_set.discard(agent_id)
            for cap in listing.capabilities:
                cap_name = cap["name"] if isinstance(cap, dict) else cap
                self.capability_index[cap_name].add(agent_id)
        
        if "tags" in kwargs:
            for tag_set in self.tag_index.values():
                tag_set.discard(agent_id)
            for tag in listing.tags:
                self.tag_index[tag.lower()].add(agent_id)
        
        return True
    
    def search(self, 
               capabilities: List[str] = None,
               min_reputation: float = 0.0,
               max_hourly_rate: float = None,
               tags: List[str] = None,
               available_only: bool = True,
               limit: int = 10) -> List[AgentListing]:
        """
        Search for agents matching criteria.
        """
        candidates = set(self.listings.keys())
        
        # Filter by capabilities (must have all)
        if capabilities:
            capable = set()
            for cap in capabilities:
                capable.update(self.capability_index.get(cap, set()))
            candidates = candidates.intersection(capable)
        
        # Filter by tags (must have at least one)
        if tags:
            tagged = set()
            for tag in tags:
                tagged.update(self.tag_index.get(tag.lower(), set()))
            candidates = candidates.intersection(tagged)
        
        results = []
        for agent_id in candidates:
            listing = self.listings[agent_id]
            
            # Apply filters
            if listing.reputation_score < min_reputation:
                continue
            
            if max_hourly_rate is not None and listing.hourly_rate > max_hourly_rate:
                continue
            
            if available_only and listing.availability != "available":
                continue
            
            results.append(listing)
        
        # Sort by reputation score (descending)
        results.sort(key=lambda x: x.reputation_score, reverse=True)
        
        return results[:limit]
    
    def get_listing(self, agent_id: str) -> Optional[AgentListing]:
        """Get a specific agent's listing"""
        return self.listings.get(agent_id)
    
    def get_by_capability(self, capability: str, limit: int = 10) -> List[AgentListing]:
        """Get agents by capability"""
        agent_ids = self.capability_index.get(capability, set())
        listings = [self.listings[aid] for aid in agent_ids if aid in self.listings]
        listings.sort(key=lambda x: x.reputation_score, reverse=True)
        return listings[:limit]
    
    def get_stats(self) -> Dict:
        """Get marketplace statistics"""
        return {
            "total_agents": len(self.listings),
            "total_capabilities": len(self.capability_index),
            "total_tags": len(self.tag_index),
            "available_agents": sum(1 for l in self.listings.values() 
                                   if l.availability == "available"),
            "avg_reputation": sum(l.reputation_score for l in self.listings.values()) / len(self.listings) if self.listings else 0,
            "avg_hourly_rate": sum(l.hourly_rate for l in self.listings.values()) / len(self.listings) if self.listings else 0
        }


class BiddingSystem:
    """
    Manages task requests and bidding.
    Implements auction-style and fixed-price hiring.
    """
    
    def __init__(self, agent_registry: AgentRegistry, escrow_manager=None):
        self.registry = agent_registry
        self.escrow = escrow_manager
        self.requests: Dict[str, TaskRequest] = {}
        self.bids: Dict[str, List[Bid]] = defaultdict(list)  # request_id -> bids
        self.request_history: List[str] = []  # Completed request IDs
    
    def post_request(self, requester_id: str, title: str, description: str,
                    required_capabilities: List[str], budget: Dict[str, Any],
                    deadline: Optional[str] = None) -> TaskRequest:
        """Post a new task request to the marketplace"""
        
        request = TaskRequest(
            request_id=f"req_{uuid.uuid4().hex[:12]}",
            requester_id=requester_id,
            title=title,
            description=description,
            required_capabilities=required_capabilities,
            budget=budget,
            deadline=deadline
        )
        
        self.requests[request.request_id] = request
        
        logger.info(f"Posted request: {request.request_id} - {title}")
        return request
    
    def place_bid(self, request_id: str, bidder_id: str, amount: float,
                 timeline: int, proposal: str = "", currency: str = "USD") -> Optional[Bid]:
        """Place a bid on a task request"""
        
        if request_id not in self.requests:
            logger.warning(f"Request not found: {request_id}")
            return None
        
        request = self.requests[request_id]
        if request.status != "open":
            logger.warning(f"Request not open for bidding: {request_id}")
            return None
        
        # Validate bid
        if amount > request.budget.get("max", float('inf')):
            logger.warning(f"Bid exceeds maximum budget")
            return None
        
        bid = Bid(
            bid_id=f"bid_{uuid.uuid4().hex[:12]}",
            request_id=request_id,
            bidder_id=bidder_id,
            amount=amount,
            currency=currency,
            proposed_timeline=timeline,
            proposal=proposal
        )
        
        self.bids[request_id].append(bid)
        
        logger.info(f"Placed bid {bid.bid_id} on request {request_id}")
        return bid
    
    def get_bids(self, request_id: str) -> List[Bid]:
        """Get all bids for a request"""
        return self.bids.get(request_id, [])
    
    def accept_bid(self, request_id: str, bid_id: str) -> bool:
        """Accept a bid and assign the task"""
        
        if request_id not in self.requests:
            return False
        
        request = self.requests[request_id]
        bids = self.bids.get(request_id, [])
        
        bid = None
        for b in bids:
            if b.bid_id == bid_id:
                bid = b
                break
        
        if not bid:
            return False
        
        # Update request
        request.status = "assigned"
        request.assigned_to = bid.bidder_id
        
        # Update bid
        bid.status = "accepted"
        
        # Reject other bids
        for b in bids:
            if b.bid_id != bid_id:
                b.status = "rejected"
        
        logger.info(f"Accepted bid {bid_id} for request {request_id}")
        return True
    
    def close_bidding(self, request_id: str) -> bool:
        """Close bidding on a request without accepting"""
        if request_id not in self.requests:
            return False
        
        self.requests[request_id].status = "bidding_closed"
        
        # Withdraw all pending bids
        for bid in self.bids.get(request_id, []):
            if bid.status == "active":
                bid.status = "withdrawn"
        
        return True
    
    def cancel_request(self, request_id: str) -> bool:
        """Cancel a request"""
        if request_id not in self.requests:
            return False
        
        request = self.requests[request_id]
        request.status = "cancelled"
        
        # Withdraw all bids
        for bid in self.bids.get(request_id, []):
            bid.status = "withdrawn"
        
        logger.info(f"Cancelled request: {request_id}")
        return True
    
    def get_open_requests(self, capabilities: List[str] = None) -> List[TaskRequest]:
        """Get open requests, optionally filtered by capabilities"""
        open_reqs = [r for r in self.requests.values() if r.status == "open"]
        
        if capabilities:
            filtered = []
            for req in open_reqs:
                if any(cap in req.required_capabilities for cap in capabilities):
                    filtered.append(req)
            open_reqs = filtered
        
        return open_reqs
    
    def recommend_bids(self, request_id: str, 
                      criteria: str = "best_value") -> List[Bid]:
        """
        Recommend bids based on criteria.
        Criteria: lowest_price, fastest, best_value, highest_reputation
        """
        if request_id not in self.requests:
            return []
        
        bids = self.bids.get(request_id, [])
        active_bids = [b for b in bids if b.status == "active"]
        
        if criteria == "lowest_price":
            active_bids.sort(key=lambda x: x.amount)
        elif criteria == "fastest":
            active_bids.sort(key=lambda x: x.proposed_timeline)
        elif criteria == "highest_reputation":
            # Get agent reputations
            active_bids.sort(
                key=lambda x: self.registry.get_listing(x.bidder_id).reputation_score 
                if self.registry.get_listing(x.bidder_id) else 0,
                reverse=True
            )
        elif criteria == "best_value":
            # Combine price, timeline, and reputation
            def value_score(bid):
                listing = self.registry.get_listing(bid.bidder_id)
                rep = listing.reputation_score if listing else 0.5
                # Lower price and timeline = better, higher rep = better
                price_score = 1.0 / (bid.amount + 1)
                time_score = 1.0 / (bid.proposed_timeline + 1)
                return rep * 0.4 + price_score * 0.3 + time_score * 0.3
            
            active_bids.sort(key=value_score, reverse=True)
        
        return active_bids


class CostEstimator:
    """
    Estimates costs for tasks based on historical data,
    complexity analysis, and market rates.
    """
    
    def __init__(self, agent_registry: AgentRegistry):
        self.registry = agent_registry
        self.historical_data: List[Dict] = []  # Completed tasks with costs
        self.complexity_weights = {
            "simple": 1.0,
            "medium": 2.0,
            "complex": 4.0,
            "expert": 8.0
        }
    
    def record_completion(self, task_data: Dict):
        """Record a completed task for future estimates"""
        self.historical_data.append({
            "timestamp": datetime.utcnow().isoformat(),
            **task_data
        })
        
        # Keep only last 1000 records
        if len(self.historical_data) > 1000:
            self.historical_data = self.historical_data[-1000:]
    
    def estimate_cost(self, capability: str, 
                     complexity: str = "medium",
                     estimated_hours: float = None,
                     required_quality: str = "standard") -> Dict:
        """
        Estimate cost for a task.
        """
        # Get market rate for capability
        agents = self.registry.get_by_capability(capability, limit=20)
        
        if not agents:
            return {"error": "No agents found with this capability"}
        
        # Calculate average hourly rate
        avg_rate = sum(a.hourly_rate for a in agents) / len(agents)
        min_rate = min(a.hourly_rate for a in agents)
        max_rate = max(a.hourly_rate for a in agents)
        
        # Estimate hours if not provided
        if estimated_hours is None:
            # Use historical average
            historical = [h for h in self.historical_data 
                         if h.get("capability") == capability]
            if historical:
                estimated_hours = sum(h.get("hours", 1) for h in historical) / len(historical)
            else:
                estimated_hours = 2.0  # Default
        
        # Apply complexity multiplier
        complexity_mult = self.complexity_weights.get(complexity, 2.0)
        
        # Apply quality multiplier
        quality_mult = {
            "basic": 0.7,
            "standard": 1.0,
            "premium": 1.5,
            "expert": 2.5
        }.get(required_quality, 1.0)
        
        # Calculate estimates
        base_cost = avg_rate * estimated_hours * complexity_mult * quality_mult
        min_cost = min_rate * estimated_hours * complexity_mult * 0.8
        max_cost = max_rate * estimated_hours * complexity_mult * 1.2
        
        # Get historical data for confidence
        similar_tasks = [h for h in self.historical_data 
                        if h.get("capability") == complexity]
        confidence = min(0.95, 0.5 + (len(similar_tasks) * 0.05))
        
        return {
            "estimated_cost": round(base_cost, 2),
            "cost_range": {
                "min": round(min_cost, 2),
                "max": round(max_cost, 2)
            },
            "currency": "USD",
            "estimated_hours": round(estimated_hours * complexity_mult, 1),
            "hourly_rate_range": {
                "min": round(min_rate, 2),
                "avg": round(avg_rate, 2),
                "max": round(max_rate, 2)
            },
            "confidence": round(confidence, 2),
            "factors": {
                "complexity": complexity,
                "complexity_multiplier": complexity_mult,
                "quality_tier": required_quality,
                "quality_multiplier": quality_mult,
                "similar_historical_tasks": len(similar_tasks)
            }
        }
    
    def get_market_summary(self, capability: str = None) -> Dict:
        """Get market summary for a capability or overall"""
        if capability:
            agents = self.registry.get_by_capability(capability, limit=100)
            historical = [h for h in self.historical_data 
                         if h.get("capability") == capability]
        else:
            agents = list(self.registry.listings.values())
            historical = self.historical_data
        
        if not agents:
            return {"error": "No data available"}
        
        rates = [a.hourly_rate for a in agents]
        reputations = [a.reputation_score for a in agents]
        
        return {
            "total_agents": len(agents),
            "avg_hourly_rate": round(sum(rates) / len(rates), 2),
            "rate_range": {
                "min": round(min(rates), 2),
                "max": round(max(rates), 2),
                "median": round(sorted(rates)[len(rates)//2], 2)
            },
            "avg_reputation": round(sum(reputations) / len(reputations), 2),
            "completed_tasks_sample": len(historical),
            "market_health": "active" if len(agents) > 5 else "limited"
        }


class TransactionHistory:
    """
    Records and queries transaction history.
    """
    
    def __init__(self):
        self.transactions: Dict[str, Transaction] = {}
        self.agent_transactions: Dict[str, List[str]] = defaultdict(list)  # agent_id -> tx_ids
        self.task_transactions: Dict[str, str] = {}  # task_id -> tx_id
    
    def record(self, transaction: Transaction):
        """Record a transaction"""
        self.transactions[transaction.transaction_id] = transaction
        
        # Index by agents
        self.agent_transactions[transaction.requester_id].append(transaction.transaction_id)
        self.agent_transactions[transaction.worker_id].append(transaction.transaction_id)
        
        # Index by task
        self.task_transactions[transaction.task_id] = transaction.transaction_id
        
        logger.info(f"Recorded transaction: {transaction.transaction_id}")
    
    def get_transaction(self, tx_id: str) -> Optional[Transaction]:
        """Get a specific transaction"""
        return self.transactions.get(tx_id)
    
    def get_agent_history(self, agent_id: str, 
                         limit: int = 50) -> List[Transaction]:
        """Get transaction history for an agent"""
        tx_ids = self.agent_transactions.get(agent_id, [])
        txs = [self.transactions[tid] for tid in tx_ids if tid in self.transactions]
        
        # Sort by date (newest first)
        txs.sort(key=lambda x: x.created_at, reverse=True)
        
        return txs[:limit]
    
    def get_agent_stats(self, agent_id: str) -> Dict:
        """Get statistics for an agent"""
        txs = self.get_agent_history(agent_id, limit=1000)
        
        if not txs:
            return {
                "agent_id": agent_id,
                "total_transactions": 0,
                "total_volume": 0.0,
                "as_requester": 0,
                "as_worker": 0
            }
        
        as_requester = [t for t in txs if t.requester_id == agent_id]
        as_worker = [t for t in txs if t.worker_id == agent_id]
        
        completed_as_worker = [t for t in as_worker if t.status == "completed"]
        
        return {
            "agent_id": agent_id,
            "total_transactions": len(txs),
            "total_volume": sum(t.amount for t in txs),
            "as_requester": len(as_requester),
            "as_worker": len(as_worker),
            "completed_tasks": len(completed_as_worker),
            "total_earned": sum(t.amount for t in completed_as_worker),
            "total_spent": sum(t.amount for t in as_requester),
            "disputed": len([t for t in txs if t.status == "disputed"])
        }
    
    def get_market_volume(self, days: int = 30) -> Dict:
        """Get market volume statistics"""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        recent = [t for t in self.transactions.values() 
                 if datetime.fromisoformat(t.created_at) > cutoff]
        
        completed = [t for t in recent if t.status == "completed"]
        
        return {
            "period_days": days,
            "total_transactions": len(recent),
            "completed_transactions": len(completed),
            "total_volume": sum(t.amount for t in completed),
            "average_transaction": sum(t.amount for t in completed) / len(completed) if completed else 0,
            "disputed": len([t for t in recent if t.status == "disputed"])
        }
    
    def search(self, 
              agent_id: str = None,
              status: str = None,
              min_amount: float = None,
              max_amount: float = None,
              start_date: str = None,
              end_date: str = None,
              limit: int = 50) -> List[Transaction]:
        """Search transactions with filters"""
        results = list(self.transactions.values())
        
        if agent_id:
            results = [t for t in results 
                      if t.requester_id == agent_id or t.worker_id == agent_id]
        
        if status:
            results = [t for t in results if t.status == status]
        
        if min_amount is not None:
            results = [t for t in results if t.amount >= min_amount]
        
        if max_amount is not None:
            results = [t for t in results if t.amount <= max_amount]
        
        if start_date:
            results = [t for t in results if t.created_at >= start_date]
        
        if end_date:
            results = [t for t in results if t.created_at <= end_date]
        
        # Sort by date
        results.sort(key=lambda x: x.created_at, reverse=True)
        
        return results[:limit]


class Marketplace:
    """
    Main marketplace interface combining all components.
    """
    
    def __init__(self, escrow_manager=None):
        self.registry = AgentRegistry()
        self.bidding = BiddingSystem(self.registry, escrow_manager)
        self.estimator = CostEstimator(self.registry)
        self.history = TransactionHistory()
        self.escrow = escrow_manager
    
    def get_stats(self) -> Dict:
        """Get comprehensive marketplace statistics"""
        return {
            "registry": self.registry.get_stats(),
            "market_volume": self.history.get_market_volume(days=30),
            "open_requests": len(self.bidding.get_open_requests())
        }


__all__ = [
    "AgentListing",
    "TaskRequest", 
    "Bid",
    "Transaction",
    "AgentRegistry",
    "BiddingSystem",
    "CostEstimator",
    "TransactionHistory",
    "Marketplace"
]
