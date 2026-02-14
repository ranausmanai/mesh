"""
Trust & Identity Layer for Mesh
Provides cryptographic identity, certificates, and message verification
"""
import hashlib
import json
import secrets
import logging
from dataclasses import dataclass, field
from typing import Dict, Optional, List, Any, Tuple
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mesh.trust")


@dataclass
class AgentCertificate:
    """Cryptographic certificate for agent identity"""
    agent_id: str
    public_key: str  # Hex-encoded public key
    issued_at: str
    expires_at: str
    issuer: str  # "self" for self-signed, or agent_id of CA
    capabilities: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    signature: Optional[str] = None  # Signature of certificate data
    
    def to_dict(self) -> Dict:
        return {
            "agent_id": self.agent_id,
            "public_key": self.public_key,
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
            "issuer": self.issuer,
            "capabilities": self.capabilities,
            "metadata": self.metadata,
            "signature": self.signature
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "AgentCertificate":
        return cls(**data)
    
    def get_data_for_signing(self) -> str:
        """Get the canonical data that should be signed"""
        data = {
            "agent_id": self.agent_id,
            "public_key": self.public_key,
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
            "issuer": self.issuer,
            "capabilities": sorted(self.capabilities),
            "metadata": self.metadata
        }
        return json.dumps(data, sort_keys=True)
    
    def hash(self) -> str:
        """Get hash of certificate for quick lookup"""
        return hashlib.sha256(self.get_data_for_signing().encode()).hexdigest()[:32]
    
    def is_expired(self) -> bool:
        """Check if certificate is expired"""
        try:
            expires = datetime.fromisoformat(self.expires_at)
            return datetime.utcnow() > expires
        except:
            return True
    
    def is_valid(self) -> Tuple[bool, str]:
        """Check certificate validity"""
        if self.is_expired():
            return False, "Certificate expired"
        if not self.signature:
            return False, "Certificate not signed"
        if not self.public_key:
            return False, "Missing public key"
        return True, "Valid"


@dataclass
class CapabilityProof:
    """Proof that an agent has a verified capability"""
    proof_id: str
    agent_id: str
    capability: str
    issued_by: str  # Agent ID of verifier
    issued_at: str
    expires_at: Optional[str] = None
    evidence: Dict[str, Any] = field(default_factory=dict)
    signature: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "proof_id": self.proof_id,
            "agent_id": self.agent_id,
            "capability": self.capability,
            "issued_by": self.issued_by,
            "issued_at": self.issued_at,
            "expires_at": self.expires_at,
            "evidence": self.evidence,
            "signature": self.signature
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "CapabilityProof":
        return cls(**data)
    
    def is_valid(self) -> Tuple[bool, str]:
        """Check proof validity"""
        if not self.signature:
            return False, "Proof not signed"
        if self.expires_at:
            try:
                expires = datetime.fromisoformat(self.expires_at)
                if datetime.utcnow() > expires:
                    return False, "Proof expired"
            except:
                return False, "Invalid expiration date"
        return True, "Valid"


class MockCryptoProvider:
    """
    Mock cryptographic provider for testing/demo.
    In production, replace with actual crypto library.
    """
    
    def __init__(self):
        self._keys: Dict[str, Tuple[str, str]] = {}  # agent_id -> (private_key, public_key)
    
    def generate_keypair(self, agent_id: str) -> Tuple[str, str]:
        """Generate a new keypair for an agent"""
        # Mock: use deterministic "keys" based on agent_id for testing
        private_seed = f"private_{agent_id}_{secrets.token_hex(16)}"
        public_key = hashlib.sha256(private_seed.encode()).hexdigest()
        private_key = private_seed
        
        self._keys[agent_id] = (private_key, public_key)
        return private_key, public_key
    
    def get_keypair(self, agent_id: str) -> Optional[Tuple[str, str]]:
        """Get existing keypair"""
        return self._keys.get(agent_id)
    
    def sign(self, agent_id: str, data: str) -> Optional[str]:
        """Sign data with agent's private key"""
        keys = self._keys.get(agent_id)
        if not keys:
            return None
        private_key, _ = keys
        # Mock signature: hash of data + private key
        signature = hashlib.sha256(f"{data}{private_key}".encode()).hexdigest()
        return signature
    
    def verify(self, agent_id: str, data: str, signature: str) -> bool:
        """Verify signature with agent's public key"""
        keys = self._keys.get(agent_id)
        if not keys:
            # Try to verify using stored certificate
            return False
        _, public_key = keys
        # Mock verification
        expected = hashlib.sha256(f"{data}{keys[0]}".encode()).hexdigest()
        return signature == expected
    
    def verify_with_key(self, public_key: str, data: str, signature: str) -> bool:
        """Verify signature using a specific public key"""
        # Mock: In production, use proper crypto
        # For demo, we check if the signature format looks valid
        return len(signature) == 64 and all(c in '0123456789abcdef' for c in signature)


class CertificateAuthority:
    """
    Certificate Authority for issuing and verifying agent certificates.
    Can be centralized (root CA) or decentralized (web of trust).
    """
    
    def __init__(self, ca_id: str, crypto_provider: MockCryptoProvider):
        self.ca_id = ca_id
        self.crypto = crypto_provider
        self.certificates: Dict[str, AgentCertificate] = {}  # agent_id -> cert
        self.revoked: set = set()  # Set of revoked certificate hashes
        self.trust_scores: Dict[str, float] = {}  # agent_id -> trust score
        
        # Generate CA keypair
        self.crypto.generate_keypair(ca_id)
        
        logger.info(f"Certificate Authority initialized: {ca_id}")
    
    def issue_certificate(self, agent_id: str, capabilities: List[str] = None,
                         validity_days: int = 365) -> Optional[AgentCertificate]:
        """Issue a certificate to an agent"""
        
        # Generate keypair for agent if not exists
        keypair = self.crypto.get_keypair(agent_id)
        if not keypair:
            keypair = self.crypto.generate_keypair(agent_id)
        _, public_key = keypair
        
        now = datetime.utcnow()
        expires = now + timedelta(days=validity_days)
        
        cert = AgentCertificate(
            agent_id=agent_id,
            public_key=public_key,
            issued_at=now.isoformat(),
            expires_at=expires.isoformat(),
            issuer=self.ca_id,
            capabilities=capabilities or [],
            metadata={"issued_by": self.ca_id}
        )
        
        # Sign the certificate
        data_to_sign = cert.get_data_for_signing()
        signature = self.crypto.sign(self.ca_id, data_to_sign)
        cert.signature = signature
        
        # Store
        self.certificates[agent_id] = cert
        self.trust_scores[agent_id] = 1.0  # Initial trust score
        
        logger.info(f"Issued certificate to {agent_id}")
        return cert
    
    def verify_certificate(self, cert: AgentCertificate) -> Tuple[bool, str]:
        """Verify a certificate's signature and validity"""
        
        # Check basic validity
        valid, reason = cert.is_valid()
        if not valid:
            return False, reason
        
        # Check if revoked
        if cert.hash() in self.revoked:
            return False, "Certificate revoked"
        
        # Verify signature
        if cert.issuer == "self":
            # Self-signed certificate - lower trust
            return True, "Self-signed (limited trust)"
        
        # Verify issuer signature
        data = cert.get_data_for_signing()
        if not self.crypto.verify(cert.issuer, data, cert.signature):
            return False, "Invalid signature"
        
        return True, "Valid"
    
    def revoke_certificate(self, agent_id: str, reason: str = "") -> bool:
        """Revoke an agent's certificate"""
        if agent_id not in self.certificates:
            return False
        
        cert_hash = self.certificates[agent_id].hash()
        self.revoked.add(cert_hash)
        self.trust_scores[agent_id] = 0.0
        
        logger.warning(f"Revoked certificate for {agent_id}: {reason}")
        return True
    
    def get_certificate(self, agent_id: str) -> Optional[AgentCertificate]:
        """Get an agent's certificate"""
        return self.certificates.get(agent_id)
    
    def update_trust_score(self, agent_id: str, delta: float):
        """Update an agent's trust score"""
        current = self.trust_scores.get(agent_id, 1.0)
        new_score = max(0.0, min(1.0, current + delta))
        self.trust_scores[agent_id] = new_score


class IdentityManager:
    """
    Manages agent identities, certificates, and capability proofs.
    Each agent has its own IdentityManager for its own identity.
    """
    
    def __init__(self, agent_id: str, crypto_provider: Optional[MockCryptoProvider] = None):
        self.agent_id = agent_id
        self.crypto = crypto_provider or MockCryptoProvider()
        self.certificate: Optional[AgentCertificate] = None
        self.proofs: Dict[str, CapabilityProof] = {}  # capability -> proof
        self.ca_certificates: Dict[str, AgentCertificate] = {}  # Known CA certs
        
        # Generate or load keypair
        if not self.crypto.get_keypair(agent_id):
            self.crypto.generate_keypair(agent_id)
        
        logger.info(f"IdentityManager initialized for {agent_id}")
    
    def create_self_signed_cert(self, capabilities: List[str] = None) -> AgentCertificate:
        """Create a self-signed certificate"""
        _, public_key = self.crypto.get_keypair(self.agent_id)
        
        now = datetime.utcnow()
        expires = now + timedelta(days=365)
        
        cert = AgentCertificate(
            agent_id=self.agent_id,
            public_key=public_key,
            issued_at=now.isoformat(),
            expires_at=expires.isoformat(),
            issuer="self",
            capabilities=capabilities or []
        )
        
        # Self-sign
        data = cert.get_data_for_signing()
        cert.signature = self.crypto.sign(self.agent_id, data)
        
        self.certificate = cert
        logger.info(f"Created self-signed certificate for {self.agent_id}")
        return cert
    
    def register_with_ca(self, ca: CertificateAuthority, capabilities: List[str] = None) -> AgentCertificate:
        """Register with a Certificate Authority"""
        cert = ca.issue_certificate(self.agent_id, capabilities)
        if cert:
            self.certificate = cert
            self.ca_certificates[ca.ca_id] = ca.get_certificate(ca.ca_id)
        return cert
    
    def sign_message(self, message_data: str) -> str:
        """Sign message data"""
        return self.crypto.sign(self.agent_id, message_data) or ""
    
    def verify_message(self, sender_id: str, message_data: str, signature: str,
                      sender_cert: Optional[AgentCertificate] = None) -> bool:
        """Verify a message signature"""
        if sender_cert:
            # Use provided certificate
            return self.crypto.verify_with_key(sender_cert.public_key, message_data, signature)
        
        # Try to verify using known keys
        return self.crypto.verify(sender_id, message_data, signature)
    
    def add_capability_proof(self, proof: CapabilityProof):
        """Add a capability proof (received from verifier)"""
        self.proofs[proof.capability] = proof
        
        # Update certificate capabilities if verified
        if proof.issued_by in self.ca_certificates:
            if self.certificate and proof.capability not in self.certificate.capabilities:
                self.certificate.capabilities.append(proof.capability)
    
    def issue_capability_proof(self, target_agent_id: str, capability: str,
                               evidence: Dict[str, Any] = None) -> CapabilityProof:
        """Issue a capability proof to another agent (acting as verifier)"""
        
        now = datetime.utcnow()
        expires = (now + timedelta(days=180)).isoformat()
        
        proof = CapabilityProof(
            proof_id=f"proof_{secrets.token_hex(8)}",
            agent_id=target_agent_id,
            capability=capability,
            issued_by=self.agent_id,
            issued_at=now.isoformat(),
            expires_at=expires,
            evidence=evidence or {}
        )
        
        # Sign the proof
        data = json.dumps(proof.to_dict(), sort_keys=True)
        proof.signature = self.crypto.sign(self.agent_id, data) or ""
        
        logger.info(f"Issued capability proof for {capability} to {target_agent_id}")
        return proof
    
    def verify_capability_proof(self, proof: CapabilityProof) -> Tuple[bool, str]:
        """Verify a capability proof"""
        valid, reason = proof.is_valid()
        if not valid:
            return False, reason
        
        # Verify issuer's signature
        data = json.dumps(proof.to_dict(), sort_keys=True)
        if not self.crypto.verify(proof.issued_by, data, proof.signature):
            return False, "Invalid signature"
        
        return True, "Valid"
    
    def get_identity_document(self) -> Dict:
        """Get full identity document for sharing"""
        return {
            "agent_id": self.agent_id,
            "certificate": self.certificate.to_dict() if self.certificate else None,
            "proofs": {k: v.to_dict() for k, v in self.proofs.items()},
            "public_key": self.crypto.get_keypair(self.agent_id)[1] if self.crypto.get_keypair(self.agent_id) else None
        }
    
    def trust_score(self) -> float:
        """Get overall trust score based on certificates and proofs"""
        score = 0.5  # Base score
        
        if self.certificate:
            if self.certificate.issuer != "self":
                score += 0.3  # CA-issued is better
            score += min(0.2, len(self.certificate.capabilities) * 0.02)
        
        score += min(0.3, len(self.proofs) * 0.05)
        
        return min(1.0, score)


class TrustNetwork:
    """
    Manages trust relationships in the Mesh network.
    Implements web of trust model.
    """
    
    def __init__(self):
        self.identities: Dict[str, IdentityManager] = {}  # Known identities
        self.trust_edges: Dict[str, Dict[str, float]] = {}  # agent -> {trusted_agent: score}
        self.ca_registry: Dict[str, CertificateAuthority] = {}  # Known CAs
    
    def register_ca(self, ca: CertificateAuthority):
        """Register a Certificate Authority"""
        self.ca_registry[ca.ca_id] = ca
    
    def add_identity(self, identity: IdentityManager):
        """Add an identity to the network"""
        self.identities[identity.agent_id] = identity
        if identity.agent_id not in self.trust_edges:
            self.trust_edges[identity.agent_id] = {}
    
    def set_trust(self, from_agent: str, to_agent: str, score: float):
        """Set trust score from one agent to another"""
        if from_agent not in self.trust_edges:
            self.trust_edges[from_agent] = {}
        self.trust_edges[from_agent][to_agent] = max(0.0, min(1.0, score))
    
    def get_trust(self, from_agent: str, to_agent: str) -> float:
        """Get trust score from one agent to another"""
        return self.trust_edges.get(from_agent, {}).get(to_agent, 0.0)
    
    def compute_reputation(self, agent_id: str) -> float:
        """
        Compute global reputation score using PageRank-like algorithm.
        Takes into account trust from other agents.
        """
        if agent_id not in self.identities:
            return 0.0
        
        # Start with identity's own trust score
        base_score = self.identities[agent_id].trust_score()
        
        # Add weighted trust from other agents
        incoming_trust = 0.0
        trust_count = 0
        
        for from_agent, edges in self.trust_edges.items():
            if agent_id in edges:
                # Weight by the truster's own reputation (recursion)
                truster_rep = self.identities.get(from_agent, IdentityManager(from_agent)).trust_score()
                incoming_trust += edges[agent_id] * truster_rep
                trust_count += 1
        
        if trust_count > 0:
            base_score += (incoming_trust / trust_count) * 0.5
        
        return min(1.0, base_score)
    
    def find_trusted_path(self, from_agent: str, to_agent: str, 
                          min_trust: float = 0.5) -> Optional[List[str]]:
        """
        Find a trust path between two agents using BFS.
        Returns path of agent IDs if found, None otherwise.
        """
        if from_agent == to_agent:
            return [from_agent]
        
        visited = {from_agent}
        queue = [(from_agent, [from_agent])]
        
        while queue:
            current, path = queue.pop(0)
            
            for neighbor, trust in self.trust_edges.get(current, {}).items():
                if trust >= min_trust and neighbor not in visited:
                    new_path = path + [neighbor]
                    if neighbor == to_agent:
                        return new_path
                    visited.add(neighbor)
                    queue.append((neighbor, new_path))
        
        return None
    
    def verify_identity(self, agent_id: str, cert: AgentCertificate) -> Tuple[bool, str]:
        """Verify an agent's identity through the trust network"""
        
        # Check if we have the identity
        if agent_id in self.identities:
            identity = self.identities[agent_id]
            if identity.certificate and identity.certificate.hash() == cert.hash():
                return True, "Known identity"
        
        # Check against known CAs
        for ca in self.ca_registry.values():
            valid, reason = ca.verify_certificate(cert)
            if valid:
                return True, f"Verified by {ca.ca_id}"
        
        # Check trust network
        rep = self.compute_reputation(agent_id)
        if rep > 0.7:
            return True, f"High reputation score: {rep:.2f}"
        
        return False, "Unable to verify identity"
