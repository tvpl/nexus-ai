"""
RESTful API for Nexus AI Engine 2.0

This module provides a comprehensive REST API for interacting with
the Nexus multi-agent system programmatically.
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
import structlog

from ..core.config import get_config, NexusConfig
from ..core.orchestrator import OrchestratorAgent
from ..communication.a2a_bus import A2ABus, Message, MessageType
from ..memory.service import MemoryService, MemoryType
from ..tools.gateway import MCPGateway, MCPPermission
from ..patterns.chain_of_custody import ChainOfCustody
from ..agents.base import TaskContext, TaskResult


logger = structlog.get_logger(__name__)


# Pydantic models for API
class TaskRequest(BaseModel):
    """Task execution request."""
    prompt: str = Field(description="Task prompt")
    task_id: Optional[str] = Field(default=None, description="Custom task ID")
    context: Dict[str, Any] = Field(default_factory=dict, description="Additional context")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Task parameters")
    timeout: int = Field(default=300, description="Task timeout in seconds")


class TaskResponse(BaseModel):
    """Task execution response."""
    task_id: str = Field(description="Task ID")
    success: bool = Field(description="Success flag")
    result: Any = Field(default=None, description="Task result")
    error: Optional[str] = Field(default=None, description="Error message")
    execution_time: float = Field(description="Execution time in seconds")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class AgentInfo(BaseModel):
    """Agent information."""
    name: str = Field(description="Agent name")
    type: str = Field(description="Agent type")
    status: str = Field(description="Agent status")
    capabilities: List[str] = Field(description="Agent capabilities")
    tools: List[str] = Field(description="Available tools")
    last_seen: datetime = Field(description="Last seen timestamp")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MemoryRequest(BaseModel):
    """Memory storage request."""
    agent_id: str = Field(description="Agent ID")
    content: str = Field(description="Memory content")
    memory_type: str = Field(default="episodic", description="Memory type")
    task_id: Optional[str] = Field(default=None, description="Associated task ID")
    importance_score: Optional[float] = Field(default=None, description="Importance score (0-1)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class MemorySearchRequest(BaseModel):
    """Memory search request."""
    query: str = Field(description="Search query")
    agent_id: Optional[str] = Field(default=None, description="Filter by agent ID")
    memory_types: Optional[List[str]] = Field(default=None, description="Filter by memory types")
    limit: int = Field(default=10, description="Maximum results")
    min_importance: float = Field(default=0.0, description="Minimum importance score")


class ToolExecutionRequest(BaseModel):
    """Tool execution request."""
    tool_name: str = Field(description="Tool name")
    action: str = Field(description="Action to perform")
    parameters: Dict[str, Any] = Field(description="Action parameters")
    agent_id: str = Field(default="api-user", description="Agent ID for execution")
    permissions: Optional[List[str]] = Field(default=None, description="Requested permissions")


class SystemStatus(BaseModel):
    """System status response."""
    status: str = Field(description="System status")
    version: str = Field(description="System version")
    uptime: float = Field(description="Uptime in seconds")
    agents_count: int = Field(description="Number of registered agents")
    tools_count: int = Field(description="Number of available tools")
    active_tasks: int = Field(description="Number of active tasks")
    memory_entries: int = Field(description="Number of memory entries")


# Global system components
nexus_system = {
    "config": None,
    "orchestrator": None,
    "a2a_bus": None,
    "memory_service": None,
    "mcp_gateway": None,
    "chain_of_custody": None,
    "initialized": False,
    "startup_time": datetime.utcnow()
}


async def get_nexus_system():
    """Dependency to get initialized Nexus system."""
    if not nexus_system["initialized"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Nexus system not initialized"
        )
    return nexus_system


# Create FastAPI app
app = FastAPI(
    title="Nexus AI Engine API",
    description="Advanced Multi-Agent System REST API",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize Nexus system on startup."""
    try:
        logger.info("Initializing Nexus API system...")
        
        # Load configuration
        nexus_system["config"] = get_config()
        
        # Initialize components
        nexus_system["a2a_bus"] = A2ABus()
        await nexus_system["a2a_bus"].initialize()
        
        nexus_system["memory_service"] = MemoryService()
        await nexus_system["memory_service"].initialize()
        
        nexus_system["mcp_gateway"] = MCPGateway()
        await nexus_system["mcp_gateway"].initialize()
        
        nexus_system["chain_of_custody"] = ChainOfCustody()
        await nexus_system["chain_of_custody"].initialize()
        
        nexus_system["orchestrator"] = OrchestratorAgent()
        nexus_system["orchestrator"].a2a_bus = nexus_system["a2a_bus"]
        nexus_system["orchestrator"].memory_service = nexus_system["memory_service"]
        nexus_system["orchestrator"].mcp_gateway = nexus_system["mcp_gateway"]
        nexus_system["orchestrator"].chain_of_custody = nexus_system["chain_of_custody"]
        
        await nexus_system["orchestrator"].initialize()
        
        nexus_system["initialized"] = True
        logger.info("Nexus API system initialized successfully")
        
    except Exception as e:
        logger.error(f"Nexus API system initialization failed: {str(e)}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown Nexus system."""
    try:
        logger.info("Shutting down Nexus API system...")
        
        if nexus_system["orchestrator"]:
            await nexus_system["orchestrator"].shutdown()
        if nexus_system["mcp_gateway"]:
            await nexus_system["mcp_gateway"].shutdown()
        if nexus_system["memory_service"]:
            await nexus_system["memory_service"].shutdown()
        if nexus_system["a2a_bus"]:
            await nexus_system["a2a_bus"].shutdown()
        
        logger.info("Nexus API system shutdown completed")
        
    except Exception as e:
        logger.error(f"Nexus API system shutdown failed: {str(e)}")


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy" if nexus_system["initialized"] else "initializing",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "2.0.0"
    }


# System status endpoint
@app.get("/status", response_model=SystemStatus)
async def get_system_status(system = Depends(get_nexus_system)):
    """Get comprehensive system status."""
    try:
        # Get agents count
        agents = await system["a2a_bus"].discover_agents()
        agents_count = len(agents)
        
        # Get tools count
        tools = await system["mcp_gateway"].discover_tools()
        tools_count = len(tools)
        
        # Calculate uptime
        uptime = (datetime.utcnow() - nexus_system["startup_time"]).total_seconds()
        
        return SystemStatus(
            status="operational",
            version="2.0.0",
            uptime=uptime,
            agents_count=agents_count,
            tools_count=tools_count,
            active_tasks=0,  # Would track active tasks
            memory_entries=0  # Would query memory service
        )
        
    except Exception as e:
        logger.error(f"Status check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Status check failed: {str(e)}"
        )


# Task execution endpoints
@app.post("/tasks/execute", response_model=TaskResponse)
async def execute_task(
    request: TaskRequest,
    background_tasks: BackgroundTasks,
    system = Depends(get_nexus_system)
):
    """Execute a task using the orchestrator."""
    try:
        # Generate task ID if not provided
        task_id = request.task_id or f"api-{uuid.uuid4()}"
        
        # Create task context
        task_context = TaskContext(
            task_id=task_id,
            prompt=request.prompt,
            parameters=request.parameters,
            context=request.context
        )
        
        logger.info(f"Executing task via API: {task_id}")
        
        # Execute task
        result = await system["orchestrator"].execute_task(task_context)
        
        return TaskResponse(
            task_id=result.task_id,
            success=result.success,
            result=result.result,
            error=result.error,
            execution_time=result.execution_time,
            metadata=result.metadata or {}
        )
        
    except Exception as e:
        logger.error(f"Task execution failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Task execution failed: {str(e)}"
        )


@app.get("/tasks/{task_id}/trace")
async def get_task_trace(task_id: str, system = Depends(get_nexus_system)):
    """Get chain of custody trace for a task."""
    try:
        trace_data = await system["chain_of_custody"].trace_task(task_id)
        
        if "error" in trace_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=trace_data["error"]
            )
        
        return trace_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Task trace failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Task trace failed: {str(e)}"
        )


# Agent management endpoints
@app.get("/agents", response_model=List[AgentInfo])
async def list_agents(system = Depends(get_nexus_system)):
    """List all registered agents."""
    try:
        agents = await system["a2a_bus"].discover_agents()
        
        return [
            AgentInfo(
                name=agent.name,
                type=agent.type,
                status=agent.status,
                capabilities=agent.capabilities,
                tools=agent.tools,
                last_seen=agent.last_seen,
                metadata=agent.metadata
            )
            for agent in agents
        ]
        
    except Exception as e:
        logger.error(f"Agent listing failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent listing failed: {str(e)}"
        )


@app.get("/agents/{agent_name}", response_model=AgentInfo)
async def get_agent_status(agent_name: str, system = Depends(get_nexus_system)):
    """Get detailed status of a specific agent."""
    try:
        agent_info = await system["a2a_bus"].get_agent_status(agent_name)
        
        if not agent_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Agent '{agent_name}' not found"
            )
        
        return AgentInfo(
            name=agent_info.name,
            type=agent_info.type,
            status=agent_info.status,
            capabilities=agent_info.capabilities,
            tools=agent_info.tools,
            last_seen=agent_info.last_seen,
            metadata=agent_info.metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Agent status check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent status check failed: {str(e)}"
        )


@app.get("/agents/{agent_name}/trace")
async def get_agent_trace(
    agent_name: str,
    task_id: Optional[str] = None,
    system = Depends(get_nexus_system)
):
    """Get trace of actions by a specific agent."""
    try:
        trace_data = await system["chain_of_custody"].trace_agent_actions(
            agent_name=agent_name,
            task_id=task_id
        )
        
        return trace_data
        
    except Exception as e:
        logger.error(f"Agent trace failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent trace failed: {str(e)}"
        )


# Memory management endpoints
@app.post("/memory/store")
async def store_memory(request: MemoryRequest, system = Depends(get_nexus_system)):
    """Store a memory entry."""
    try:
        # Validate memory type
        try:
            memory_type = MemoryType(request.memory_type)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid memory type: {request.memory_type}"
            )
        
        memory_id = await system["memory_service"].store_memory(
            agent_id=request.agent_id,
            content=request.content,
            memory_type=memory_type,
            task_id=request.task_id,
            metadata=request.metadata,
            importance_score=request.importance_score
        )
        
        return {"memory_id": memory_id, "status": "stored"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Memory storage failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Memory storage failed: {str(e)}"
        )


@app.post("/memory/search")
async def search_memories(request: MemorySearchRequest, system = Depends(get_nexus_system)):
    """Search memories."""
    try:
        # Convert memory types
        memory_types = None
        if request.memory_types:
            try:
                memory_types = [MemoryType(mt) for mt in request.memory_types]
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid memory type: {str(e)}"
                )
        
        memories = await system["memory_service"].retrieve_memories(
            query=request.query,
            agent_id=request.agent_id,
            memory_types=memory_types,
            limit=request.limit,
            min_importance=request.min_importance
        )
        
        return {"memories": memories, "count": len(memories)}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Memory search failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Memory search failed: {str(e)}"
        )


@app.get("/memory/agent/{agent_id}")
async def get_agent_memories(
    agent_id: str,
    memory_type: Optional[str] = None,
    limit: int = 100,
    system = Depends(get_nexus_system)
):
    """Get all memories for an agent."""
    try:
        # Validate memory type if provided
        mem_type = None
        if memory_type:
            try:
                mem_type = MemoryType(memory_type)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid memory type: {memory_type}"
                )
        
        memories = await system["memory_service"].get_agent_memories(
            agent_id=agent_id,
            memory_type=mem_type,
            limit=limit
        )
        
        return {"memories": memories, "count": len(memories)}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Agent memories retrieval failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent memories retrieval failed: {str(e)}"
        )


# Tool management endpoints
@app.get("/tools")
async def list_tools(system = Depends(get_nexus_system)):
    """List available tools."""
    try:
        tools = await system["mcp_gateway"].discover_tools()
        
        return {
            "tools": [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "version": tool.version,
                    "actions": tool.actions,
                    "permissions_required": [p.value for p in tool.permissions_required],
                    "resource_types": [rt.value for rt in tool.resource_types],
                    "enabled": tool.enabled
                }
                for tool in tools
            ],
            "count": len(tools)
        }
        
    except Exception as e:
        logger.error(f"Tool listing failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tool listing failed: {str(e)}"
        )


@app.get("/tools/{tool_name}/schema")
async def get_tool_schema(tool_name: str, system = Depends(get_nexus_system)):
    """Get tool schema."""
    try:
        schema = await system["mcp_gateway"].get_tool_schema(tool_name)
        return schema
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Tool schema retrieval failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tool schema retrieval failed: {str(e)}"
        )


@app.post("/tools/execute")
async def execute_tool(request: ToolExecutionRequest, system = Depends(get_nexus_system)):
    """Execute a tool action."""
    try:
        # Convert permissions
        permissions = None
        if request.permissions:
            try:
                permissions = [MCPPermission(p) for p in request.permissions]
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid permission: {str(e)}"
                )
        
        result = await system["mcp_gateway"].execute_tool(
            tool_name=request.tool_name,
            action=request.action,
            parameters=request.parameters,
            agent_id=request.agent_id,
            permissions=permissions
        )
        
        return {"result": result, "status": "completed"}
        
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Tool execution failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tool execution failed: {str(e)}"
        )


# WebSocket endpoint for real-time updates (optional)
@app.websocket("/ws")
async def websocket_endpoint(websocket):
    """WebSocket endpoint for real-time updates."""
    await websocket.accept()
    
    try:
        while True:
            # This would implement real-time updates
            # For now, just keep the connection alive
            await asyncio.sleep(30)
            await websocket.send_json({"type": "heartbeat", "timestamp": datetime.utcnow().isoformat()})
            
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
    finally:
        await websocket.close()


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "nexus.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
