"""
Base Agent Implementation for Nexus AI Engine 2.0

This module provides the foundational BaseAgent class that all specialized
agents inherit from. It implements core agent functionality including
A2A communication, memory management, and tool integration.
"""

import asyncio
import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Union
from enum import Enum

from pydantic import BaseModel, Field
import structlog

from ..core.config import get_config
from ..communication.a2a_bus import A2ABus, Message, MessageType
from ..memory.service import MemoryService
from ..tools.gateway import MCPGateway


logger = structlog.get_logger(__name__)


class AgentStatus(str, Enum):
    """Agent status enumeration."""
    IDLE = "idle"
    BUSY = "busy"
    OFFLINE = "offline"
    ERROR = "error"


class AgentCapability(BaseModel):
    """Agent capability definition."""
    name: str = Field(description="Capability name")
    description: str = Field(description="Capability description")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Capability parameters")


class AgentConfig(BaseModel):
    """Agent configuration."""
    name: str = Field(description="Agent name")
    type: str = Field(description="Agent type")
    persona: str = Field(description="Agent persona/prompt")
    capabilities: List[AgentCapability] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    llm_provider: Optional[str] = Field(default=None, description="Preferred LLM provider")
    max_concurrent_tasks: int = Field(default=3, description="Max concurrent tasks")
    memory_enabled: bool = Field(default=True, description="Enable memory")
    a2a_enabled: bool = Field(default=True, description="Enable A2A communication")


class TaskContext(BaseModel):
    """Task execution context."""
    task_id: str = Field(description="Task ID")
    parent_task_id: Optional[str] = Field(default=None, description="Parent task ID")
    prompt: str = Field(description="Task prompt")
    parameters: Dict[str, Any] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TaskResult(BaseModel):
    """Task execution result."""
    task_id: str = Field(description="Task ID")
    success: bool = Field(description="Success flag")
    result: Any = Field(default=None, description="Task result")
    error: Optional[str] = Field(default=None, description="Error message")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    execution_time: float = Field(description="Execution time in seconds")
    completed_at: datetime = Field(default_factory=datetime.utcnow)


class BaseAgent(ABC):
    """
    Base class for all Nexus agents.
    
    This class provides the core functionality that all agents need:
    - A2A communication
    - Memory management
    - Tool integration
    - Task execution framework
    - Status management
    """
    
    def __init__(self, config: AgentConfig):
        """Initialize the base agent."""
        self.config = config
        self.agent_id = str(uuid.uuid4())
        self.status = AgentStatus.IDLE
        self.current_tasks: Set[str] = set()
        self.created_at = datetime.utcnow()
        self.last_activity = datetime.utcnow()
        
        # Core services
        self.nexus_config = get_config()
        self.a2a_bus: Optional[A2ABus] = None
        self.memory_service: Optional[MemoryService] = None
        self.mcp_gateway: Optional[MCPGateway] = None
        
        # Logger with agent context
        self.logger = logger.bind(
            agent_id=self.agent_id,
            agent_name=self.config.name,
            agent_type=self.config.type
        )
        
        self.logger.info("Agent initialized", config=self.config.dict())
    
    async def initialize(self) -> None:
        """Initialize agent services."""
        try:
            # Initialize A2A communication
            if self.config.a2a_enabled:
                self.a2a_bus = A2ABus()
                await self.a2a_bus.initialize()
                await self.a2a_bus.register_agent(self)
                self.logger.info("A2A communication initialized")
            
            # Initialize memory service
            if self.config.memory_enabled:
                self.memory_service = MemoryService()
                await self.memory_service.initialize()
                self.logger.info("Memory service initialized")
            
            # Initialize MCP gateway
            self.mcp_gateway = MCPGateway()
            await self.mcp_gateway.initialize()
            self.logger.info("MCP gateway initialized")
            
            # Start message processing
            if self.a2a_bus:
                asyncio.create_task(self._process_messages())
            
            self.logger.info("Agent initialization completed")
            
        except Exception as e:
            self.logger.error("Agent initialization failed", error=str(e))
            self.status = AgentStatus.ERROR
            raise
    
    async def shutdown(self) -> None:
        """Shutdown agent services."""
        try:
            self.status = AgentStatus.OFFLINE
            
            # Cancel running tasks
            for task_id in list(self.current_tasks):
                await self._cancel_task(task_id)
            
            # Shutdown services
            if self.a2a_bus:
                await self.a2a_bus.unregister_agent(self.config.name)
                await self.a2a_bus.shutdown()
            
            if self.memory_service:
                await self.memory_service.shutdown()
            
            if self.mcp_gateway:
                await self.mcp_gateway.shutdown()
            
            self.logger.info("Agent shutdown completed")
            
        except Exception as e:
            self.logger.error("Agent shutdown failed", error=str(e))
    
    @abstractmethod
    async def execute_task(self, context: TaskContext) -> TaskResult:
        """
        Execute a task. Must be implemented by subclasses.
        
        Args:
            context: Task execution context
            
        Returns:
            TaskResult: Task execution result
        """
        pass
    
    async def handle_message(self, message: Message) -> Optional[Message]:
        """
        Handle incoming A2A message.
        
        Args:
            message: Incoming message
            
        Returns:
            Optional response message
        """
        self.logger.debug("Handling message", message_type=message.type, from_agent=message.from_agent)
        
        try:
            if message.type == MessageType.TASK_REQUEST:
                return await self._handle_task_request(message)
            elif message.type == MessageType.COLLABORATION:
                return await self._handle_collaboration(message)
            elif message.type == MessageType.STATUS_UPDATE:
                return await self._handle_status_update(message)
            else:
                self.logger.warning("Unknown message type", message_type=message.type)
                return None
                
        except Exception as e:
            self.logger.error("Message handling failed", error=str(e))
            return Message(
                from_agent=self.config.name,
                to_agent=message.from_agent,
                type=MessageType.TASK_RESPONSE,
                content={"error": str(e)},
                correlation_id=message.correlation_id
            )
    
    async def send_message(self, message: Message) -> bool:
        """Send A2A message."""
        if not self.a2a_bus:
            self.logger.warning("A2A bus not available")
            return False
        
        try:
            await self.a2a_bus.send_message(message)
            return True
        except Exception as e:
            self.logger.error("Failed to send message", error=str(e))
            return False
    
    async def collaborate_with(self, agent_name: str, task: str, context: Dict[str, Any] = None) -> Any:
        """
        Collaborate with another agent.
        
        Args:
            agent_name: Target agent name
            task: Task description
            context: Additional context
            
        Returns:
            Collaboration result
        """
        if not self.a2a_bus:
            raise RuntimeError("A2A communication not available")
        
        message = Message(
            from_agent=self.config.name,
            to_agent=agent_name,
            type=MessageType.COLLABORATION,
            content={
                "task": task,
                "context": context or {}
            }
        )
        
        response = await self.a2a_bus.send_message_and_wait(message, timeout=30)
        return response.content if response else None
    
    async def store_memory(self, content: str, memory_type: str = "episodic", metadata: Dict[str, Any] = None) -> str:
        """Store memory entry."""
        if not self.memory_service:
            self.logger.warning("Memory service not available")
            return ""
        
        return await self.memory_service.store_memory(
            agent_id=self.agent_id,
            content=content,
            memory_type=memory_type,
            metadata=metadata or {}
        )
    
    async def retrieve_memory(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Retrieve relevant memories."""
        if not self.memory_service:
            self.logger.warning("Memory service not available")
            return []
        
        return await self.memory_service.retrieve_memories(
            agent_id=self.agent_id,
            query=query,
            limit=limit
        )
    
    async def use_tool(self, tool_name: str, action: str, parameters: Dict[str, Any] = None) -> Any:
        """Use a tool via MCP gateway."""
        if not self.mcp_gateway:
            raise RuntimeError("MCP gateway not available")
        
        return await self.mcp_gateway.execute_tool(
            tool_name=tool_name,
            action=action,
            parameters=parameters or {},
            agent_id=self.agent_id
        )
    
    def get_status(self) -> Dict[str, Any]:
        """Get agent status information."""
        return {
            "agent_id": self.agent_id,
            "name": self.config.name,
            "type": self.config.type,
            "status": self.status.value,
            "current_tasks": len(self.current_tasks),
            "max_concurrent_tasks": self.config.max_concurrent_tasks,
            "capabilities": [cap.name for cap in self.config.capabilities],
            "tools": self.config.tools,
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat()
        }
    
    async def _process_messages(self) -> None:
        """Process incoming messages from A2A bus."""
        if not self.a2a_bus:
            return
        
        async for message in self.a2a_bus.listen_for_messages(self.config.name):
            try:
                response = await self.handle_message(message)
                if response:
                    await self.send_message(response)
            except Exception as e:
                self.logger.error("Message processing failed", error=str(e))
    
    async def _handle_task_request(self, message: Message) -> Message:
        """Handle task request message."""
        if len(self.current_tasks) >= self.config.max_concurrent_tasks:
            return Message(
                from_agent=self.config.name,
                to_agent=message.from_agent,
                type=MessageType.TASK_RESPONSE,
                content={"error": "Agent at maximum capacity"},
                correlation_id=message.correlation_id
            )
        
        # Create task context
        task_id = str(uuid.uuid4())
        context = TaskContext(
            task_id=task_id,
            prompt=message.content.get("prompt", ""),
            parameters=message.content.get("parameters", {}),
            context=message.content.get("context", {}),
            metadata=message.content.get("metadata", {})
        )
        
        # Execute task asynchronously
        asyncio.create_task(self._execute_task_async(context, message))
        
        return Message(
            from_agent=self.config.name,
            to_agent=message.from_agent,
            type=MessageType.TASK_RESPONSE,
            content={"task_id": task_id, "status": "accepted"},
            correlation_id=message.correlation_id
        )
    
    async def _handle_collaboration(self, message: Message) -> Message:
        """Handle collaboration message."""
        # Default collaboration handler - can be overridden by subclasses
        task = message.content.get("task", "")
        context = message.content.get("context", {})
        
        # Create a simple task context for collaboration
        task_context = TaskContext(
            task_id=str(uuid.uuid4()),
            prompt=task,
            context=context
        )
        
        result = await self.execute_task(task_context)
        
        return Message(
            from_agent=self.config.name,
            to_agent=message.from_agent,
            type=MessageType.COLLABORATION,
            content={"result": result.result, "success": result.success},
            correlation_id=message.correlation_id
        )
    
    async def _handle_status_update(self, message: Message) -> Optional[Message]:
        """Handle status update message."""
        # Log status update
        self.logger.info("Received status update", from_agent=message.from_agent, content=message.content)
        return None
    
    async def _execute_task_async(self, context: TaskContext, original_message: Message) -> None:
        """Execute task asynchronously and send result."""
        self.current_tasks.add(context.task_id)
        self.status = AgentStatus.BUSY
        self.last_activity = datetime.utcnow()
        
        try:
            result = await self.execute_task(context)
            
            # Send result back
            response = Message(
                from_agent=self.config.name,
                to_agent=original_message.from_agent,
                type=MessageType.TASK_RESPONSE,
                content={
                    "task_id": context.task_id,
                    "result": result.result,
                    "success": result.success,
                    "error": result.error,
                    "execution_time": result.execution_time
                },
                correlation_id=original_message.correlation_id
            )
            
            await self.send_message(response)
            
        except Exception as e:
            self.logger.error("Task execution failed", task_id=context.task_id, error=str(e))
            
            # Send error response
            error_response = Message(
                from_agent=self.config.name,
                to_agent=original_message.from_agent,
                type=MessageType.TASK_RESPONSE,
                content={
                    "task_id": context.task_id,
                    "success": False,
                    "error": str(e)
                },
                correlation_id=original_message.correlation_id
            )
            
            await self.send_message(error_response)
        
        finally:
            self.current_tasks.discard(context.task_id)
            self.status = AgentStatus.IDLE if not self.current_tasks else AgentStatus.BUSY
            self.last_activity = datetime.utcnow()
    
    async def _cancel_task(self, task_id: str) -> None:
        """Cancel a running task."""
        # Implementation depends on how tasks are managed
        # For now, just remove from current tasks
        self.current_tasks.discard(task_id)
        self.logger.info("Task cancelled", task_id=task_id)
