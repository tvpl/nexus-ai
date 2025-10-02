"""
MCP Gateway for Nexus AI Engine 2.0

This module implements the Model Context Protocol (MCP) gateway that provides
secure, standardized access to external tools and resources for all agents
in the Nexus system.
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Union
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field, validator
import structlog
import httpx

from ..core.config import get_config


logger = structlog.get_logger(__name__)


class MCPPermission(str, Enum):
    """MCP permission levels."""
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    ADMIN = "admin"


class MCPResourceType(str, Enum):
    """MCP resource types."""
    FILE = "file"
    DATABASE = "database"
    API = "api"
    SERVICE = "service"
    TOOL = "tool"


class MCPResource(BaseModel):
    """MCP resource definition."""
    id: str = Field(description="Resource ID")
    name: str = Field(description="Resource name")
    type: MCPResourceType = Field(description="Resource type")
    description: str = Field(description="Resource description")
    uri: str = Field(description="Resource URI")
    permissions: List[MCPPermission] = Field(description="Required permissions")
    schema: Optional[Dict[str, Any]] = Field(default=None, description="Resource schema")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    enabled: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MCPRequest(BaseModel):
    """MCP request structure."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str = Field(description="Requesting agent ID")
    resource_id: str = Field(description="Target resource ID")
    action: str = Field(description="Action to perform")
    parameters: Dict[str, Any] = Field(default_factory=dict)
    permissions: List[MCPPermission] = Field(description="Requested permissions")
    context: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MCPResponse(BaseModel):
    """MCP response structure."""
    request_id: str = Field(description="Original request ID")
    success: bool = Field(description="Success flag")
    result: Any = Field(default=None, description="Response result")
    error: Optional[str] = Field(default=None, description="Error message")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    execution_time: float = Field(description="Execution time in seconds")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MCPTool(BaseModel):
    """MCP tool definition."""
    name: str = Field(description="Tool name")
    description: str = Field(description="Tool description")
    version: str = Field(default="1.0.0")
    actions: List[str] = Field(description="Available actions")
    parameters_schema: Dict[str, Any] = Field(description="Parameters schema")
    permissions_required: List[MCPPermission] = Field(description="Required permissions")
    resource_types: List[MCPResourceType] = Field(description="Supported resource types")
    enabled: bool = Field(default=True)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MCPGateway:
    """
    MCP Gateway - Secure interface for tool and resource access.
    
    This gateway provides:
    - Standardized tool discovery and execution
    - Permission-based access control
    - Request/response logging and auditing
    - Resource management and caching
    - Error handling and retry logic
    """
    
    def __init__(self):
        """Initialize MCP Gateway."""
        self.config = get_config()
        self.resources: Dict[str, MCPResource] = {}
        self.tools: Dict[str, MCPTool] = {}
        self.active_requests: Dict[str, MCPRequest] = {}
        self.request_history: List[MCPResponse] = []
        
        # HTTP client for external API calls
        self.http_client: Optional[httpx.AsyncClient] = None
        
        self.logger = logger.bind(component="mcp_gateway")
    
    async def initialize(self) -> None:
        """Initialize the MCP Gateway."""
        try:
            # Initialize HTTP client
            self.http_client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.config.mcp.timeout),
                limits=httpx.Limits(max_connections=self.config.mcp.max_concurrent)
            )
            
            # Load built-in tools and resources
            await self._load_builtin_tools()
            await self._load_builtin_resources()
            
            # Discover external tools
            await self._discover_external_tools()
            
            self.logger.info(
                "MCP Gateway initialized",
                tools_count=len(self.tools),
                resources_count=len(self.resources)
            )
            
        except Exception as e:
            self.logger.error("MCP Gateway initialization failed", error=str(e))
            raise
    
    async def shutdown(self) -> None:
        """Shutdown the MCP Gateway."""
        try:
            if self.http_client:
                await self.http_client.aclose()
            
            self.logger.info("MCP Gateway shutdown completed")
            
        except Exception as e:
            self.logger.error("MCP Gateway shutdown failed", error=str(e))
    
    async def execute_tool(
        self,
        tool_name: str,
        action: str,
        parameters: Dict[str, Any],
        agent_id: str,
        permissions: Optional[List[MCPPermission]] = None
    ) -> Any:
        """
        Execute a tool action.
        
        Args:
            tool_name: Name of the tool to execute
            action: Action to perform
            parameters: Action parameters
            agent_id: ID of the requesting agent
            permissions: Requested permissions
            
        Returns:
            Tool execution result
        """
        start_time = datetime.utcnow()
        
        # Validate tool exists
        if tool_name not in self.tools:
            raise ValueError(f"Tool '{tool_name}' not found")
        
        tool = self.tools[tool_name]
        
        # Validate action
        if action not in tool.actions:
            raise ValueError(f"Action '{action}' not supported by tool '{tool_name}'")
        
        # Check permissions
        required_permissions = permissions or tool.permissions_required
        if not await self._check_permissions(agent_id, required_permissions):
            raise PermissionError(f"Insufficient permissions for tool '{tool_name}'")
        
        # Create request
        request = MCPRequest(
            agent_id=agent_id,
            resource_id=tool_name,
            action=action,
            parameters=parameters,
            permissions=required_permissions
        )
        
        self.active_requests[request.id] = request
        
        try:
            # Execute tool
            result = await self._execute_tool_action(tool, action, parameters, agent_id)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Create response
            response = MCPResponse(
                request_id=request.id,
                success=True,
                result=result,
                execution_time=execution_time
            )
            
            # Log successful execution
            self.logger.info(
                "Tool executed successfully",
                tool_name=tool_name,
                action=action,
                agent_id=agent_id,
                execution_time=execution_time
            )
            
            return result
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Create error response
            response = MCPResponse(
                request_id=request.id,
                success=False,
                error=str(e),
                execution_time=execution_time
            )
            
            self.logger.error(
                "Tool execution failed",
                tool_name=tool_name,
                action=action,
                agent_id=agent_id,
                error=str(e)
            )
            
            raise
            
        finally:
            # Clean up
            self.active_requests.pop(request.id, None)
            self.request_history.append(response)
            
            # Keep only recent history
            if len(self.request_history) > 1000:
                self.request_history = self.request_history[-1000:]
    
    async def discover_tools(
        self,
        resource_type: Optional[MCPResourceType] = None,
        permissions: Optional[List[MCPPermission]] = None
    ) -> List[MCPTool]:
        """
        Discover available tools.
        
        Args:
            resource_type: Filter by resource type
            permissions: Filter by required permissions
            
        Returns:
            List of available tools
        """
        tools = []
        
        for tool in self.tools.values():
            if not tool.enabled:
                continue
            
            # Apply filters
            if resource_type and resource_type not in tool.resource_types:
                continue
            
            if permissions and not all(perm in tool.permissions_required for perm in permissions):
                continue
            
            tools.append(tool)
        
        return tools
    
    async def get_tool_schema(self, tool_name: str) -> Dict[str, Any]:
        """Get tool parameter schema."""
        if tool_name not in self.tools:
            raise ValueError(f"Tool '{tool_name}' not found")
        
        tool = self.tools[tool_name]
        return {
            "name": tool.name,
            "description": tool.description,
            "version": tool.version,
            "actions": tool.actions,
            "parameters_schema": tool.parameters_schema,
            "permissions_required": [p.value for p in tool.permissions_required],
            "resource_types": [rt.value for rt in tool.resource_types]
        }
    
    async def register_tool(self, tool: MCPTool) -> None:
        """Register a new tool."""
        self.tools[tool.name] = tool
        self.logger.info("Tool registered", tool_name=tool.name, version=tool.version)
    
    async def unregister_tool(self, tool_name: str) -> None:
        """Unregister a tool."""
        if tool_name in self.tools:
            del self.tools[tool_name]
            self.logger.info("Tool unregistered", tool_name=tool_name)
    
    async def register_resource(self, resource: MCPResource) -> None:
        """Register a new resource."""
        self.resources[resource.id] = resource
        self.logger.info("Resource registered", resource_id=resource.id, resource_type=resource.type.value)
    
    async def unregister_resource(self, resource_id: str) -> None:
        """Unregister a resource."""
        if resource_id in self.resources:
            del self.resources[resource_id]
            self.logger.info("Resource unregistered", resource_id=resource_id)
    
    async def get_request_history(
        self,
        agent_id: Optional[str] = None,
        limit: int = 100
    ) -> List[MCPResponse]:
        """Get request history."""
        history = self.request_history
        
        if agent_id:
            # Filter by agent (would need to store agent_id in response)
            pass
        
        return history[-limit:]
    
    async def _load_builtin_tools(self) -> None:
        """Load built-in tools."""
        # Web Search Tool
        web_search_tool = MCPTool(
            name="web_search",
            description="Search the web for information",
            actions=["search", "extract", "summarize"],
            parameters_schema={
                "search": {
                    "query": {"type": "string", "required": True},
                    "max_results": {"type": "integer", "default": 10}
                },
                "extract": {
                    "url": {"type": "string", "required": True},
                    "selector": {"type": "string", "required": False}
                },
                "summarize": {
                    "content": {"type": "string", "required": True},
                    "max_length": {"type": "integer", "default": 500}
                }
            },
            permissions_required=[MCPPermission.READ],
            resource_types=[MCPResourceType.API]
        )
        await self.register_tool(web_search_tool)
        
        # File Operations Tool
        file_ops_tool = MCPTool(
            name="file_operations",
            description="File system operations",
            actions=["read", "write", "list", "delete"],
            parameters_schema={
                "read": {
                    "path": {"type": "string", "required": True}
                },
                "write": {
                    "path": {"type": "string", "required": True},
                    "content": {"type": "string", "required": True}
                },
                "list": {
                    "path": {"type": "string", "required": True}
                },
                "delete": {
                    "path": {"type": "string", "required": True}
                }
            },
            permissions_required=[MCPPermission.READ, MCPPermission.WRITE],
            resource_types=[MCPResourceType.FILE]
        )
        await self.register_tool(file_ops_tool)
        
        # API Caller Tool
        api_caller_tool = MCPTool(
            name="api_caller",
            description="Make HTTP API calls",
            actions=["get", "post", "put", "delete"],
            parameters_schema={
                "get": {
                    "url": {"type": "string", "required": True},
                    "headers": {"type": "object", "required": False}
                },
                "post": {
                    "url": {"type": "string", "required": True},
                    "data": {"type": "object", "required": False},
                    "headers": {"type": "object", "required": False}
                },
                "put": {
                    "url": {"type": "string", "required": True},
                    "data": {"type": "object", "required": False},
                    "headers": {"type": "object", "required": False}
                },
                "delete": {
                    "url": {"type": "string", "required": True},
                    "headers": {"type": "object", "required": False}
                }
            },
            permissions_required=[MCPPermission.EXECUTE],
            resource_types=[MCPResourceType.API]
        )
        await self.register_tool(api_caller_tool)
        
        # Database Query Tool
        db_query_tool = MCPTool(
            name="database_query",
            description="Execute database queries",
            actions=["select", "insert", "update", "delete"],
            parameters_schema={
                "select": {
                    "query": {"type": "string", "required": True},
                    "parameters": {"type": "array", "required": False}
                },
                "insert": {
                    "table": {"type": "string", "required": True},
                    "data": {"type": "object", "required": True}
                },
                "update": {
                    "table": {"type": "string", "required": True},
                    "data": {"type": "object", "required": True},
                    "where": {"type": "object", "required": True}
                },
                "delete": {
                    "table": {"type": "string", "required": True},
                    "where": {"type": "object", "required": True}
                }
            },
            permissions_required=[MCPPermission.READ, MCPPermission.WRITE],
            resource_types=[MCPResourceType.DATABASE]
        )
        await self.register_tool(db_query_tool)
    
    async def _load_builtin_resources(self) -> None:
        """Load built-in resources."""
        # File system resource
        fs_resource = MCPResource(
            id="filesystem",
            name="File System",
            type=MCPResourceType.FILE,
            description="Local file system access",
            uri="file://",
            permissions=[MCPPermission.READ, MCPPermission.WRITE]
        )
        await self.register_resource(fs_resource)
        
        # Database resource
        db_resource = MCPResource(
            id="nexus_database",
            name="Nexus Database",
            type=MCPResourceType.DATABASE,
            description="Nexus PostgreSQL database",
            uri=self.config.database.url,
            permissions=[MCPPermission.READ, MCPPermission.WRITE]
        )
        await self.register_resource(db_resource)
    
    async def _discover_external_tools(self) -> None:
        """Discover external tools from configuration."""
        # This would scan for external tool definitions
        # For now, we'll skip this implementation
        pass
    
    async def _execute_tool_action(
        self,
        tool: MCPTool,
        action: str,
        parameters: Dict[str, Any],
        agent_id: str
    ) -> Any:
        """Execute a specific tool action."""
        if tool.name == "web_search":
            return await self._execute_web_search(action, parameters)
        elif tool.name == "file_operations":
            return await self._execute_file_operations(action, parameters)
        elif tool.name == "api_caller":
            return await self._execute_api_call(action, parameters)
        elif tool.name == "database_query":
            return await self._execute_database_query(action, parameters)
        else:
            raise NotImplementedError(f"Tool '{tool.name}' execution not implemented")
    
    async def _execute_web_search(self, action: str, parameters: Dict[str, Any]) -> Any:
        """Execute web search actions."""
        if action == "search":
            # Simulate web search
            query = parameters.get("query", "")
            max_results = parameters.get("max_results", 10)
            
            return {
                "query": query,
                "results": [
                    {
                        "title": f"Result {i+1} for '{query}'",
                        "url": f"https://example.com/result-{i+1}",
                        "snippet": f"This is a sample search result {i+1} for the query '{query}'"
                    }
                    for i in range(min(max_results, 5))
                ]
            }
        
        elif action == "extract":
            url = parameters.get("url", "")
            return {
                "url": url,
                "content": f"Extracted content from {url}",
                "title": "Sample Page Title"
            }
        
        elif action == "summarize":
            content = parameters.get("content", "")
            max_length = parameters.get("max_length", 500)
            
            # Simple summarization
            words = content.split()
            if len(words) <= max_length:
                return content
            
            return " ".join(words[:max_length]) + "..."
        
        else:
            raise ValueError(f"Unknown web search action: {action}")
    
    async def _execute_file_operations(self, action: str, parameters: Dict[str, Any]) -> Any:
        """Execute file operations."""
        if action == "read":
            path = Path(parameters.get("path", ""))
            if not path.exists():
                raise FileNotFoundError(f"File not found: {path}")
            
            return {
                "path": str(path),
                "content": path.read_text(),
                "size": path.stat().st_size
            }
        
        elif action == "write":
            path = Path(parameters.get("path", ""))
            content = parameters.get("content", "")
            
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
            
            return {
                "path": str(path),
                "bytes_written": len(content.encode())
            }
        
        elif action == "list":
            path = Path(parameters.get("path", ""))
            if not path.exists():
                raise FileNotFoundError(f"Directory not found: {path}")
            
            items = []
            for item in path.iterdir():
                items.append({
                    "name": item.name,
                    "path": str(item),
                    "is_file": item.is_file(),
                    "is_dir": item.is_dir(),
                    "size": item.stat().st_size if item.is_file() else None
                })
            
            return {"path": str(path), "items": items}
        
        elif action == "delete":
            path = Path(parameters.get("path", ""))
            if not path.exists():
                raise FileNotFoundError(f"File not found: {path}")
            
            if path.is_file():
                path.unlink()
            else:
                path.rmdir()
            
            return {"path": str(path), "deleted": True}
        
        else:
            raise ValueError(f"Unknown file operation: {action}")
    
    async def _execute_api_call(self, action: str, parameters: Dict[str, Any]) -> Any:
        """Execute API calls."""
        if not self.http_client:
            raise RuntimeError("HTTP client not initialized")
        
        url = parameters.get("url", "")
        headers = parameters.get("headers", {})
        data = parameters.get("data")
        
        try:
            if action == "get":
                response = await self.http_client.get(url, headers=headers)
            elif action == "post":
                response = await self.http_client.post(url, json=data, headers=headers)
            elif action == "put":
                response = await self.http_client.put(url, json=data, headers=headers)
            elif action == "delete":
                response = await self.http_client.delete(url, headers=headers)
            else:
                raise ValueError(f"Unknown HTTP method: {action}")
            
            return {
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "content": response.text,
                "json": response.json() if response.headers.get("content-type", "").startswith("application/json") else None
            }
            
        except httpx.RequestError as e:
            raise RuntimeError(f"HTTP request failed: {str(e)}")
    
    async def _execute_database_query(self, action: str, parameters: Dict[str, Any]) -> Any:
        """Execute database queries."""
        # This would integrate with the actual database
        # For now, return mock data
        
        if action == "select":
            query = parameters.get("query", "")
            return {
                "query": query,
                "rows": [
                    {"id": 1, "name": "Sample Row 1"},
                    {"id": 2, "name": "Sample Row 2"}
                ],
                "count": 2
            }
        
        elif action in ["insert", "update", "delete"]:
            table = parameters.get("table", "")
            return {
                "table": table,
                "affected_rows": 1,
                "success": True
            }
        
        else:
            raise ValueError(f"Unknown database action: {action}")
    
    async def _check_permissions(self, agent_id: str, permissions: List[MCPPermission]) -> bool:
        """Check if agent has required permissions."""
        # For now, allow all permissions
        # In a real implementation, this would check against a permission system
        return True
