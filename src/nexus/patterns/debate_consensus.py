"""
Debate-Consensus Pattern for Nexus AI Engine 2.0

This module implements the Debate-Consensus pattern that enables multiple
agents to debate and reach consensus on complex decisions, improving
the quality and reliability of outcomes.
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple
from enum import Enum

from pydantic import BaseModel, Field
import structlog

from ..communication.a2a_bus import Message, MessageType, MessagePriority
from ..patterns.chain_of_custody import CustodyEntry, CustodyActionType


logger = structlog.get_logger(__name__)


class DebatePhase(str, Enum):
    """Debate phases."""
    INITIALIZATION = "initialization"
    POSITION_PRESENTATION = "position_presentation"
    CROSS_EXAMINATION = "cross_examination"
    REBUTTAL = "rebuttal"
    CONSENSUS_BUILDING = "consensus_building"
    FINAL_DECISION = "final_decision"
    COMPLETED = "completed"


class DebateRole(str, Enum):
    """Debate participant roles."""
    MODERATOR = "moderator"
    ADVOCATE = "advocate"
    CRITIC = "critic"
    EXPERT = "expert"
    SYNTHESIZER = "synthesizer"


class Position(BaseModel):
    """A position in the debate."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_name: str = Field(description="Agent presenting the position")
    role: DebateRole = Field(description="Agent's role in debate")
    stance: str = Field(description="Position statement")
    arguments: List[str] = Field(default_factory=list, description="Supporting arguments")
    evidence: List[Dict[str, Any]] = Field(default_factory=list, description="Supporting evidence")
    confidence: float = Field(description="Confidence level (0-1)")
    reasoning: str = Field(description="Reasoning behind the position")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DebateMessage(BaseModel):
    """A message in the debate."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    debate_id: str = Field(description="Debate ID")
    agent_name: str = Field(description="Sender agent")
    phase: DebatePhase = Field(description="Debate phase")
    message_type: str = Field(description="Message type")
    content: str = Field(description="Message content")
    references: List[str] = Field(default_factory=list, description="Referenced position/message IDs")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ConsensusResult(BaseModel):
    """Result of consensus building."""
    decision: str = Field(description="Final decision")
    confidence: float = Field(description="Consensus confidence (0-1)")
    supporting_agents: List[str] = Field(description="Agents supporting the decision")
    dissenting_agents: List[str] = Field(description="Agents dissenting")
    key_arguments: List[str] = Field(description="Key supporting arguments")
    concerns: List[str] = Field(default_factory=list, description="Remaining concerns")
    evidence_summary: Dict[str, Any] = Field(default_factory=dict)
    reasoning: str = Field(description="Reasoning for the consensus")


class DebateSession(BaseModel):
    """A debate session."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str = Field(description="Associated task ID")
    topic: str = Field(description="Debate topic")
    question: str = Field(description="Question to be resolved")
    participants: List[str] = Field(description="Participating agents")
    roles: Dict[str, DebateRole] = Field(description="Agent roles")
    current_phase: DebatePhase = Field(default=DebatePhase.INITIALIZATION)
    positions: List[Position] = Field(default_factory=list)
    messages: List[DebateMessage] = Field(default_factory=list)
    consensus: Optional[ConsensusResult] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)
    timeout_minutes: int = Field(default=30, description="Debate timeout")


class DebateConsensus:
    """
    Debate-Consensus Pattern Implementation.
    
    This class orchestrates debates between multiple agents to reach
    high-quality consensus decisions. It provides:
    - Structured debate phases with clear rules
    - Role-based participation (advocates, critics, experts)
    - Evidence collection and evaluation
    - Consensus building algorithms
    - Quality assurance through peer review
    """
    
    def __init__(self):
        """Initialize Debate-Consensus system."""
        self.active_debates: Dict[str, DebateSession] = {}
        self.a2a_bus = None  # Will be injected
        self.chain_of_custody = None  # Will be injected
        
        self.logger = logger.bind(component="debate_consensus")
    
    async def initialize(self, a2a_bus, chain_of_custody) -> None:
        """Initialize with dependencies."""
        self.a2a_bus = a2a_bus
        self.chain_of_custody = chain_of_custody
        
        self.logger.info("Debate-Consensus system initialized")
    
    async def start_debate(
        self,
        task_id: str,
        topic: str,
        question: str,
        participants: List[str],
        timeout_minutes: int = 30
    ) -> str:
        """
        Start a new debate session.
        
        Args:
            task_id: Associated task ID
            topic: Debate topic
            question: Question to be resolved
            participants: List of participating agents
            timeout_minutes: Debate timeout
            
        Returns:
            Debate session ID
        """
        # Assign roles to participants
        roles = await self._assign_roles(participants, question)
        
        # Create debate session
        debate = DebateSession(
            task_id=task_id,
            topic=topic,
            question=question,
            participants=participants,
            roles=roles,
            timeout_minutes=timeout_minutes
        )
        
        self.active_debates[debate.id] = debate
        
        # Record in chain of custody
        if self.chain_of_custody:
            custody_entry = CustodyEntry(
                task_id=task_id,
                agent_name="debate_moderator",
                action=CustodyActionType.DECISION_MAKING,
                reasoning=f"Starting debate on: {topic}",
                context={
                    "debate_id": debate.id,
                    "question": question,
                    "participants": participants,
                    "roles": {agent: role.value for agent, role in roles.items()}
                }
            )
            await self.chain_of_custody.add_entry(custody_entry)
        
        # Start the debate process
        asyncio.create_task(self._run_debate(debate))
        
        self.logger.info(
            "Debate started",
            debate_id=debate.id,
            topic=topic,
            participants=len(participants)
        )
        
        return debate.id
    
    async def get_debate_status(self, debate_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a debate."""
        if debate_id not in self.active_debates:
            return None
        
        debate = self.active_debates[debate_id]
        
        return {
            "debate_id": debate_id,
            "topic": debate.topic,
            "question": debate.question,
            "current_phase": debate.current_phase.value,
            "participants": debate.participants,
            "positions_count": len(debate.positions),
            "messages_count": len(debate.messages),
            "has_consensus": debate.consensus is not None,
            "created_at": debate.created_at.isoformat(),
            "started_at": debate.started_at.isoformat() if debate.started_at else None,
            "completed_at": debate.completed_at.isoformat() if debate.completed_at else None
        }
    
    async def wait_for_consensus(self, debate_id: str, timeout: float = 1800) -> Optional[ConsensusResult]:
        """
        Wait for debate to reach consensus.
        
        Args:
            debate_id: Debate session ID
            timeout: Maximum wait time in seconds
            
        Returns:
            Consensus result or None if timeout
        """
        start_time = datetime.utcnow()
        
        while (datetime.utcnow() - start_time).total_seconds() < timeout:
            if debate_id not in self.active_debates:
                break
            
            debate = self.active_debates[debate_id]
            
            if debate.consensus:
                return debate.consensus
            
            if debate.current_phase == DebatePhase.COMPLETED:
                break
            
            await asyncio.sleep(1)
        
        return None
    
    async def _run_debate(self, debate: DebateSession) -> None:
        """Run the complete debate process."""
        try:
            debate.started_at = datetime.utcnow()
            
            # Phase 1: Initialization
            await self._phase_initialization(debate)
            
            # Phase 2: Position Presentation
            await self._phase_position_presentation(debate)
            
            # Phase 3: Cross-Examination
            await self._phase_cross_examination(debate)
            
            # Phase 4: Rebuttal
            await self._phase_rebuttal(debate)
            
            # Phase 5: Consensus Building
            await self._phase_consensus_building(debate)
            
            # Phase 6: Final Decision
            await self._phase_final_decision(debate)
            
            debate.current_phase = DebatePhase.COMPLETED
            debate.completed_at = datetime.utcnow()
            
            # Record completion
            if self.chain_of_custody:
                custody_entry = CustodyEntry(
                    task_id=debate.task_id,
                    agent_name="debate_moderator",
                    action=CustodyActionType.DECISION_MAKING,
                    reasoning="Debate completed with consensus",
                    result={
                        "debate_id": debate.id,
                        "consensus": debate.consensus.dict() if debate.consensus else None,
                        "duration_minutes": (debate.completed_at - debate.started_at).total_seconds() / 60
                    }
                )
                await self.chain_of_custody.add_entry(custody_entry)
            
            self.logger.info("Debate completed", debate_id=debate.id)
            
        except Exception as e:
            self.logger.error("Debate failed", debate_id=debate.id, error=str(e))
            debate.current_phase = DebatePhase.COMPLETED
            debate.completed_at = datetime.utcnow()
    
    async def _phase_initialization(self, debate: DebateSession) -> None:
        """Initialize debate and inform participants."""
        debate.current_phase = DebatePhase.INITIALIZATION
        
        # Send initialization message to all participants
        for agent_name in debate.participants:
            role = debate.roles.get(agent_name, DebateRole.EXPERT)
            
            message = Message(
                from_agent="debate_moderator",
                to_agent=agent_name,
                type=MessageType.COLLABORATION,
                content={
                    "action": "debate_initialization",
                    "debate_id": debate.id,
                    "topic": debate.topic,
                    "question": debate.question,
                    "your_role": role.value,
                    "all_participants": debate.participants,
                    "timeout_minutes": debate.timeout_minutes
                },
                priority=MessagePriority.HIGH
            )
            
            if self.a2a_bus:
                await self.a2a_bus.send_message(message)
        
        # Wait for acknowledgments
        await asyncio.sleep(5)
    
    async def _phase_position_presentation(self, debate: DebateSession) -> None:
        """Collect initial positions from participants."""
        debate.current_phase = DebatePhase.POSITION_PRESENTATION
        
        # Request positions from advocates and experts
        position_requests = []
        
        for agent_name, role in debate.roles.items():
            if role in [DebateRole.ADVOCATE, DebateRole.EXPERT]:
                message = Message(
                    from_agent="debate_moderator",
                    to_agent=agent_name,
                    type=MessageType.COLLABORATION,
                    content={
                        "action": "present_position",
                        "debate_id": debate.id,
                        "question": debate.question,
                        "role": role.value,
                        "instructions": self._get_role_instructions(role)
                    },
                    priority=MessagePriority.HIGH
                )
                
                if self.a2a_bus:
                    position_requests.append(
                        self.a2a_bus.send_message_and_wait(message, timeout=300)
                    )
        
        # Collect positions
        responses = await asyncio.gather(*position_requests, return_exceptions=True)
        
        for response in responses:
            if isinstance(response, Message) and response.content.get("position"):
                position_data = response.content["position"]
                
                position = Position(
                    agent_name=response.from_agent,
                    role=debate.roles.get(response.from_agent, DebateRole.EXPERT),
                    stance=position_data.get("stance", ""),
                    arguments=position_data.get("arguments", []),
                    evidence=position_data.get("evidence", []),
                    confidence=position_data.get("confidence", 0.5),
                    reasoning=position_data.get("reasoning", "")
                )
                
                debate.positions.append(position)
        
        self.logger.debug(
            "Positions collected",
            debate_id=debate.id,
            positions_count=len(debate.positions)
        )
    
    async def _phase_cross_examination(self, debate: DebateSession) -> None:
        """Allow critics to examine positions."""
        debate.current_phase = DebatePhase.CROSS_EXAMINATION
        
        # Get critics
        critics = [agent for agent, role in debate.roles.items() if role == DebateRole.CRITIC]
        
        if not critics:
            return
        
        # Send positions to critics for examination
        for critic in critics:
            message = Message(
                from_agent="debate_moderator",
                to_agent=critic,
                type=MessageType.COLLABORATION,
                content={
                    "action": "examine_positions",
                    "debate_id": debate.id,
                    "positions": [pos.dict() for pos in debate.positions],
                    "instructions": "Critically examine each position and provide challenges or questions."
                },
                priority=MessagePriority.HIGH
            )
            
            if self.a2a_bus:
                response = await self.a2a_bus.send_message_and_wait(message, timeout=300)
                
                if response and response.content.get("examinations"):
                    # Record examination messages
                    for examination in response.content["examinations"]:
                        exam_message = DebateMessage(
                            debate_id=debate.id,
                            agent_name=critic,
                            phase=DebatePhase.CROSS_EXAMINATION,
                            message_type="examination",
                            content=examination.get("content", ""),
                            references=examination.get("position_ids", [])
                        )
                        debate.messages.append(exam_message)
    
    async def _phase_rebuttal(self, debate: DebateSession) -> None:
        """Allow position holders to respond to criticisms."""
        debate.current_phase = DebatePhase.REBUTTAL
        
        # Get examination messages
        examinations = [msg for msg in debate.messages if msg.phase == DebatePhase.CROSS_EXAMINATION]
        
        if not examinations:
            return
        
        # Send examinations to original position holders for rebuttal
        for position in debate.positions:
            relevant_examinations = [
                exam for exam in examinations 
                if position.id in exam.references
            ]
            
            if relevant_examinations:
                message = Message(
                    from_agent="debate_moderator",
                    to_agent=position.agent_name,
                    type=MessageType.COLLABORATION,
                    content={
                        "action": "provide_rebuttal",
                        "debate_id": debate.id,
                        "your_position": position.dict(),
                        "examinations": [exam.dict() for exam in relevant_examinations],
                        "instructions": "Respond to the criticisms and strengthen your position."
                    },
                    priority=MessagePriority.HIGH
                )
                
                if self.a2a_bus:
                    response = await self.a2a_bus.send_message_and_wait(message, timeout=300)
                    
                    if response and response.content.get("rebuttal"):
                        rebuttal_message = DebateMessage(
                            debate_id=debate.id,
                            agent_name=position.agent_name,
                            phase=DebatePhase.REBUTTAL,
                            message_type="rebuttal",
                            content=response.content["rebuttal"],
                            references=[position.id]
                        )
                        debate.messages.append(rebuttal_message)
    
    async def _phase_consensus_building(self, debate: DebateSession) -> None:
        """Build consensus from all positions and discussions."""
        debate.current_phase = DebatePhase.CONSENSUS_BUILDING
        
        # Get synthesizers
        synthesizers = [agent for agent, role in debate.roles.items() if role == DebateRole.SYNTHESIZER]
        
        if not synthesizers:
            # If no synthesizers, use all participants
            synthesizers = debate.participants
        
        # Send all debate content to synthesizers
        consensus_requests = []
        
        for synthesizer in synthesizers:
            message = Message(
                from_agent="debate_moderator",
                to_agent=synthesizer,
                type=MessageType.COLLABORATION,
                content={
                    "action": "build_consensus",
                    "debate_id": debate.id,
                    "question": debate.question,
                    "positions": [pos.dict() for pos in debate.positions],
                    "messages": [msg.dict() for msg in debate.messages],
                    "instructions": "Analyze all positions and discussions to propose a consensus decision."
                },
                priority=MessagePriority.HIGH
            )
            
            if self.a2a_bus:
                consensus_requests.append(
                    self.a2a_bus.send_message_and_wait(message, timeout=300)
                )
        
        # Collect consensus proposals
        responses = await asyncio.gather(*consensus_requests, return_exceptions=True)
        
        consensus_proposals = []
        for response in responses:
            if isinstance(response, Message) and response.content.get("consensus"):
                consensus_proposals.append(response.content["consensus"])
        
        # Merge consensus proposals
        if consensus_proposals:
            debate.consensus = await self._merge_consensus_proposals(consensus_proposals)
    
    async def _phase_final_decision(self, debate: DebateSession) -> None:
        """Finalize the decision and get final approval."""
        debate.current_phase = DebatePhase.FINAL_DECISION
        
        if not debate.consensus:
            # Create a default consensus if none was reached
            debate.consensus = ConsensusResult(
                decision="No consensus reached",
                confidence=0.0,
                supporting_agents=[],
                dissenting_agents=debate.participants,
                key_arguments=[],
                reasoning="Debate completed without reaching consensus"
            )
            return
        
        # Send final decision to all participants for approval
        approval_requests = []
        
        for agent_name in debate.participants:
            message = Message(
                from_agent="debate_moderator",
                to_agent=agent_name,
                type=MessageType.COLLABORATION,
                content={
                    "action": "approve_consensus",
                    "debate_id": debate.id,
                    "consensus": debate.consensus.dict(),
                    "instructions": "Review the consensus decision and indicate your approval or concerns."
                },
                priority=MessagePriority.HIGH
            )
            
            if self.a2a_bus:
                approval_requests.append(
                    self.a2a_bus.send_message_and_wait(message, timeout=120)
                )
        
        # Collect approvals
        responses = await asyncio.gather(*approval_requests, return_exceptions=True)
        
        supporting_agents = []
        dissenting_agents = []
        concerns = []
        
        for response in responses:
            if isinstance(response, Message):
                approval = response.content.get("approval", False)
                agent_concerns = response.content.get("concerns", [])
                
                if approval:
                    supporting_agents.append(response.from_agent)
                else:
                    dissenting_agents.append(response.from_agent)
                
                concerns.extend(agent_concerns)
        
        # Update consensus with final approval data
        debate.consensus.supporting_agents = supporting_agents
        debate.consensus.dissenting_agents = dissenting_agents
        debate.consensus.concerns = concerns
        
        # Recalculate confidence based on support
        if debate.participants:
            support_ratio = len(supporting_agents) / len(debate.participants)
            debate.consensus.confidence = min(debate.consensus.confidence, support_ratio)
    
    async def _assign_roles(self, participants: List[str], question: str) -> Dict[str, DebateRole]:
        """Assign roles to debate participants."""
        roles = {}
        
        # Simple role assignment strategy
        # In a real implementation, this could be based on agent capabilities
        
        if len(participants) >= 4:
            roles[participants[0]] = DebateRole.MODERATOR
            roles[participants[1]] = DebateRole.ADVOCATE
            roles[participants[2]] = DebateRole.CRITIC
            roles[participants[3]] = DebateRole.SYNTHESIZER
            
            # Remaining participants are experts
            for agent in participants[4:]:
                roles[agent] = DebateRole.EXPERT
        
        elif len(participants) == 3:
            roles[participants[0]] = DebateRole.ADVOCATE
            roles[participants[1]] = DebateRole.CRITIC
            roles[participants[2]] = DebateRole.SYNTHESIZER
        
        elif len(participants) == 2:
            roles[participants[0]] = DebateRole.ADVOCATE
            roles[participants[1]] = DebateRole.CRITIC
        
        else:
            # Single participant - assign expert role
            roles[participants[0]] = DebateRole.EXPERT
        
        return roles
    
    def _get_role_instructions(self, role: DebateRole) -> str:
        """Get instructions for a specific debate role."""
        instructions = {
            DebateRole.MODERATOR: "Guide the debate process and ensure all voices are heard.",
            DebateRole.ADVOCATE: "Present a strong position with supporting arguments and evidence.",
            DebateRole.CRITIC: "Critically examine positions and identify weaknesses or concerns.",
            DebateRole.EXPERT: "Provide expert knowledge and balanced analysis.",
            DebateRole.SYNTHESIZER: "Synthesize all perspectives into a coherent consensus."
        }
        
        return instructions.get(role, "Participate constructively in the debate.")
    
    async def _merge_consensus_proposals(self, proposals: List[Dict[str, Any]]) -> ConsensusResult:
        """Merge multiple consensus proposals into a single result."""
        if not proposals:
            return ConsensusResult(
                decision="No consensus proposals received",
                confidence=0.0,
                supporting_agents=[],
                dissenting_agents=[],
                key_arguments=[],
                reasoning="No valid consensus proposals were provided"
            )
        
        if len(proposals) == 1:
            return ConsensusResult(**proposals[0])
        
        # Simple merging strategy - in practice, this could be more sophisticated
        merged_decision = proposals[0].get("decision", "")
        merged_confidence = sum(p.get("confidence", 0) for p in proposals) / len(proposals)
        merged_arguments = []
        
        for proposal in proposals:
            merged_arguments.extend(proposal.get("key_arguments", []))
        
        # Remove duplicates
        merged_arguments = list(set(merged_arguments))
        
        return ConsensusResult(
            decision=merged_decision,
            confidence=merged_confidence,
            supporting_agents=[],  # Will be filled in final decision phase
            dissenting_agents=[],  # Will be filled in final decision phase
            key_arguments=merged_arguments,
            reasoning=f"Merged from {len(proposals)} consensus proposals"
        )
