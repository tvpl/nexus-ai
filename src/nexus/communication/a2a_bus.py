"""
Agent-to-Agent Communication Bus for Nexus AI Engine 2.0

This module implements the A2A (Agent-to-Agent) communication system
that allows agents to discover, communicate, and collaborate with each other
in a distributed and asynchronous manner.
"""

import asyncio
import json
import uuid
from datetime import datetime, timedelta
from typing import Any, AsyncGenerator, Dict, List, Optional, Set
from enum import Enum

import aioredis
from pydantic import BaseModel, Field
import structlog

from ..core.config import get_config


logger = structlog.get_logger(__name__)


class MessageType(str, Enum):
    """Message types for A2A communication."""
    TASK_REQUEST = "task_request"
    TASK_RESPONSE = "task_response"
    COLLABORATION = "collaboration"
    STATUS_UPDATE = "status_update"
    DISCOVERY = "discovery"
    HEARTBEAT = "heartbeat"


class MessagePriority(int, Enum):
    """Message priority levels."""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    URGENT = 3


class Message(BaseModel):
    """A2A message structure."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    from_agent: str = Field(description="Sender agent name")
    to_agent: str = Field(description="Recipient agent name")
    type: MessageType = Field(description="Message type")
    content: Dict[str, Any] = Field(description="Message content")
    correlation_id: Optional[str] = Field(default=None, description="Correlation ID for request/response")
    reply_to: Optional[str] = Field(default=None, description="Reply to message ID")
    priority: MessagePriority = Field(default=MessagePriority.NORMAL)
    ttl: int = Field(default=3600, description="Time to live in seconds")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    def to_json(self) -> str:
        """Convert message to JSON string."""
        data = self.dict()
        data["created_at"] = data["created_at"].isoformat()
        return json.dumps(data)
    
    @classmethod
    def from_json(cls, json_str: str) -> "Message":
        """Create message from JSON string."""
        data = json.loads(json_str)
        data["created_at"] = datetime.fromisoformat(data["created_at"])
        return cls(**data)


class AgentInfo(BaseModel):
    """Agent information for discovery."""
    name: str = Field(description="Agent name")
    type: str = Field(description="Agent type")
    capabilities: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    status: str = Field(description="Agent status")
    last_seen: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class A2ABus:
    """
    Agent-to-Agent Communication Bus.
    
    This class implements a Redis-based message bus that enables
    asynchronous communication between agents. It supports:
    - Message routing and delivery
    - Agent discovery and registration
    - Request/response patterns
    - Broadcast messaging
    - Message persistence and TTL
    """
    
    def __init__(self):
        """Initialize A2A bus."""
        self.config = get_config()
        self.redis: Optional[aioredis.Redis] = None
        self.registered_agents: Set[str] = set()
        self.message_handlers: Dict[str, asyncio.Queue] = {}
        self.pending_responses: Dict[str, asyncio.Future] = {}
        self.running = False
        
        self.logger = logger.bind(component="a2a_bus")
    
    async def initialize(self) -> None:
        """Initialize the A2A bus."""
        try:
            # Connect to Redis
            self.redis = aioredis.from_url(
                self.config.redis.url,
                max_connections=self.config.redis.max_connections,
                decode_responses=True
            )
            
            # Test connection
            await self.redis.ping()
            
            # Start background tasks
            self.running = True
            asyncio.create_task(self._cleanup_expired_messages())
            asyncio.create_task(self._process_responses())
            
            self.logger.info("A2A bus initialized", redis_url=self.config.redis.url)
            
        except Exception as e:
            self.logger.error("A2A bus initialization failed", error=str(e))
            raise
    
    async def shutdown(self) -> None:
        """Shutdown the A2A bus."""
        try:
            self.running = False
            
            # Close Redis connection
            if self.redis:
                await self.redis.close()
            
            # Cancel pending responses
            for future in self.pending_responses.values():
                if not future.done():
                    future.cancel()
            
            self.logger.info("A2A bus shutdown completed")
            
        except Exception as e:
            self.logger.error("A2A bus shutdown failed", error=str(e))
    
    async def register_agent(self, agent) -> None:
        """
        Register an agent with the A2A bus.
        
        Args:
            agent: Agent instance to register
        """
        if not self.redis:
            raise RuntimeError("A2A bus not initialized")
        
        agent_name = agent.config.name
        
        # Store agent info
        agent_info = AgentInfo(
            name=agent_name,
            type=agent.config.type,
            capabilities=[cap.name for cap in agent.config.capabilities],
            tools=agent.config.tools,
            status=agent.status.value,
            metadata={"agent_id": agent.agent_id}
        )
        
        await self.redis.hset(
            "agents:registry",
            agent_name,
            agent_info.json()
        )
        
        # Set agent TTL
        await self.redis.expire(f"agents:registry:{agent_name}", 300)  # 5 minutes
        
        # Create message queue for agent
        self.message_handlers[agent_name] = asyncio.Queue()
        self.registered_agents.add(agent_name)
        
        self.logger.info("Agent registered", agent_name=agent_name, agent_type=agent.config.type)
    
    async def unregister_agent(self, agent_name: str) -> None:
        """
        Unregister an agent from the A2A bus.
        
        Args:
            agent_name: Name of agent to unregister
        """
        if not self.redis:
            return
        
        # Remove from registry
        await self.redis.hdel("agents:registry", agent_name)
        
        # Clean up message queue
        if agent_name in self.message_handlers:
            del self.message_handlers[agent_name]
        
        self.registered_agents.discard(agent_name)
        
        self.logger.info("Agent unregistered", agent_name=agent_name)
    
    async def send_message(self, message: Message) -> None:
        """
        Send a message to another agent.
        
        Args:
            message: Message to send
        """
        if not self.redis:
            raise RuntimeError("A2A bus not initialized")
        
        # Validate recipient exists
        if not await self._agent_exists(message.to_agent):
            raise ValueError(f"Agent '{message.to_agent}' not found")
        
        # Store message in Redis
        message_key = f"messages:{message.to_agent}:{message.id}"
        await self.redis.setex(
            message_key,
            message.ttl,
            message.to_json()
        )
        
        # Add to agent's message queue
        queue_key = f"queue:{message.to_agent}"
        await self.redis.lpush(queue_key, message.id)
        await self.redis.expire(queue_key, message.ttl)
        
        # Notify agent of new message
        await self.redis.publish(f"notify:{message.to_agent}", message.id)
        
        self.logger.debug(
            "Message sent",
            message_id=message.id,
            from_agent=message.from_agent,
            to_agent=message.to_agent,
            message_type=message.type.value
        )
    
    async def send_message_and_wait(self, message: Message, timeout: float = 30.0) -> Optional[Message]:
        """
        Send a message and wait for response.
        
        Args:
            message: Message to send
            timeout: Response timeout in seconds
            
        Returns:
            Response message or None if timeout
        """
        # Set correlation ID if not set
        if not message.correlation_id:
            message.correlation_id = str(uuid.uuid4())
        
        # Create future for response
        response_future = asyncio.Future()
        self.pending_responses[message.correlation_id] = response_future
        
        try:
            # Send message
            await self.send_message(message)
            
            # Wait for response
            response = await asyncio.wait_for(response_future, timeout=timeout)
            return response
            
        except asyncio.TimeoutError:
            self.logger.warning(
                "Message response timeout",
                message_id=message.id,
                correlation_id=message.correlation_id,
                timeout=timeout
            )
            return None
            
        finally:
            # Clean up
            self.pending_responses.pop(message.correlation_id, None)
    
    async def broadcast_message(self, message: Message, agent_filter: Optional[Dict[str, Any]] = None) -> int:
        """
        Broadcast a message to multiple agents.
        
        Args:
            message: Message to broadcast
            agent_filter: Filter criteria for target agents
            
        Returns:
            Number of agents message was sent to
        """
        agents = await self.discover_agents(agent_filter)
        sent_count = 0
        
        for agent_info in agents:
            if agent_info.name != message.from_agent:  # Don't send to self
                broadcast_message = message.copy()
                broadcast_message.to_agent = agent_info.name
                broadcast_message.id = str(uuid.uuid4())  # New ID for each recipient
                
                try:
                    await self.send_message(broadcast_message)
                    sent_count += 1
                except Exception as e:
                    self.logger.error(
                        "Broadcast message failed",
                        target_agent=agent_info.name,
                        error=str(e)
                    )
        
        self.logger.info("Message broadcasted", sent_count=sent_count, total_agents=len(agents))
        return sent_count
    
    async def listen_for_messages(self, agent_name: str) -> AsyncGenerator[Message, None]:
        """
        Listen for messages for a specific agent.
        
        Args:
            agent_name: Agent name to listen for
            
        Yields:
            Incoming messages
        """
        if not self.redis:
            raise RuntimeError("A2A bus not initialized")
        
        # Subscribe to notifications
        pubsub = self.redis.pubsub()
        await pubsub.subscribe(f"notify:{agent_name}")
        
        try:
            async for redis_message in pubsub.listen():
                if redis_message["type"] != "message":
                    continue
                
                message_id = redis_message["data"]
                
                # Retrieve message
                message_key = f"messages:{agent_name}:{message_id}"
                message_data = await self.redis.get(message_key)
                
                if message_data:
                    try:
                        message = Message.from_json(message_data)
                        
                        # Remove from queue
                        queue_key = f"queue:{agent_name}"
                        await self.redis.lrem(queue_key, 1, message_id)
                        
                        # Delete message
                        await self.redis.delete(message_key)
                        
                        yield message
                        
                    except Exception as e:
                        self.logger.error("Message parsing failed", error=str(e))
                        
        except asyncio.CancelledError:
            pass
        finally:
            await pubsub.unsubscribe(f"notify:{agent_name}")
            await pubsub.close()
    
    async def discover_agents(self, filter_criteria: Optional[Dict[str, Any]] = None) -> List[AgentInfo]:
        """
        Discover available agents.
        
        Args:
            filter_criteria: Filter criteria (type, capabilities, etc.)
            
        Returns:
            List of matching agent info
        """
        if not self.redis:
            raise RuntimeError("A2A bus not initialized")
        
        # Get all registered agents
        agents_data = await self.redis.hgetall("agents:registry")
        agents = []
        
        for agent_name, agent_data in agents_data.items():
            try:
                agent_info = AgentInfo.parse_raw(agent_data)
                
                # Apply filters
                if filter_criteria:
                    if not self._matches_filter(agent_info, filter_criteria):
                        continue
                
                agents.append(agent_info)
                
            except Exception as e:
                self.logger.error("Agent info parsing failed", agent_name=agent_name, error=str(e))
        
        return agents
    
    async def get_agent_status(self, agent_name: str) -> Optional[AgentInfo]:
        """Get status of a specific agent."""
        if not self.redis:
            return None
        
        agent_data = await self.redis.hget("agents:registry", agent_name)
        if agent_data:
            try:
                return AgentInfo.parse_raw(agent_data)
            except Exception as e:
                self.logger.error("Agent status parsing failed", agent_name=agent_name, error=str(e))
        
        return None
    
    async def update_agent_status(self, agent_name: str, status: str, metadata: Dict[str, Any] = None) -> None:
        """Update agent status."""
        if not self.redis:
            return
        
        agent_info = await self.get_agent_status(agent_name)
        if agent_info:
            agent_info.status = status
            agent_info.last_seen = datetime.utcnow()
            if metadata:
                agent_info.metadata.update(metadata)
            
            await self.redis.hset(
                "agents:registry",
                agent_name,
                agent_info.json()
            )
    
    async def _agent_exists(self, agent_name: str) -> bool:
        """Check if agent exists in registry."""
        if not self.redis:
            return False
        
        return await self.redis.hexists("agents:registry", agent_name)
    
    def _matches_filter(self, agent_info: AgentInfo, filter_criteria: Dict[str, Any]) -> bool:
        """Check if agent matches filter criteria."""
        for key, value in filter_criteria.items():
            if key == "type" and agent_info.type != value:
                return False
            elif key == "capabilities":
                if isinstance(value, list):
                    if not all(cap in agent_info.capabilities for cap in value):
                        return False
                elif value not in agent_info.capabilities:
                    return False
            elif key == "tools":
                if isinstance(value, list):
                    if not all(tool in agent_info.tools for tool in value):
                        return False
                elif value not in agent_info.tools:
                    return False
            elif key == "status" and agent_info.status != value:
                return False
        
        return True
    
    async def _cleanup_expired_messages(self) -> None:
        """Background task to clean up expired messages."""
        while self.running:
            try:
                if self.redis:
                    # Clean up expired agent registrations
                    current_time = datetime.utcnow()
                    agents_data = await self.redis.hgetall("agents:registry")
                    
                    for agent_name, agent_data in agents_data.items():
                        try:
                            agent_info = AgentInfo.parse_raw(agent_data)
                            if (current_time - agent_info.last_seen).total_seconds() > 600:  # 10 minutes
                                await self.redis.hdel("agents:registry", agent_name)
                                self.logger.info("Expired agent removed", agent_name=agent_name)
                        except Exception:
                            pass
                
                await asyncio.sleep(60)  # Run every minute
                
            except Exception as e:
                self.logger.error("Cleanup task failed", error=str(e))
                await asyncio.sleep(60)
    
    async def _process_responses(self) -> None:
        """Background task to process response messages."""
        while self.running:
            try:
                # This would be implemented to handle response routing
                # For now, responses are handled in the message listening loop
                await asyncio.sleep(1)
                
            except Exception as e:
                self.logger.error("Response processing failed", error=str(e))
                await asyncio.sleep(1)
