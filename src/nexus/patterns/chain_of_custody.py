"""
Chain-of-Custody Pattern for Nexus AI Engine 2.0

This module implements the Chain-of-Custody pattern that provides complete
traceability of all decisions, actions, and data transformations within
the multi-agent system.
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from enum import Enum

from pydantic import BaseModel, Field
import structlog

from ..core.config import get_config


logger = structlog.get_logger(__name__)


class CustodyActionType(str, Enum):
    """Types of custody actions."""
    TASK_CREATION = "task_creation"
    TASK_ANALYSIS = "task_analysis"
    TASK_PLANNING = "task_planning"
    SUBTASK_DELEGATION = "subtask_delegation"
    AGENT_EXECUTION = "agent_execution"
    TOOL_USAGE = "tool_usage"
    RESULT_SYNTHESIS = "result_synthesis"
    DECISION_MAKING = "decision_making"
    ERROR_HANDLING = "error_handling"
    FALLBACK_ATTEMPT = "fallback_attempt"
    QUALITY_CHECK = "quality_check"
    TASK_COMPLETION = "task_completion"
    TASK_FAILURE = "task_failure"


class CustodyEntry(BaseModel):
    """Chain-of-custody entry."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str = Field(description="Associated task ID")
    parent_entry_id: Optional[str] = Field(default=None, description="Parent entry ID")
    agent_name: str = Field(description="Agent responsible for this action")
    action: CustodyActionType = Field(description="Type of action performed")
    reasoning: str = Field(description="Reasoning behind the action")
    context: Dict[str, Any] = Field(default_factory=dict, description="Action context")
    result: Optional[Dict[str, Any]] = Field(default=None, description="Action result")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    execution_time: Optional[float] = Field(default=None, description="Execution time in seconds")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = self.dict()
        data["timestamp"] = data["timestamp"].isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CustodyEntry":
        """Create from dictionary."""
        if isinstance(data["timestamp"], str):
            data["timestamp"] = datetime.fromisoformat(data["timestamp"])
        return cls(**data)


class CustodyChain(BaseModel):
    """Complete chain of custody for a task."""
    task_id: str = Field(description="Task ID")
    entries: List[CustodyEntry] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    def add_entry(self, entry: CustodyEntry) -> None:
        """Add entry to chain."""
        self.entries.append(entry)
        self.updated_at = datetime.utcnow()
    
    def get_timeline(self) -> List[CustodyEntry]:
        """Get entries sorted by timestamp."""
        return sorted(self.entries, key=lambda e: e.timestamp)
    
    def get_agent_actions(self, agent_name: str) -> List[CustodyEntry]:
        """Get all actions by a specific agent."""
        return [entry for entry in self.entries if entry.agent_name == agent_name]
    
    def get_action_types(self, action_type: CustodyActionType) -> List[CustodyEntry]:
        """Get all entries of a specific action type."""
        return [entry for entry in self.entries if entry.action == action_type]
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        data = {
            "task_id": self.task_id,
            "entries": [entry.to_dict() for entry in self.entries],
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }
        return json.dumps(data, indent=2)


class ChainOfCustody:
    """
    Chain-of-Custody Manager.
    
    This class manages the complete audit trail of all actions
    performed within the Nexus system, providing:
    - Complete traceability of decisions and actions
    - Reasoning capture for all agent decisions
    - Performance metrics and timing information
    - Error tracking and debugging support
    - Compliance and audit capabilities
    """
    
    def __init__(self):
        """Initialize Chain-of-Custody manager."""
        self.config = get_config()
        self.chains: Dict[str, CustodyChain] = {}
        self.storage_backend = None  # Could be database, file system, etc.
        
        self.logger = logger.bind(component="chain_of_custody")
    
    async def initialize(self) -> None:
        """Initialize the Chain-of-Custody system."""
        try:
            # Initialize storage backend if configured
            # For now, we'll use in-memory storage
            self.logger.info("Chain-of-Custody initialized")
            
        except Exception as e:
            self.logger.error("Chain-of-Custody initialization failed", error=str(e))
            raise
    
    async def create_chain(self, task_id: str) -> CustodyChain:
        """Create a new custody chain for a task."""
        if task_id in self.chains:
            return self.chains[task_id]
        
        chain = CustodyChain(task_id=task_id)
        self.chains[task_id] = chain
        
        self.logger.debug("Custody chain created", task_id=task_id)
        return chain
    
    async def add_entry(self, entry: CustodyEntry) -> None:
        """Add an entry to the custody chain."""
        # Ensure chain exists
        if entry.task_id not in self.chains:
            await self.create_chain(entry.task_id)
        
        chain = self.chains[entry.task_id]
        chain.add_entry(entry)
        
        # Persist if storage backend is configured
        await self._persist_entry(entry)
        
        self.logger.debug(
            "Custody entry added",
            task_id=entry.task_id,
            agent=entry.agent_name,
            action=entry.action.value,
            entry_id=entry.id
        )
    
    async def get_chain(self, task_id: str) -> Optional[CustodyChain]:
        """Get custody chain for a task."""
        return self.chains.get(task_id)
    
    async def get_entry(self, entry_id: str) -> Optional[CustodyEntry]:
        """Get a specific custody entry."""
        for chain in self.chains.values():
            for entry in chain.entries:
                if entry.id == entry_id:
                    return entry
        return None
    
    async def trace_task(self, task_id: str) -> Dict[str, Any]:
        """Get complete trace for a task."""
        chain = await self.get_chain(task_id)
        if not chain:
            return {"error": f"No custody chain found for task {task_id}"}
        
        timeline = chain.get_timeline()
        
        # Build trace summary
        trace = {
            "task_id": task_id,
            "total_entries": len(timeline),
            "agents_involved": list(set(entry.agent_name for entry in timeline)),
            "actions_performed": list(set(entry.action.value for entry in timeline)),
            "start_time": timeline[0].timestamp.isoformat() if timeline else None,
            "end_time": timeline[-1].timestamp.isoformat() if timeline else None,
            "total_duration": None,
            "timeline": []
        }
        
        if len(timeline) >= 2:
            duration = (timeline[-1].timestamp - timeline[0].timestamp).total_seconds()
            trace["total_duration"] = duration
        
        # Build detailed timeline
        for entry in timeline:
            trace_entry = {
                "entry_id": entry.id,
                "timestamp": entry.timestamp.isoformat(),
                "agent": entry.agent_name,
                "action": entry.action.value,
                "reasoning": entry.reasoning,
                "execution_time": entry.execution_time,
                "has_result": entry.result is not None,
                "has_context": bool(entry.context)
            }
            trace["timeline"].append(trace_entry)
        
        return trace
    
    async def trace_agent_actions(self, agent_name: str, task_id: Optional[str] = None) -> Dict[str, Any]:
        """Trace all actions by a specific agent."""
        actions = []
        
        chains_to_check = [self.chains[task_id]] if task_id and task_id in self.chains else self.chains.values()
        
        for chain in chains_to_check:
            agent_entries = chain.get_agent_actions(agent_name)
            for entry in agent_entries:
                actions.append({
                    "entry_id": entry.id,
                    "task_id": entry.task_id,
                    "timestamp": entry.timestamp.isoformat(),
                    "action": entry.action.value,
                    "reasoning": entry.reasoning,
                    "execution_time": entry.execution_time
                })
        
        # Sort by timestamp
        actions.sort(key=lambda a: a["timestamp"])
        
        return {
            "agent_name": agent_name,
            "total_actions": len(actions),
            "task_filter": task_id,
            "actions": actions
        }
    
    async def analyze_performance(self, task_id: str) -> Dict[str, Any]:
        """Analyze performance metrics from custody chain."""
        chain = await self.get_chain(task_id)
        if not chain:
            return {"error": f"No custody chain found for task {task_id}"}
        
        timeline = chain.get_timeline()
        if not timeline:
            return {"error": "No entries in custody chain"}
        
        # Calculate metrics
        total_duration = (timeline[-1].timestamp - timeline[0].timestamp).total_seconds()
        
        # Agent performance
        agent_stats = {}
        for entry in timeline:
            if entry.agent_name not in agent_stats:
                agent_stats[entry.agent_name] = {
                    "actions": 0,
                    "total_execution_time": 0.0,
                    "actions_with_timing": 0
                }
            
            agent_stats[entry.agent_name]["actions"] += 1
            if entry.execution_time:
                agent_stats[entry.agent_name]["total_execution_time"] += entry.execution_time
                agent_stats[entry.agent_name]["actions_with_timing"] += 1
        
        # Calculate average execution times
        for agent, stats in agent_stats.items():
            if stats["actions_with_timing"] > 0:
                stats["avg_execution_time"] = stats["total_execution_time"] / stats["actions_with_timing"]
            else:
                stats["avg_execution_time"] = 0.0
        
        # Action type distribution
        action_distribution = {}
        for entry in timeline:
            action = entry.action.value
            if action not in action_distribution:
                action_distribution[action] = 0
            action_distribution[action] += 1
        
        return {
            "task_id": task_id,
            "total_duration": total_duration,
            "total_entries": len(timeline),
            "agents_involved": len(agent_stats),
            "agent_performance": agent_stats,
            "action_distribution": action_distribution,
            "start_time": timeline[0].timestamp.isoformat(),
            "end_time": timeline[-1].timestamp.isoformat()
        }
    
    async def find_errors(self, task_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Find error-related entries in custody chains."""
        errors = []
        
        chains_to_check = [self.chains[task_id]] if task_id and task_id in self.chains else self.chains.values()
        
        for chain in chains_to_check:
            error_entries = chain.get_action_types(CustodyActionType.ERROR_HANDLING)
            failure_entries = chain.get_action_types(CustodyActionType.TASK_FAILURE)
            fallback_entries = chain.get_action_types(CustodyActionType.FALLBACK_ATTEMPT)
            
            for entry in error_entries + failure_entries + fallback_entries:
                errors.append({
                    "entry_id": entry.id,
                    "task_id": entry.task_id,
                    "timestamp": entry.timestamp.isoformat(),
                    "agent": entry.agent_name,
                    "action": entry.action.value,
                    "reasoning": entry.reasoning,
                    "result": entry.result
                })
        
        # Sort by timestamp
        errors.sort(key=lambda e: e["timestamp"])
        
        return errors
    
    async def export_chain(self, task_id: str, format: str = "json") -> str:
        """Export custody chain in specified format."""
        chain = await self.get_chain(task_id)
        if not chain:
            raise ValueError(f"No custody chain found for task {task_id}")
        
        if format.lower() == "json":
            return chain.to_json()
        elif format.lower() == "csv":
            return await self._export_csv(chain)
        elif format.lower() == "markdown":
            return await self._export_markdown(chain)
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    async def cleanup_old_chains(self, max_age_days: int = 30) -> int:
        """Clean up old custody chains."""
        cutoff_date = datetime.utcnow().replace(day=datetime.utcnow().day - max_age_days)
        
        chains_to_remove = []
        for task_id, chain in self.chains.items():
            if chain.created_at < cutoff_date:
                chains_to_remove.append(task_id)
        
        for task_id in chains_to_remove:
            del self.chains[task_id]
        
        self.logger.info("Old custody chains cleaned up", removed_count=len(chains_to_remove))
        return len(chains_to_remove)
    
    async def _persist_entry(self, entry: CustodyEntry) -> None:
        """Persist custody entry to storage backend."""
        # This would save to database, file system, etc.
        # For now, we'll just keep in memory
        pass
    
    async def _export_csv(self, chain: CustodyChain) -> str:
        """Export chain to CSV format."""
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow([
            "Entry ID", "Timestamp", "Agent", "Action", "Reasoning",
            "Execution Time", "Has Result", "Has Context"
        ])
        
        # Data
        for entry in chain.get_timeline():
            writer.writerow([
                entry.id,
                entry.timestamp.isoformat(),
                entry.agent_name,
                entry.action.value,
                entry.reasoning,
                entry.execution_time or "",
                "Yes" if entry.result else "No",
                "Yes" if entry.context else "No"
            ])
        
        return output.getvalue()
    
    async def _export_markdown(self, chain: CustodyChain) -> str:
        """Export chain to Markdown format."""
        timeline = chain.get_timeline()
        
        md = f"# Custody Chain for Task {chain.task_id}\n\n"
        md += f"**Created:** {chain.created_at.isoformat()}\n"
        md += f"**Updated:** {chain.updated_at.isoformat()}\n"
        md += f"**Total Entries:** {len(timeline)}\n\n"
        
        md += "## Timeline\n\n"
        
        for i, entry in enumerate(timeline, 1):
            md += f"### {i}. {entry.action.value.replace('_', ' ').title()}\n\n"
            md += f"- **Entry ID:** `{entry.id}`\n"
            md += f"- **Timestamp:** {entry.timestamp.isoformat()}\n"
            md += f"- **Agent:** {entry.agent_name}\n"
            md += f"- **Reasoning:** {entry.reasoning}\n"
            
            if entry.execution_time:
                md += f"- **Execution Time:** {entry.execution_time:.3f}s\n"
            
            if entry.result:
                md += f"- **Result:** Available\n"
            
            if entry.context:
                md += f"- **Context:** Available\n"
            
            md += "\n"
        
        return md
