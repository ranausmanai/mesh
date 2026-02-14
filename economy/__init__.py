"""
Economic Layer for Mesh
Provides payments, escrow, reputation system, and dynamic pricing
"""
import asyncio
import hashlib
import logging
import secrets
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mesh.economy")


@dataclass
class Payment:
    """A payment between agents"""
    payment_id: str
    from_agent: str
    to_agent: str
    amount: float
    currency: str
    status: str = "pending"  # pending, completed, failed, refunded
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "payment_id": self.payment_id,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "amount": self.amount,
            "currency": self.currency,
            "status": self.status,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "metadata": self.metadata
        }


@dataclass
class Escrow:
    """Escrow for secure transactions"""
    escrow_id: str
    from_agent: str
    to_agent: str
    amount: float
    currency: str
    task_id: Optional[str] = None
    status: str = "created"  # created, funded, locked, released, disputed, refunded
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    funded_at: Optional[str] = None
    locked_at: Optional[str] = None
    released_at: Optional[str] = None
    release_conditions: Dict[str, Any] = field(default_factory=dict)
    dispute_resolution: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "escrow_id": self.escrow_id,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "amount": self.amount,
            "currency": self.currency,
            "task_id": self.task_id,
            "status": self.status,
            "created_at": self.created_at,
            "funded_at": self.funded_at,
            "locked_at": self.locked_at,
            "released_at": self.released_at,
            "release_conditions": self.release_conditions,
            "dispute_resolution": self.dispute_resolution
        }


@dataclass
class Stake:
    """Staked collateral for agent reputation"""
    stake_id: str
    agent_id: str
    amount: float
    currency: str
    status: str = "active"  # active, slashed, withdrawn
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    purpose: str = "reputation"  # reputation, task_guarantee, dispute_resolution
    
    def to_dict(self) -> Dict:
        return {
            "stake_id": self.stake_id,
            "agent_id": self.agent_id,
            "amount": self.amount,
            "currency": self.currency,
            "status": self.status,
            "created_at": self.created_at,
            "purpose": self.purpose
        }


class Wallet:
    """Agent wallet for managing balances"""
    
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.balances: Dict[str, float] = defaultdict(float)  # currency -> amount
        self.transactions: List[Dict] = []
        self.locked_in_escrow: Dict[str, float] = defaultdict(float)  # currency -> amount locked
    
    def deposit(self, currency: str, amount: float, source: str = ""):
        """Deposit funds into wallet"""
        self.balances[currency] += amount
        self.transactions.append({
            "type": "deposit",
            "currency": currency,
            "amount": amount,
            "source": source,
            "timestamp": datetime.utcnow().isoformat()
        })
        logger.info(f"Wallet {self.agent_id}: deposited {amount} {currency}")
    
    def withdraw(self, currency: str, amount: float, destination: str = "") -> bool:
        """Withdraw funds from wallet"""
        available = self.balances[currency] - self.locked_in_escrow[currency]
        if available < amount:
            logger.warning(f"Wallet {self.agent_id}: insufficient funds")
            return False
        
        self.balances[currency] -= amount
        self.transactions.append({
            "type": "withdraw",
            "currency": currency,
            "amount": amount,
            "destination": destination,
            "timestamp": datetime.utcnow().isoformat()
        })
        return True
    
    def lock_for_escrow(self, currency: str, amount: float) -> bool:
        """Lock funds for escrow"""
        available = self.balances[currency] - self.locked_in_escrow[currency]
        if available < amount:
            return False
        self.locked_in_escrow[currency] += amount
        return True
    
    def unlock_from_escrow(self, currency: str, amount: float):
        """Unlock funds from escrow"""
        self.locked_in_escrow[currency] = max(0, self.locked_in_escrow[currency] - amount)
    
    def get_balance(self, currency: str) -> float:
        """Get available balance"""
        return self.balances[currency] - self.locked_in_escrow[currency]
    
    def get_total_balance(self, currency: str) -> float:
        """Get total balance including locked"""
        return self.balances[currency]


class PaymentProcessor:
    """Processes payments between agents"""
    
    def __init__(self):
        self.wallets: Dict[str, Wallet] = {}  # agent_id -> Wallet
        self.payments: Dict[str, Payment] = {}
        self.payment_handlers: Dict[str, Callable] = {}  # currency -> handler
        
        # Register mock handlers
        self.register_currency("USD", self._mock_usd_handler)
        self.register_currency("MESH", self._mock_crypto_handler)
        self.register_currency("ETH", self._mock_crypto_handler)
    
    def register_currency(self, currency: str, handler: Callable):
        """Register a payment handler for a currency"""
        self.payment_handlers[currency] = handler
    
    def get_wallet(self, agent_id: str) -> Wallet:
        """Get or create wallet for agent"""
        if agent_id not in self.wallets:
            self.wallets[agent_id] = Wallet(agent_id)
        return self.wallets[agent_id]
    
    def create_payment(self, from_agent: str, to_agent: str, 
                      amount: float, currency: str = "USD",
                      metadata: Dict = None) -> Optional[Payment]:
        """Create a new payment"""
        
        wallet = self.get_wallet(from_agent)
        if wallet.get_balance(currency) < amount:
            logger.warning(f"Insufficient funds for payment from {from_agent}")
            return None
        
        payment = Payment(
            payment_id=f"pay_{secrets.token_hex(8)}",
            from_agent=from_agent,
            to_agent=to_agent,
            amount=amount,
            currency=currency,
            metadata=metadata or {}
        )
        
        self.payments[payment.payment_id] = payment
        return payment
    
    def execute_payment(self, payment_id: str) -> bool:
        """Execute a pending payment"""
        if payment_id not in self.payments:
            return False
        
        payment = self.payments[payment_id]
        if payment.status != "pending":
            return False
        
        from_wallet = self.get_wallet(payment.from_agent)
        to_wallet = self.get_wallet(payment.to_agent)
        
        # Check handler
        handler = self.payment_handlers.get(payment.currency)
        if not handler:
            logger.error(f"No handler for currency {payment.currency}")
            return False
        
        # Process through handler
        success = handler(payment)
        if success:
            from_wallet.balances[payment.currency] -= payment.amount
            to_wallet.balances[payment.currency] += payment.amount
            
            payment.status = "completed"
            payment.completed_at = datetime.utcnow().isoformat()
            
            logger.info(f"Payment {payment_id}: {payment.amount} {payment.currency} "
                       f"from {payment.from_agent} to {payment.to_agent}")
            return True
        else:
            payment.status = "failed"
            return False
    
    def _mock_usd_handler(self, payment: Payment) -> bool:
        """Mock USD payment handler"""
        # In production, integrate with Stripe, bank APIs, etc.
        logger.debug(f"Mock USD payment: {payment.amount} USD")
        return True
    
    def _mock_crypto_handler(self, payment: Payment) -> bool:
        """Mock crypto payment handler"""
        # In production, integrate with blockchain
        logger.debug(f"Mock crypto payment: {payment.amount} {payment.currency}")
        return True
    
    def get_transaction_history(self, agent_id: str) -> List[Dict]:
        """Get transaction history for an agent"""
        wallet = self.wallets.get(agent_id)
        if wallet:
            return wallet.transactions
        return []


class EscrowManager:
    """Manages escrow for secure transactions"""
    
    def __init__(self, payment_processor: PaymentProcessor):
        self.payment_processor = payment_processor
        self.escrows: Dict[str, Escrow] = {}
    
    def create_escrow(self, from_agent: str, to_agent: str,
                     amount: float, currency: str = "USD",
                     task_id: str = None,
                     conditions: Dict = None) -> Optional[Escrow]:
        """Create a new escrow transaction"""
        
        wallet = self.payment_processor.get_wallet(from_agent)
        
        escrow = Escrow(
            escrow_id=f"esc_{secrets.token_hex(8)}",
            from_agent=from_agent,
            to_agent=to_agent,
            amount=amount,
            currency=currency,
            task_id=task_id,
            release_conditions=conditions or {"on_task_completion": True}
        )
        
        self.escrows[escrow.escrow_id] = escrow
        logger.info(f"Created escrow {escrow.escrow_id} for {amount} {currency}")
        return escrow
    
    def fund_escrow(self, escrow_id: str) -> bool:
        """Fund an escrow with locked funds"""
        if escrow_id not in self.escrows:
            return False
        
        escrow = self.escrows[escrow_id]
        if escrow.status != "created":
            return False
        
        wallet = self.payment_processor.get_wallet(escrow.from_agent)
        
        if not wallet.lock_for_escrow(escrow.currency, escrow.amount):
            logger.warning(f"Insufficient funds to fund escrow {escrow_id}")
            return False
        
        escrow.status = "funded"
        escrow.funded_at = datetime.utcnow().isoformat()
        
        logger.info(f"Funded escrow {escrow_id}")
        return True
    
    def release_escrow(self, escrow_id: str, released_by: str = None) -> bool:
        """Release escrow to recipient"""
        if escrow_id not in self.escrows:
            return False
        
        escrow = self.escrows[escrow_id]
        if escrow.status not in ["funded", "locked"]:
            return False
        
        # Create and execute payment
        payment = self.payment_processor.create_payment(
            escrow.from_agent,
            escrow.to_agent,
            escrow.amount,
            escrow.currency,
            {"escrow_id": escrow_id, "released_by": released_by}
        )
        
        if payment and self.payment_processor.execute_payment(payment.payment_id):
            # Unlock from escrow
            wallet = self.payment_processor.get_wallet(escrow.from_agent)
            wallet.unlock_from_escrow(escrow.currency, escrow.amount)
            
            escrow.status = "released"
            escrow.released_at = datetime.utcnow().isoformat()
            
            logger.info(f"Released escrow {escrow_id} to {escrow.to_agent}")
            return True
        
        return False
    
    def dispute_escrow(self, escrow_id: str, reason: str) -> bool:
        """Mark escrow as disputed"""
        if escrow_id not in self.escrows:
            return False
        
        escrow = self.escrows[escrow_id]
        if escrow.status not in ["funded", "locked"]:
            return False
        
        escrow.status = "disputed"
        escrow.dispute_resolution = reason
        
        logger.warning(f"Escrow {escrow_id} disputed: {reason}")
        return True
    
    def refund_escrow(self, escrow_id: str) -> bool:
        """Refund escrow to sender"""
        if escrow_id not in self.escrows:
            return False
        
        escrow = self.escrows[escrow_id]
        if escrow.status not in ["funded", "locked", "disputed"]:
            return False
        
        # Unlock funds
        wallet = self.payment_processor.get_wallet(escrow.from_agent)
        wallet.unlock_from_escrow(escrow.currency, escrow.amount)
        
        escrow.status = "refunded"
        
        logger.info(f"Refunded escrow {escrow_id} to {escrow.from_agent}")
        return True
    
    def get_escrow(self, escrow_id: str) -> Optional[Escrow]:
        """Get escrow by ID"""
        return self.escrows.get(escrow_id)


class ReputationEngine:
    """
    Reputation system with weighted ratings and Sybil resistance.
    Ratings from high-reputation agents count more.
    """
    
    def __init__(self):
        self.ratings: Dict[str, List[Dict]] = defaultdict(list)  # agent_id -> ratings
        self.global_scores: Dict[str, float] = {}  # agent_id -> score
        self.rating_weights: Dict[str, float] = {}  # rater_id -> weight
        self.task_completions: Dict[str, Dict] = {}  # task_id -> completion info
    
    def record_task_completion(self, task_id: str, worker_id: str, 
                               requester_id: str, success: bool):
        """Record that a task was completed (for verified ratings)"""
        self.task_completions[task_id] = {
            "worker_id": worker_id,
            "requester_id": requester_id,
            "success": success,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def add_rating(self, from_agent: str, to_agent: str, task_id: str,
                  score: float, review: str = "") -> bool:
        """
        Add a rating from one agent to another.
        Score is 1.0 to 5.0.
        """
        # Verify that these agents actually worked together
        task = self.task_completions.get(task_id)
        verified = False
        if task:
            if (task["requester_id"] == from_agent and task["worker_id"] == to_agent) or \
               (task["requester_id"] == to_agent and task["worker_id"] == from_agent):
                verified = True
        
        rating = {
            "from_agent": from_agent,
            "to_agent": to_agent,
            "task_id": task_id,
            "score": max(1.0, min(5.0, score)),
            "review": review,
            "verified": verified,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        self.ratings[to_agent].append(rating)
        
        # Recalculate scores
        self._recalculate_scores()
        
        logger.info(f"Rating added: {from_agent} rated {to_agent} {score}/5 "
                   f"({'verified' if verified else 'unverified'})")
        return True
    
    def _recalculate_scores(self):
        """Recalculate all reputation scores"""
        for agent_id, ratings in self.ratings.items():
            if not ratings:
                self.global_scores[agent_id] = 0.0
                continue
            
            total_weight = 0.0
            weighted_sum = 0.0
            
            for rating in ratings:
                # Get rater's weight (their reputation)
                rater_weight = self.rating_weights.get(
                    rating["from_agent"], 
                    self.global_scores.get(rating["from_agent"], 0.5)
                )
                
                # Verified ratings get 2x weight
                weight = rater_weight * (2.0 if rating["verified"] else 1.0)
                
                # Time decay: older ratings count less
                age_days = (datetime.utcnow() - datetime.fromisoformat(rating["timestamp"])).days
                decay = max(0.5, 1.0 - (age_days / 365))  # Decay over 1 year
                weight *= decay
                
                weighted_sum += rating["score"] * weight
                total_weight += weight
            
            if total_weight > 0:
                # Normalize to 0-1 scale
                self.global_scores[agent_id] = (weighted_sum / total_weight) / 5.0
                self.rating_weights[agent_id] = self.global_scores[agent_id]
            else:
                self.global_scores[agent_id] = 0.0
    
    def get_reputation(self, agent_id: str) -> Dict:
        """Get full reputation info for an agent"""
        ratings = self.ratings.get(agent_id, [])
        
        verified_count = sum(1 for r in ratings if r["verified"])
        unverified_count = len(ratings) - verified_count
        
        return {
            "agent_id": agent_id,
            "score": self.global_scores.get(agent_id, 0.0),
            "normalized_score": self.global_scores.get(agent_id, 0.0) * 5,  # 0-5 scale
            "total_ratings": len(ratings),
            "verified_ratings": verified_count,
            "unverified_ratings": unverified_count,
            "recent_reviews": [r for r in sorted(ratings, 
                                                   key=lambda x: x["timestamp"], 
                                                   reverse=True)[:5]]
        }
    
    def get_ratings_for_agent(self, agent_id: str) -> List[Dict]:
        """Get all ratings for an agent"""
        return self.ratings.get(agent_id, [])


class PricingEngine:
    """
    Dynamic pricing based on supply/demand, agent reputation,
    and market conditions.
    """
    
    def __init__(self, reputation_engine: ReputationEngine):
        self.reputation = reputation_engine
        self.market_rates: Dict[str, Dict] = {}  # capability -> {avg_price, demand}
        self.agent_rates: Dict[str, Dict[str, float]] = {}  # agent -> {capability: rate}
        self.demand_history: Dict[str, List] = defaultdict(list)  # capability -> history
    
    def set_base_rate(self, agent_id: str, capability: str, 
                     rate: float, currency: str = "USD"):
        """Set an agent's base rate for a capability"""
        if agent_id not in self.agent_rates:
            self.agent_rates[agent_id] = {}
        
        self.agent_rates[agent_id][capability] = rate
        
        # Update market rate
        if capability not in self.market_rates:
            self.market_rates[capability] = {"avg_price": rate, "demand": 0.5}
        else:
            # Recalculate average
            all_rates = [r[capability] for r in self.agent_rates.values() 
                        if capability in r]
            self.market_rates[capability]["avg_price"] = sum(all_rates) / len(all_rates)
    
    def record_demand(self, capability: str, quantity: int = 1):
        """Record demand for a capability"""
        now = datetime.utcnow()
        self.demand_history[capability].append({
            "timestamp": now.isoformat(),
            "quantity": quantity
        })
        
        # Clean old history (> 24 hours)
        cutoff = now - timedelta(hours=24)
        self.demand_history[capability] = [
            h for h in self.demand_history[capability]
            if datetime.fromisoformat(h["timestamp"]) > cutoff
        ]
        
        # Update demand ratio
        if capability in self.market_rates:
            recent_demand = sum(h["quantity"] for h in self.demand_history[capability])
            # Normalize demand to 0-1 scale (assuming max 100 requests/day)
            self.market_rates[capability]["demand"] = min(1.0, recent_demand / 100)
    
    def estimate_cost(self, agent_id: str, capability: str, 
                     complexity: float = 1.0) -> Dict:
        """
        Estimate cost for a task considering reputation premium,
        market demand, and complexity.
        """
        base_rate = self.agent_rates.get(agent_id, {}).get(capability, 10.0)
        
        # Reputation multiplier (higher rep = can charge more)
        rep = self.reputation.get_reputation(agent_id)
        reputation_mult = 0.8 + (rep["score"] * 0.4)  # 0.8x to 1.2x
        
        # Demand multiplier (high demand = higher prices)
        market = self.market_rates.get(capability, {"demand": 0.5})
        demand_mult = 0.8 + (market["demand"] * 0.4)  # 0.8x to 1.2x
        
        # Calculate final price
        estimated_price = base_rate * reputation_mult * demand_mult * complexity
        
        return {
            "base_rate": base_rate,
            "reputation_multiplier": reputation_mult,
            "demand_multiplier": demand_mult,
            "complexity_factor": complexity,
            "estimated_price": round(estimated_price, 2),
            "currency": "USD",
            "explanation": {
                "reputation_premium": "High" if reputation_mult > 1.1 else "Normal" if reputation_mult > 0.9 else "Discount",
                "market_demand": "High" if demand_mult > 1.1 else "Normal" if demand_mult > 0.9 else "Low"
            }
        }
    
    def get_market_rate(self, capability: str) -> Optional[Dict]:
        """Get market rate info for a capability"""
        return self.market_rates.get(capability)
    
    def get_price_recommendation(self, capability: str, 
                                 min_reputation: float = 0.0) -> Dict:
        """Get price recommendation for hiring"""
        market = self.market_rates.get(capability)
        if not market:
            return {"error": "No market data available"}
        
        # Find agents available at different price points
        agents = []
        for agent_id, rates in self.agent_rates.items():
            if capability in rates:
                rep = self.reputation.get_reputation(agent_id)
                if rep["score"] >= min_reputation:
                    agents.append({
                        "agent_id": agent_id,
                        "rate": rates[capability],
                        "reputation": rep["score"]
                    })
        
        agents.sort(key=lambda x: x["rate"])
        
        return {
            "capability": capability,
            "market_average": market["avg_price"],
            "demand_level": market["demand"],
            "budget_options": {
                "budget": agents[0]["rate"] if agents else None,
                "standard": market["avg_price"],
                "premium": agents[-1]["rate"] if agents else None
            },
            "recommended_agents": agents[:5]
        }


class StakingManager:
    """Manages staking for reputation and dispute resolution"""
    
    def __init__(self, payment_processor: PaymentProcessor):
        self.payment_processor = payment_processor
        self.stakes: Dict[str, Stake] = {}
    
    def create_stake(self, agent_id: str, amount: float, 
                    currency: str = "USD", purpose: str = "reputation") -> Optional[Stake]:
        """Create a new stake"""
        
        wallet = self.payment_processor.get_wallet(agent_id)
        if wallet.get_balance(currency) < amount:
            logger.warning(f"Insufficient funds for stake from {agent_id}")
            return None
        
        # Lock the funds
        if not wallet.lock_for_escrow(currency, amount):
            return None
        
        stake = Stake(
            stake_id=f"stake_{secrets.token_hex(8)}",
            agent_id=agent_id,
            amount=amount,
            currency=currency,
            purpose=purpose
        )
        
        self.stakes[stake.stake_id] = stake
        
        logger.info(f"Created {purpose} stake {stake.stake_id} for {amount} {currency}")
        return stake
    
    def slash_stake(self, stake_id: str, reason: str) -> bool:
        """Slash a stake as punishment for bad behavior"""
        if stake_id not in self.stakes:
            return False
        
        stake = self.stakes[stake_id]
        if stake.status != "active":
            return False
        
        # Unlock and burn (in production, send to treasury or redistribute)
        wallet = self.payment_processor.get_wallet(stake.agent_id)
        wallet.unlock_from_escrow(stake.currency, stake.amount)
        wallet.balances[stake.currency] -= stake.amount  # "Burn" the slashed amount
        
        stake.status = "slashed"
        
        logger.warning(f"Slashed stake {stake_id}: {reason}")
        return True
    
    def withdraw_stake(self, stake_id: str) -> bool:
        """Withdraw a stake"""
        if stake_id not in self.stakes:
            return False
        
        stake = self.stakes[stake_id]
        if stake.status != "active":
            return False
        
        wallet = self.payment_processor.get_wallet(stake.agent_id)
        wallet.unlock_from_escrow(stake.currency, stake.amount)
        
        stake.status = "withdrawn"
        
        logger.info(f"Withdrew stake {stake_id}")
        return True
    
    def get_total_staked(self, agent_id: str) -> float:
        """Get total amount staked by an agent"""
        total = 0.0
        for stake in self.stakes.values():
            if stake.agent_id == agent_id and stake.status == "active":
                total += stake.amount
        return total
