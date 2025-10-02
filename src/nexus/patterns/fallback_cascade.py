"""
Fallback Cascade Pattern for Nexus AI Engine 2.0

This module implements the Fallback Cascade pattern that provides
robust error handling and recovery strategies through a hierarchical
cascade of fallback options.
"""

import asyncio
import json
import uuid
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional, Union
from enum import Enum

from pydantic import BaseModel, Field
import structlog

from ..patterns.chain_of_custody import CustodyEntry, CustodyActionType


logger = structlog.get_logger(__name__)


class FallbackType(str, Enum):
    """Types of fallback strategies."""
    AGENT_SUBSTITUTION = "agent_substitution"
    PARAMETER_ADJUSTMENT = "parameter_adjustment"
    TOOL_ALTERNATIVE = "tool_alternative"
    SIMPLIFIED_APPROACH = "simplified_approach"
    HUMAN_INTERVENTION = "human_intervention"
    GRACEFUL_DEGRADATION = "graceful_degradation"
    RETRY_WITH_BACKOFF = "retry_with_backoff"
    CIRCUIT_BREAKER = "circuit_breaker"


class FallbackStrategy(BaseModel):
    """A fallback strategy definition."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(description="Strategy name")
    type: FallbackType = Field(description="Fallback type")
    description: str = Field(description="Strategy description")
    priority: int = Field(description="Priority (lower = higher priority)")
    conditions: Dict[str, Any] = Field(default_factory=dict, description="Trigger conditions")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Strategy parameters")
    max_attempts: int = Field(default=3, description="Maximum attempts")
    timeout_seconds: int = Field(default=300, description="Strategy timeout")
    enabled: bool = Field(default=True)
    success_rate: float = Field(default=0.0, description="Historical success rate")
    last_used: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FallbackAttempt(BaseModel):
    """A fallback attempt record."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    cascade_id: str = Field(description="Cascade execution ID")
    strategy_id: str = Field(description="Strategy ID")
    task_id: str = Field(description="Original task ID")
    agent_name: str = Field(description="Agent executing fallback")
    original_error: str = Field(description="Original error that triggered fallback")
    attempt_number: int = Field(description="Attempt number for this strategy")
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = Field(default=None)
    success: bool = Field(default=False)
    result: Optional[Any] = Field(default=None)
    error: Optional[str] = Field(default=None)
    execution_time: Optional[float] = Field(default=None)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CascadeExecution(BaseModel):
    """A complete cascade execution."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str = Field(description="Original task ID")
    original_error: str = Field(description="Original error")
    strategies: List[FallbackStrategy] = Field(description="Available strategies")
    attempts: List[FallbackAttempt] = Field(default_factory=list)
    current_strategy_index: int = Field(default=0)
    success: bool = Field(default=False)
    final_result: Optional[Any] = Field(default=None)
    final_error: Optional[str] = Field(default=None)
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = Field(default=None)
    total_execution_time: Optional[float] = Field(default=None)


class FallbackCascade:
    """
    Fallback Cascade Pattern Implementation.
    
    This class provides robust error handling through a hierarchical
    cascade of fallback strategies. It includes:
    - Multiple fallback strategy types
    - Priority-based strategy selection
    - Retry logic with exponential backoff
    - Circuit breaker patterns
    - Success rate tracking and learning
    - Graceful degradation options
    """
    
    def __init__(self):
        """Initialize Fallback Cascade system."""
        self.strategies: Dict[str, List[FallbackStrategy]] = {}  # Keyed by context
        self.active_cascades: Dict[str, CascadeExecution] = {}
        self.circuit_breakers: Dict[str, Dict[str, Any]] = {}  # Circuit breaker states
        self.chain_of_custody = None  # Will be injected
        
        self.logger = logger.bind(component="fallback_cascade")
    
    async def initialize(self, chain_of_custody=None) -> None:
        """Initialize with dependencies."""
        self.chain_of_custody = chain_of_custody
        
        # Load default strategies
        await self._load_default_strategies()
        
        self.logger.info("Fallback Cascade system initialized")
    
    async def register_strategy(self, context: str, strategy: FallbackStrategy) -> None:
        """Register a fallback strategy for a specific context."""
        if context not in self.strategies:
            self.strategies[context] = []
        
        self.strategies[context].append(strategy)
        
        # Sort by priority
        self.strategies[context].sort(key=lambda s: s.priority)
        
        self.logger.debug(
            "Fallback strategy registered",
            context=context,
            strategy_name=strategy.name,
            strategy_type=strategy.type.value
        )
    
    async def execute_cascade(
        self,
        task_id: str,
        context: str,
        original_error: str,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute fallback cascade for a failed operation.
        
        Args:
            task_id: Original task ID
            context: Context for strategy selection
            original_error: Original error message
            original_function: Function that failed
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Result from successful fallback or raises final error
        """
        # Get strategies for context
        available_strategies = self.strategies.get(context, [])
        if not available_strategies:
            raise RuntimeError(f"No fallback strategies available for context: {context}")
        
        # Filter enabled strategies
        enabled_strategies = [s for s in available_strategies if s.enabled]
        if not enabled_strategies:
            raise RuntimeError(f"No enabled fallback strategies for context: {context}")
        
        # Create cascade execution
        cascade = CascadeExecution(
            task_id=task_id,
            original_error=original_error,
            strategies=enabled_strategies
        )
        
        self.active_cascades[cascade.id] = cascade
        
        # Record cascade start
        if self.chain_of_custody:
            custody_entry = CustodyEntry(
                task_id=task_id,
                agent_name="fallback_cascade",
                action=CustodyActionType.FALLBACK_ATTEMPT,
                reasoning=f"Starting fallback cascade for error: {original_error}",
                context={
                    "cascade_id": cascade.id,
                    "available_strategies": len(enabled_strategies),
                    "context": context
                }
            )
            await self.chain_of_custody.add_entry(custody_entry)
        
        try:
            # Execute strategies in priority order
            for strategy_index, strategy in enumerate(enabled_strategies):
                cascade.current_strategy_index = strategy_index
                
                # Check circuit breaker
                if await self._is_circuit_open(strategy.id):
                    self.logger.warning(
                        "Strategy circuit breaker open, skipping",
                        strategy_name=strategy.name
                    )
                    continue
                
                # Execute strategy with retries
                success, result, error = await self._execute_strategy(
                    cascade, strategy, original_function, *args, **kwargs
                )
                
                if success:
                    cascade.success = True
                    cascade.final_result = result
                    cascade.completed_at = datetime.utcnow()
                    cascade.total_execution_time = (
                        cascade.completed_at - cascade.started_at
                    ).total_seconds()
                    
                    # Update strategy success rate
                    await self._update_strategy_success_rate(strategy.id, True)
                    
                    # Record successful fallback
                    if self.chain_of_custody:
                        custody_entry = CustodyEntry(
                            task_id=task_id,
                            agent_name="fallback_cascade",
                            action=CustodyActionType.FALLBACK_ATTEMPT,
                            reasoning=f"Fallback successful with strategy: {strategy.name}",
                            result={
                                "cascade_id": cascade.id,
                                "successful_strategy": strategy.name,
                                "attempts_made": len(cascade.attempts)
                            }
                        )
                        await self.chain_of_custody.add_entry(custody_entry)
                    
                    self.logger.info(
                        "Fallback cascade successful",
                        cascade_id=cascade.id,
                        successful_strategy=strategy.name,
                        total_attempts=len(cascade.attempts)
                    )
                    
                    return result
                
                else:
                    # Update strategy success rate
                    await self._update_strategy_success_rate(strategy.id, False)
                    
                    # Update circuit breaker
                    await self._update_circuit_breaker(strategy.id, False)
            
            # All strategies failed
            cascade.success = False
            cascade.final_error = f"All fallback strategies failed. Last error: {error}"
            cascade.completed_at = datetime.utcnow()
            cascade.total_execution_time = (
                cascade.completed_at - cascade.started_at
            ).total_seconds()
            
            # Record cascade failure
            if self.chain_of_custody:
                custody_entry = CustodyEntry(
                    task_id=task_id,
                    agent_name="fallback_cascade",
                    action=CustodyActionType.ERROR_HANDLING,
                    reasoning="All fallback strategies failed",
                    result={
                        "cascade_id": cascade.id,
                        "strategies_attempted": len(cascade.attempts),
                        "final_error": cascade.final_error
                    }
                )
                await self.chain_of_custody.add_entry(custody_entry)
            
            self.logger.error(
                "Fallback cascade failed",
                cascade_id=cascade.id,
                strategies_attempted=len(cascade.attempts)
            )
            
            raise RuntimeError(cascade.final_error)
            
        finally:
            # Clean up
            self.active_cascades.pop(cascade.id, None)
    
    async def get_cascade_status(self, cascade_id: str) -> Optional[Dict[str, Any]]:
        """Get status of an active cascade."""
        if cascade_id not in self.active_cascades:
            return None
        
        cascade = self.active_cascades[cascade_id]
        
        return {
            "cascade_id": cascade_id,
            "task_id": cascade.task_id,
            "original_error": cascade.original_error,
            "current_strategy_index": cascade.current_strategy_index,
            "total_strategies": len(cascade.strategies),
            "attempts_made": len(cascade.attempts),
            "success": cascade.success,
            "started_at": cascade.started_at.isoformat(),
            "completed_at": cascade.completed_at.isoformat() if cascade.completed_at else None
        }
    
    async def get_strategy_stats(self, context: Optional[str] = None) -> Dict[str, Any]:
        """Get statistics for fallback strategies."""
        stats = {
            "total_strategies": 0,
            "enabled_strategies": 0,
            "strategies_by_type": {},
            "success_rates": {},
            "contexts": []
        }
        
        contexts_to_check = [context] if context else self.strategies.keys()
        
        for ctx in contexts_to_check:
            if ctx not in self.strategies:
                continue
            
            stats["contexts"].append(ctx)
            
            for strategy in self.strategies[ctx]:
                stats["total_strategies"] += 1
                
                if strategy.enabled:
                    stats["enabled_strategies"] += 1
                
                # Count by type
                strategy_type = strategy.type.value
                if strategy_type not in stats["strategies_by_type"]:
                    stats["strategies_by_type"][strategy_type] = 0
                stats["strategies_by_type"][strategy_type] += 1
                
                # Success rates
                stats["success_rates"][strategy.name] = strategy.success_rate
        
        return stats
    
    async def _execute_strategy(
        self,
        cascade: CascadeExecution,
        strategy: FallbackStrategy,
        original_function: Callable,
        *args,
        **kwargs
    ) -> tuple[bool, Any, Optional[str]]:
        """Execute a single fallback strategy with retries."""
        for attempt_num in range(1, strategy.max_attempts + 1):
            attempt = FallbackAttempt(
                cascade_id=cascade.id,
                strategy_id=strategy.id,
                task_id=cascade.task_id,
                agent_name="fallback_executor",
                original_error=cascade.original_error,
                attempt_number=attempt_num
            )
            
            cascade.attempts.append(attempt)
            
            try:
                # Apply strategy-specific modifications
                modified_args, modified_kwargs = await self._apply_strategy_modifications(
                    strategy, args, kwargs
                )
                
                # Execute with timeout
                result = await asyncio.wait_for(
                    self._execute_with_strategy(
                        strategy, original_function, modified_args, modified_kwargs
                    ),
                    timeout=strategy.timeout_seconds
                )
                
                # Success
                attempt.success = True
                attempt.result = result
                attempt.completed_at = datetime.utcnow()
                attempt.execution_time = (
                    attempt.completed_at - attempt.started_at
                ).total_seconds()
                
                strategy.last_used = datetime.utcnow()
                
                self.logger.debug(
                    "Fallback strategy attempt successful",
                    strategy_name=strategy.name,
                    attempt_number=attempt_num
                )
                
                return True, result, None
                
            except Exception as e:
                attempt.success = False
                attempt.error = str(e)
                attempt.completed_at = datetime.utcnow()
                attempt.execution_time = (
                    attempt.completed_at - attempt.started_at
                ).total_seconds()
                
                self.logger.warning(
                    "Fallback strategy attempt failed",
                    strategy_name=strategy.name,
                    attempt_number=attempt_num,
                    error=str(e)
                )
                
                # Wait before retry (exponential backoff)
                if attempt_num < strategy.max_attempts:
                    wait_time = min(2 ** (attempt_num - 1), 60)  # Max 60 seconds
                    await asyncio.sleep(wait_time)
        
        # All attempts failed
        last_error = cascade.attempts[-1].error if cascade.attempts else "Unknown error"
        return False, None, last_error
    
    async def _apply_strategy_modifications(
        self,
        strategy: FallbackStrategy,
        args: tuple,
        kwargs: dict
    ) -> tuple[tuple, dict]:
        """Apply strategy-specific modifications to function arguments."""
        modified_args = args
        modified_kwargs = kwargs.copy()
        
        if strategy.type == FallbackType.PARAMETER_ADJUSTMENT:
            # Adjust parameters based on strategy configuration
            adjustments = strategy.parameters.get("adjustments", {})
            for key, value in adjustments.items():
                if key in modified_kwargs:
                    modified_kwargs[key] = value
        
        elif strategy.type == FallbackType.SIMPLIFIED_APPROACH:
            # Simplify parameters
            simplifications = strategy.parameters.get("simplifications", {})
            for key, value in simplifications.items():
                modified_kwargs[key] = value
        
        return modified_args, modified_kwargs
    
    async def _execute_with_strategy(
        self,
        strategy: FallbackStrategy,
        original_function: Callable,
        args: tuple,
        kwargs: dict
    ) -> Any:
        """Execute function with strategy-specific logic."""
        if strategy.type == FallbackType.AGENT_SUBSTITUTION:
            # This would involve substituting the agent
            # For now, just execute the original function
            return await original_function(*args, **kwargs)
        
        elif strategy.type == FallbackType.TOOL_ALTERNATIVE:
            # This would involve using alternative tools
            # For now, just execute the original function
            return await original_function(*args, **kwargs)
        
        elif strategy.type == FallbackType.GRACEFUL_DEGRADATION:
            # Execute with reduced functionality
            try:
                return await original_function(*args, **kwargs)
            except Exception:
                # Return a degraded result
                return {
                    "status": "degraded",
                    "message": "Operation completed with reduced functionality",
                    "partial_result": strategy.parameters.get("degraded_result")
                }
        
        else:
            # Default: execute original function
            return await original_function(*args, **kwargs)
    
    async def _is_circuit_open(self, strategy_id: str) -> bool:
        """Check if circuit breaker is open for a strategy."""
        if strategy_id not in self.circuit_breakers:
            return False
        
        breaker = self.circuit_breakers[strategy_id]
        
        if breaker["state"] == "open":
            # Check if enough time has passed to try again
            if datetime.utcnow() > breaker["next_attempt"]:
                breaker["state"] = "half_open"
                return False
            return True
        
        return False
    
    async def _update_circuit_breaker(self, strategy_id: str, success: bool) -> None:
        """Update circuit breaker state based on execution result."""
        if strategy_id not in self.circuit_breakers:
            self.circuit_breakers[strategy_id] = {
                "state": "closed",
                "failure_count": 0,
                "success_count": 0,
                "next_attempt": None,
                "failure_threshold": 5,
                "recovery_timeout": 300  # 5 minutes
            }
        
        breaker = self.circuit_breakers[strategy_id]
        
        if success:
            breaker["success_count"] += 1
            breaker["failure_count"] = 0
            
            if breaker["state"] == "half_open":
                breaker["state"] = "closed"
        
        else:
            breaker["failure_count"] += 1
            breaker["success_count"] = 0
            
            if breaker["failure_count"] >= breaker["failure_threshold"]:
                breaker["state"] = "open"
                breaker["next_attempt"] = datetime.utcnow() + timedelta(
                    seconds=breaker["recovery_timeout"]
                )
    
    async def _update_strategy_success_rate(self, strategy_id: str, success: bool) -> None:
        """Update strategy success rate based on execution result."""
        # Find strategy across all contexts
        for context_strategies in self.strategies.values():
            for strategy in context_strategies:
                if strategy.id == strategy_id:
                    # Simple moving average (could be more sophisticated)
                    current_rate = strategy.success_rate
                    new_rate = current_rate * 0.9 + (1.0 if success else 0.0) * 0.1
                    strategy.success_rate = new_rate
                    return
    
    async def _load_default_strategies(self) -> None:
        """Load default fallback strategies."""
        # Agent substitution strategy
        agent_substitution = FallbackStrategy(
            name="Agent Substitution",
            type=FallbackType.AGENT_SUBSTITUTION,
            description="Try with a different agent",
            priority=1,
            parameters={"alternative_agents": ["backup-agent", "general-agent"]}
        )
        await self.register_strategy("agent_execution", agent_substitution)
        
        # Parameter adjustment strategy
        parameter_adjustment = FallbackStrategy(
            name="Parameter Adjustment",
            type=FallbackType.PARAMETER_ADJUSTMENT,
            description="Adjust parameters to be more conservative",
            priority=2,
            parameters={
                "adjustments": {
                    "timeout": 60,
                    "max_retries": 1,
                    "complexity": "low"
                }
            }
        )
        await self.register_strategy("parameter_error", parameter_adjustment)
        
        # Simplified approach strategy
        simplified_approach = FallbackStrategy(
            name="Simplified Approach",
            type=FallbackType.SIMPLIFIED_APPROACH,
            description="Use a simpler approach to the problem",
            priority=3,
            parameters={
                "simplifications": {
                    "detail_level": "basic",
                    "features": "essential_only"
                }
            }
        )
        await self.register_strategy("complexity_error", simplified_approach)
        
        # Graceful degradation strategy
        graceful_degradation = FallbackStrategy(
            name="Graceful Degradation",
            type=FallbackType.GRACEFUL_DEGRADATION,
            description="Provide partial results when full execution fails",
            priority=4,
            parameters={
                "degraded_result": {
                    "status": "partial",
                    "message": "Partial results due to system limitations"
                }
            }
        )
        await self.register_strategy("resource_error", graceful_degradation)
        
        # Retry with backoff strategy
        retry_backoff = FallbackStrategy(
            name="Retry with Backoff",
            type=FallbackType.RETRY_WITH_BACKOFF,
            description="Retry with exponential backoff",
            priority=5,
            max_attempts=5,
            parameters={"base_delay": 1, "max_delay": 60}
        )
        await self.register_strategy("transient_error", retry_backoff)
