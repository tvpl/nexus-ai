"""
Orchestrator Agent for Nexus AI Engine 2.0

The OrchestratorAgent is the central intelligence of the Nexus system.
It's responsible for task planning, decomposition, delegation, and
coordination of all other agents in the system.
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple
from enum import Enum

from pydantic import BaseModel, Field
import structlog

from ..agents.base import BaseAgent, AgentConfig, TaskContext, TaskResult, AgentCapability
from ..communication.a2a_bus import Message, MessageType, MessagePriority
from ..patterns.chain_of_custody import ChainOfCustody, CustodyEntry
from ..patterns.debate_consensus import DebateConsensus
from ..patterns.fallback_cascade import FallbackCascade


logger = structlog.get_logger(__name__)


class TaskPriority(int, Enum):
    """Task priority levels."""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    URGENT = 3


class TaskStatus(str, Enum):
    """Task execution status."""
    PENDING = "pending"
    PLANNING = "planning"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SubTask(BaseModel):
    """Sub-task definition."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(description="Sub-task name")
    description: str = Field(description="Sub-task description")
    assigned_agent: Optional[str] = Field(default=None, description="Assigned agent")
    dependencies: List[str] = Field(default_factory=list, description="Dependency sub-task IDs")
    parameters: Dict[str, Any] = Field(default_factory=dict)
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    result: Optional[Any] = Field(default=None)
    error: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)


class TaskPlan(BaseModel):
    """Task execution plan."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str = Field(description="Original task ID")
    subtasks: List[SubTask] = Field(default_factory=list)
    execution_strategy: str = Field(default="sequential", description="Execution strategy")
    estimated_duration: Optional[int] = Field(default=None, description="Estimated duration in seconds")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class OrchestratorAgent(BaseAgent):
    """
    Orchestrator Agent - The central coordinator of the Nexus system.
    
    This agent is responsible for:
    - Analyzing complex tasks and breaking them down into subtasks
    - Discovering and selecting appropriate specialist agents
    - Coordinating task execution across multiple agents
    - Implementing advanced patterns (Debate-Consensus, Fallback Cascade)
    - Maintaining chain of custody for all decisions
    - Synthesizing results from multiple agents
    """
    
    def __init__(self):
        """Initialize the Orchestrator Agent."""
        config = AgentConfig(
            name="orchestrator",
            type="orchestrator",
            persona="""You are the Orchestrator Agent, the central intelligence of the Nexus AI system.
            
Your primary responsibilities are:
1. Analyze complex tasks and break them down into manageable subtasks
2. Identify the most suitable specialist agents for each subtask
3. Coordinate task execution, managing dependencies and parallel execution
4. Implement quality assurance through debate-consensus when needed
5. Handle failures gracefully using fallback strategies
6. Synthesize results from multiple agents into coherent final outputs
7. Maintain complete traceability of all decisions and actions

You are strategic, analytical, and focused on optimal resource utilization.
You always consider multiple approaches and select the most efficient path.
You maintain awareness of all agents' capabilities and current workload.
You ensure high-quality results through systematic validation and review.""",
            capabilities=[
                AgentCapability(
                    name="task_decomposition",
                    description="Break complex tasks into manageable subtasks"
                ),
                AgentCapability(
                    name="agent_coordination",
                    description="Coordinate multiple agents for complex workflows"
                ),
                AgentCapability(
                    name="quality_assurance",
                    description="Implement quality checks and validation"
                ),
                AgentCapability(
                    name="resource_optimization",
                    description="Optimize resource allocation and task scheduling"
                ),
                AgentCapability(
                    name="failure_recovery",
                    description="Handle failures and implement recovery strategies"
                )
            ],
            tools=["task_planner", "agent_discovery", "result_synthesizer"],
            max_concurrent_tasks=10
        )
        
        super().__init__(config)
        
        # Orchestrator-specific components
        self.active_plans: Dict[str, TaskPlan] = {}
        self.chain_of_custody = ChainOfCustody()
        self.debate_consensus = DebateConsensus()
        self.fallback_cascade = FallbackCascade()
        
        # Agent discovery cache
        self.agent_cache: Dict[str, Dict[str, Any]] = {}
        self.cache_expiry = datetime.utcnow()
        
        self.logger = logger.bind(agent_type="orchestrator")
    
    async def execute_task(self, context: TaskContext) -> TaskResult:
        """
        Execute a complex task by orchestrating multiple agents.
        
        This is the main entry point for task execution. The orchestrator
        will analyze the task, create a plan, and coordinate execution.
        """
        start_time = datetime.utcnow()
        
        # Create chain of custody entry
        custody_entry = CustodyEntry(
            task_id=context.task_id,
            agent_name=self.config.name,
            action="task_analysis",
            reasoning="Starting task analysis and planning",
            context=context.dict()
        )
        await self.chain_of_custody.add_entry(custody_entry)
        
        try:
            # Step 1: Analyze and plan the task
            self.logger.info("Starting task analysis", task_id=context.task_id)
            plan = await self._analyze_and_plan_task(context)
            
            if not plan.subtasks:
                # Simple task - execute directly
                return await self._execute_simple_task(context)
            
            # Step 2: Execute the plan
            self.logger.info(
                "Executing task plan",
                task_id=context.task_id,
                subtasks_count=len(plan.subtasks)
            )
            
            result = await self._execute_plan(plan, context)
            
            # Step 3: Record completion
            completion_entry = CustodyEntry(
                task_id=context.task_id,
                agent_name=self.config.name,
                action="task_completion",
                reasoning="Task completed successfully",
                result=result.dict() if result.success else {"error": result.error}
            )
            await self.chain_of_custody.add_entry(completion_entry)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            return TaskResult(
                task_id=context.task_id,
                success=result.success,
                result=result.result,
                error=result.error,
                execution_time=execution_time,
                metadata={
                    "plan_id": plan.id,
                    "subtasks_executed": len(plan.subtasks),
                    "orchestration_strategy": plan.execution_strategy
                }
            )
            
        except Exception as e:
            self.logger.error("Task execution failed", task_id=context.task_id, error=str(e))
            
            # Record failure
            failure_entry = CustodyEntry(
                task_id=context.task_id,
                agent_name=self.config.name,
                action="task_failure",
                reasoning=f"Task failed with error: {str(e)}",
                result={"error": str(e)}
            )
            await self.chain_of_custody.add_entry(failure_entry)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            return TaskResult(
                task_id=context.task_id,
                success=False,
                error=str(e),
                execution_time=execution_time
            )
    
    async def _analyze_and_plan_task(self, context: TaskContext) -> TaskPlan:
        """
        Analyze a task and create an execution plan.
        
        This method uses the orchestrator's intelligence to break down
        complex tasks into subtasks and determine the optimal execution strategy.
        """
        # For now, implement a simple rule-based task decomposition
        # In a full implementation, this would use LLM-based analysis
        
        prompt = context.prompt.lower()
        subtasks = []
        
        # Detect if this is a research task
        if any(keyword in prompt for keyword in ["research", "analyze", "investigate", "study"]):
            subtasks.extend([
                SubTask(
                    name="information_gathering",
                    description="Gather relevant information from various sources",
                    assigned_agent="research-agent"
                ),
                SubTask(
                    name="analysis",
                    description="Analyze gathered information",
                    assigned_agent="synthesis-agent",
                    dependencies=["information_gathering"]
                )
            ])
        
        # Detect if this involves code
        if any(keyword in prompt for keyword in ["code", "program", "script", "develop"]):
            subtasks.extend([
                SubTask(
                    name="code_analysis",
                    description="Analyze code requirements",
                    assigned_agent="code-agent"
                ),
                SubTask(
                    name="code_generation",
                    description="Generate required code",
                    assigned_agent="code-agent",
                    dependencies=["code_analysis"] if "code_analysis" in [st.name for st in subtasks] else []
                )
            ])
        
        # Detect if this requires external tools
        if any(keyword in prompt for keyword in ["api", "database", "file", "external"]):
            subtasks.append(
                SubTask(
                    name="tool_execution",
                    description="Execute external tools and integrations",
                    assigned_agent="tool-agent"
                )
            )
        
        # Determine execution strategy
        execution_strategy = "sequential"
        if len(subtasks) > 2:
            # Check for parallelizable tasks
            independent_tasks = [st for st in subtasks if not st.dependencies]
            if len(independent_tasks) > 1:
                execution_strategy = "parallel"
        
        plan = TaskPlan(
            task_id=context.task_id,
            subtasks=subtasks,
            execution_strategy=execution_strategy,
            estimated_duration=len(subtasks) * 30  # Rough estimate
        )
        
        self.active_plans[context.task_id] = plan
        
        # Record planning decision
        planning_entry = CustodyEntry(
            task_id=context.task_id,
            agent_name=self.config.name,
            action="task_planning",
            reasoning=f"Created execution plan with {len(subtasks)} subtasks using {execution_strategy} strategy",
            result={
                "plan_id": plan.id,
                "subtasks": [{"name": st.name, "agent": st.assigned_agent} for st in subtasks],
                "strategy": execution_strategy
            }
        )
        await self.chain_of_custody.add_entry(planning_entry)
        
        return plan
    
    async def _execute_plan(self, plan: TaskPlan, context: TaskContext) -> TaskResult:
        """Execute a task plan by coordinating multiple agents."""
        if plan.execution_strategy == "parallel":
            return await self._execute_parallel_plan(plan, context)
        else:
            return await self._execute_sequential_plan(plan, context)
    
    async def _execute_sequential_plan(self, plan: TaskPlan, context: TaskContext) -> TaskResult:
        """Execute subtasks sequentially."""
        results = {}
        
        for subtask in plan.subtasks:
            # Check dependencies
            if not await self._check_dependencies(subtask, results):
                return TaskResult(
                    task_id=context.task_id,
                    success=False,
                    error=f"Dependencies not met for subtask: {subtask.name}"
                )
            
            # Execute subtask
            subtask.status = TaskStatus.EXECUTING
            subtask.started_at = datetime.utcnow()
            
            try:
                result = await self._execute_subtask(subtask, context, results)
                
                if result.success:
                    subtask.status = TaskStatus.COMPLETED
                    subtask.result = result.result
                    results[subtask.id] = result.result
                else:
                    # Try fallback if available
                    fallback_result = await self._try_fallback(subtask, context, result.error)
                    if fallback_result and fallback_result.success:
                        subtask.status = TaskStatus.COMPLETED
                        subtask.result = fallback_result.result
                        results[subtask.id] = fallback_result.result
                    else:
                        subtask.status = TaskStatus.FAILED
                        subtask.error = result.error
                        return TaskResult(
                            task_id=context.task_id,
                            success=False,
                            error=f"Subtask failed: {subtask.name} - {result.error}"
                        )
                
                subtask.completed_at = datetime.utcnow()
                
            except Exception as e:
                subtask.status = TaskStatus.FAILED
                subtask.error = str(e)
                return TaskResult(
                    task_id=context.task_id,
                    success=False,
                    error=f"Subtask execution failed: {subtask.name} - {str(e)}"
                )
        
        # Synthesize final result
        final_result = await self._synthesize_results(results, context)
        
        return TaskResult(
            task_id=context.task_id,
            success=True,
            result=final_result,
            metadata={"subtasks_completed": len(plan.subtasks)}
        )
    
    async def _execute_parallel_plan(self, plan: TaskPlan, context: TaskContext) -> TaskResult:
        """Execute subtasks in parallel where possible."""
        results = {}
        pending_tasks = []
        completed_subtasks = set()
        
        # Start independent tasks
        for subtask in plan.subtasks:
            if not subtask.dependencies:
                task_coroutine = self._execute_subtask_async(subtask, context, results)
                pending_tasks.append((subtask, task_coroutine))
        
        # Process tasks as they complete
        while pending_tasks or len(completed_subtasks) < len(plan.subtasks):
            if pending_tasks:
                # Wait for at least one task to complete
                done, pending = await asyncio.wait(
                    [task[1] for task in pending_tasks],
                    return_when=asyncio.FIRST_COMPLETED
                )
                
                # Process completed tasks
                for completed_task in done:
                    # Find the corresponding subtask
                    subtask = None
                    for st, task in pending_tasks:
                        if task == completed_task:
                            subtask = st
                            break
                    
                    if subtask:
                        try:
                            result = await completed_task
                            if result.success:
                                subtask.status = TaskStatus.COMPLETED
                                subtask.result = result.result
                                results[subtask.id] = result.result
                                completed_subtasks.add(subtask.id)
                            else:
                                # Handle failure
                                subtask.status = TaskStatus.FAILED
                                subtask.error = result.error
                                return TaskResult(
                                    task_id=context.task_id,
                                    success=False,
                                    error=f"Parallel subtask failed: {subtask.name} - {result.error}"
                                )
                        except Exception as e:
                            subtask.status = TaskStatus.FAILED
                            subtask.error = str(e)
                            return TaskResult(
                                task_id=context.task_id,
                                success=False,
                                error=f"Parallel subtask execution failed: {subtask.name} - {str(e)}"
                            )
                
                # Remove completed tasks from pending
                pending_tasks = [(st, task) for st, task in pending_tasks if task in pending]
            
            # Start newly available tasks
            for subtask in plan.subtasks:
                if (subtask.status == TaskStatus.PENDING and 
                    subtask.id not in completed_subtasks and
                    not any(st.id == subtask.id for st, _ in pending_tasks)):
                    
                    if await self._check_dependencies(subtask, results):
                        task_coroutine = self._execute_subtask_async(subtask, context, results)
                        pending_tasks.append((subtask, task_coroutine))
        
        # Synthesize final result
        final_result = await self._synthesize_results(results, context)
        
        return TaskResult(
            task_id=context.task_id,
            success=True,
            result=final_result,
            metadata={"subtasks_completed": len(plan.subtasks)}
        )
    
    async def _execute_subtask(self, subtask: SubTask, context: TaskContext, previous_results: Dict[str, Any]) -> TaskResult:
        """Execute a single subtask by delegating to appropriate agent."""
        if not subtask.assigned_agent:
            return TaskResult(
                task_id=context.task_id,
                success=False,
                error="No agent assigned to subtask"
            )
        
        # Create subtask context
        subtask_context = TaskContext(
            task_id=f"{context.task_id}:{subtask.id}",
            parent_task_id=context.task_id,
            prompt=f"{subtask.description}\n\nOriginal task: {context.prompt}",
            parameters=subtask.parameters,
            context={
                **context.context,
                "previous_results": previous_results,
                "subtask_name": subtask.name
            }
        )
        
        # Send task request to agent
        message = Message(
            from_agent=self.config.name,
            to_agent=subtask.assigned_agent,
            type=MessageType.TASK_REQUEST,
            content={
                "prompt": subtask_context.prompt,
                "parameters": subtask_context.parameters,
                "context": subtask_context.context,
                "metadata": subtask_context.metadata
            },
            priority=MessagePriority.NORMAL
        )
        
        # Record delegation
        delegation_entry = CustodyEntry(
            task_id=context.task_id,
            agent_name=self.config.name,
            action="subtask_delegation",
            reasoning=f"Delegating subtask '{subtask.name}' to {subtask.assigned_agent}",
            result={
                "subtask_id": subtask.id,
                "assigned_agent": subtask.assigned_agent,
                "subtask_description": subtask.description
            }
        )
        await self.chain_of_custody.add_entry(delegation_entry)
        
        # Wait for response
        response = await self.a2a_bus.send_message_and_wait(message, timeout=120)
        
        if response and response.content.get("success", False):
            return TaskResult(
                task_id=subtask_context.task_id,
                success=True,
                result=response.content.get("result"),
                execution_time=response.content.get("execution_time", 0)
            )
        else:
            error_msg = response.content.get("error", "Unknown error") if response else "No response received"
            return TaskResult(
                task_id=subtask_context.task_id,
                success=False,
                error=error_msg
            )
    
    async def _execute_subtask_async(self, subtask: SubTask, context: TaskContext, previous_results: Dict[str, Any]) -> TaskResult:
        """Async wrapper for subtask execution."""
        subtask.status = TaskStatus.EXECUTING
        subtask.started_at = datetime.utcnow()
        
        result = await self._execute_subtask(subtask, context, previous_results)
        
        subtask.completed_at = datetime.utcnow()
        return result
    
    async def _check_dependencies(self, subtask: SubTask, completed_results: Dict[str, Any]) -> bool:
        """Check if subtask dependencies are satisfied."""
        for dep_id in subtask.dependencies:
            if dep_id not in completed_results:
                return False
        return True
    
    async def _try_fallback(self, subtask: SubTask, context: TaskContext, error: str) -> Optional[TaskResult]:
        """Try fallback strategies for failed subtask."""
        # Record fallback attempt
        fallback_entry = CustodyEntry(
            task_id=context.task_id,
            agent_name=self.config.name,
            action="fallback_attempt",
            reasoning=f"Attempting fallback for failed subtask: {subtask.name}",
            result={"original_error": error, "subtask_id": subtask.id}
        )
        await self.chain_of_custody.add_entry(fallback_entry)
        
        # Simple fallback: try with a different agent if available
        available_agents = await self._discover_agents_for_capability(subtask.name)
        
        for agent_name in available_agents:
            if agent_name != subtask.assigned_agent:
                self.logger.info(
                    "Trying fallback agent",
                    original_agent=subtask.assigned_agent,
                    fallback_agent=agent_name,
                    subtask=subtask.name
                )
                
                # Temporarily reassign agent
                original_agent = subtask.assigned_agent
                subtask.assigned_agent = agent_name
                
                try:
                    result = await self._execute_subtask(subtask, context, {})
                    if result.success:
                        # Record successful fallback
                        success_entry = CustodyEntry(
                            task_id=context.task_id,
                            agent_name=self.config.name,
                            action="fallback_success",
                            reasoning=f"Fallback successful with agent {agent_name}",
                            result={"fallback_agent": agent_name, "result": result.result}
                        )
                        await self.chain_of_custody.add_entry(success_entry)
                        return result
                except Exception as e:
                    self.logger.warning("Fallback attempt failed", agent=agent_name, error=str(e))
                    continue
                finally:
                    # Restore original agent assignment
                    subtask.assigned_agent = original_agent
        
        return None
    
    async def _synthesize_results(self, results: Dict[str, Any], context: TaskContext) -> Any:
        """Synthesize results from multiple subtasks into final result."""
        if len(results) == 1:
            return list(results.values())[0]
        
        # For multiple results, create a structured summary
        synthesis = {
            "task_id": context.task_id,
            "original_prompt": context.prompt,
            "subtask_results": results,
            "synthesis": "Results from multiple specialized agents have been combined.",
            "completed_at": datetime.utcnow().isoformat()
        }
        
        # Record synthesis
        synthesis_entry = CustodyEntry(
            task_id=context.task_id,
            agent_name=self.config.name,
            action="result_synthesis",
            reasoning="Synthesizing results from multiple subtasks",
            result={"subtask_count": len(results)}
        )
        await self.chain_of_custody.add_entry(synthesis_entry)
        
        return synthesis
    
    async def _execute_simple_task(self, context: TaskContext) -> TaskResult:
        """Execute a simple task that doesn't require decomposition."""
        # For simple tasks, the orchestrator can handle them directly
        # or delegate to the most appropriate single agent
        
        # Simple implementation: return a basic response
        return TaskResult(
            task_id=context.task_id,
            success=True,
            result={
                "message": "Task completed by orchestrator",
                "prompt": context.prompt,
                "handled_directly": True
            },
            execution_time=1.0
        )
    
    async def _discover_agents_for_capability(self, capability: str) -> List[str]:
        """Discover agents that have a specific capability."""
        if not self.a2a_bus:
            return []
        
        # Refresh agent cache if expired
        if datetime.utcnow() > self.cache_expiry:
            await self._refresh_agent_cache()
        
        # Find agents with matching capabilities
        matching_agents = []
        for agent_name, agent_info in self.agent_cache.items():
            if capability.lower() in [cap.lower() for cap in agent_info.get("capabilities", [])]:
                matching_agents.append(agent_name)
        
        return matching_agents
    
    async def _refresh_agent_cache(self) -> None:
        """Refresh the agent discovery cache."""
        if not self.a2a_bus:
            return
        
        try:
            agents = await self.a2a_bus.discover_agents()
            self.agent_cache = {agent.name: agent.dict() for agent in agents}
            self.cache_expiry = datetime.utcnow().replace(minute=datetime.utcnow().minute + 5)  # 5 minute cache
            
            self.logger.debug("Agent cache refreshed", agent_count=len(self.agent_cache))
            
        except Exception as e:
            self.logger.error("Agent cache refresh failed", error=str(e))
