"""
Advanced CLI for Nexus AI Engine 2.0

This module provides a comprehensive command-line interface for managing
and interacting with the Nexus multi-agent system.
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import click
import yaml
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.syntax import Syntax
from rich.tree import Tree
import structlog

from ..core.config import get_config, NexusConfig
from ..core.orchestrator import OrchestratorAgent
from ..communication.a2a_bus import A2ABus
from ..memory.service import MemoryService
from ..tools.gateway import MCPGateway
from ..patterns.chain_of_custody import ChainOfCustody


logger = structlog.get_logger(__name__)
console = Console()


class NexusCLI:
    """Main CLI class for Nexus AI Engine."""
    
    def __init__(self):
        """Initialize CLI."""
        self.config: Optional[NexusConfig] = None
        self.orchestrator: Optional[OrchestratorAgent] = None
        self.a2a_bus: Optional[A2ABus] = None
        self.memory_service: Optional[MemoryService] = None
        self.mcp_gateway: Optional[MCPGateway] = None
        self.chain_of_custody: Optional[ChainOfCustody] = None
        self.initialized = False
    
    async def initialize(self, config_path: Optional[str] = None) -> None:
        """Initialize Nexus system."""
        try:
            # Load configuration
            if config_path:
                self.config = NexusConfig.from_file(config_path)
            else:
                self.config = get_config()
            
            # Initialize components
            self.a2a_bus = A2ABus()
            await self.a2a_bus.initialize()
            
            self.memory_service = MemoryService()
            await self.memory_service.initialize()
            
            self.mcp_gateway = MCPGateway()
            await self.mcp_gateway.initialize()
            
            self.chain_of_custody = ChainOfCustody()
            await self.chain_of_custody.initialize()
            
            self.orchestrator = OrchestratorAgent()
            self.orchestrator.a2a_bus = self.a2a_bus
            self.orchestrator.memory_service = self.memory_service
            self.orchestrator.mcp_gateway = self.mcp_gateway
            self.orchestrator.chain_of_custody = self.chain_of_custody
            
            await self.orchestrator.initialize()
            
            self.initialized = True
            console.print("✅ Nexus AI Engine initialized successfully", style="green")
            
        except Exception as e:
            console.print(f"❌ Initialization failed: {str(e)}", style="red")
            raise
    
    async def shutdown(self) -> None:
        """Shutdown Nexus system."""
        if self.orchestrator:
            await self.orchestrator.shutdown()
        if self.mcp_gateway:
            await self.mcp_gateway.shutdown()
        if self.memory_service:
            await self.memory_service.shutdown()
        if self.a2a_bus:
            await self.a2a_bus.shutdown()
        
        console.print("✅ Nexus AI Engine shutdown completed", style="green")


# Global CLI instance
cli_instance = NexusCLI()


@click.group()
@click.option('--config', '-c', help='Configuration file path')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.pass_context
def nexus(ctx, config, verbose):
    """Nexus AI Engine - Advanced Multi-Agent System"""
    ctx.ensure_object(dict)
    ctx.obj['config'] = config
    ctx.obj['verbose'] = verbose
    
    if verbose:
        structlog.configure(level="DEBUG")


@nexus.command()
@click.pass_context
def init(ctx):
    """Initialize Nexus system"""
    async def _init():
        await cli_instance.initialize(ctx.obj.get('config'))
    
    asyncio.run(_init())


@nexus.command()
@click.argument('prompt')
@click.option('--task-id', help='Custom task ID')
@click.option('--context', help='Additional context (JSON)')
@click.option('--timeout', default=300, help='Task timeout in seconds')
@click.pass_context
def execute(ctx, prompt, task_id, context, timeout):
    """Execute a task using the orchestrator"""
    async def _execute():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        # Parse context
        task_context = {}
        if context:
            try:
                task_context = json.loads(context)
            except json.JSONDecodeError:
                console.print("❌ Invalid JSON context", style="red")
                return
        
        # Create task context
        from ..agents.base import TaskContext
        
        task_ctx = TaskContext(
            task_id=task_id or f"cli-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            prompt=prompt,
            context=task_context
        )
        
        console.print(f"🚀 Executing task: {task_ctx.task_id}")
        console.print(f"📝 Prompt: {prompt}")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Executing...", total=None)
            
            try:
                result = await cli_instance.orchestrator.execute_task(task_ctx)
                
                progress.update(task, description="Completed")
                
                # Display result
                if result.success:
                    console.print("✅ Task completed successfully", style="green")
                    
                    # Create result panel
                    result_content = json.dumps(result.result, indent=2) if result.result else "No result data"
                    panel = Panel(
                        result_content,
                        title="Task Result",
                        border_style="green"
                    )
                    console.print(panel)
                    
                    console.print(f"⏱️  Execution time: {result.execution_time:.2f}s")
                    
                else:
                    console.print("❌ Task failed", style="red")
                    console.print(f"Error: {result.error}")
                
            except Exception as e:
                progress.update(task, description="Failed")
                console.print(f"❌ Task execution failed: {str(e)}", style="red")
    
    asyncio.run(_execute())


@nexus.group()
def agents():
    """Agent management commands"""
    pass


@agents.command()
@click.pass_context
def list(ctx):
    """List all registered agents"""
    async def _list():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        agents = await cli_instance.a2a_bus.discover_agents()
        
        if not agents:
            console.print("No agents registered", style="yellow")
            return
        
        table = Table(title="Registered Agents")
        table.add_column("Name", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Status", style="green")
        table.add_column("Capabilities", style="blue")
        table.add_column("Tools", style="yellow")
        table.add_column("Last Seen", style="dim")
        
        for agent in agents:
            capabilities = ", ".join(agent.capabilities) if agent.capabilities else "None"
            tools = ", ".join(agent.tools) if agent.tools else "None"
            
            table.add_row(
                agent.name,
                agent.type,
                agent.status,
                capabilities,
                tools,
                agent.last_seen.strftime("%Y-%m-%d %H:%M:%S")
            )
        
        console.print(table)
    
    asyncio.run(_list())


@agents.command()
@click.argument('agent_name')
@click.pass_context
def status(ctx, agent_name):
    """Get detailed status of an agent"""
    async def _status():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        agent_info = await cli_instance.a2a_bus.get_agent_status(agent_name)
        
        if not agent_info:
            console.print(f"Agent '{agent_name}' not found", style="red")
            return
        
        # Create status panel
        status_data = {
            "Name": agent_info.name,
            "Type": agent_info.type,
            "Status": agent_info.status,
            "Capabilities": agent_info.capabilities,
            "Tools": agent_info.tools,
            "Last Seen": agent_info.last_seen.isoformat(),
            "Metadata": agent_info.metadata
        }
        
        status_json = json.dumps(status_data, indent=2)
        syntax = Syntax(status_json, "json", theme="monokai", line_numbers=True)
        
        panel = Panel(
            syntax,
            title=f"Agent Status: {agent_name}",
            border_style="blue"
        )
        console.print(panel)
    
    asyncio.run(_status())


@nexus.group()
def memory():
    """Memory management commands"""
    pass


@memory.command()
@click.argument('agent_id')
@click.argument('content')
@click.option('--type', 'memory_type', default='episodic', help='Memory type')
@click.option('--importance', type=float, help='Importance score (0-1)')
@click.pass_context
def store(ctx, agent_id, content, memory_type, importance):
    """Store a memory entry"""
    async def _store():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        from ..memory.service import MemoryType
        
        try:
            mem_type = MemoryType(memory_type)
        except ValueError:
            console.print(f"Invalid memory type: {memory_type}", style="red")
            return
        
        memory_id = await cli_instance.memory_service.store_memory(
            agent_id=agent_id,
            content=content,
            memory_type=mem_type,
            importance_score=importance
        )
        
        console.print(f"✅ Memory stored with ID: {memory_id}", style="green")
    
    asyncio.run(_store())


@memory.command()
@click.argument('query')
@click.option('--agent-id', help='Filter by agent ID')
@click.option('--limit', default=10, help='Maximum results')
@click.pass_context
def search(ctx, query, agent_id, limit):
    """Search memories"""
    async def _search():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        memories = await cli_instance.memory_service.retrieve_memories(
            query=query,
            agent_id=agent_id,
            limit=limit
        )
        
        if not memories:
            console.print("No memories found", style="yellow")
            return
        
        table = Table(title=f"Memory Search Results: '{query}'")
        table.add_column("ID", style="dim")
        table.add_column("Content", style="cyan")
        table.add_column("Similarity", style="green")
        table.add_column("Importance", style="yellow")
        table.add_column("Type", style="magenta")
        
        for memory in memories:
            content_preview = memory["content"][:100] + "..." if len(memory["content"]) > 100 else memory["content"]
            
            table.add_row(
                memory["id"][:8],
                content_preview,
                f"{memory['similarity']:.3f}",
                f"{memory['importance_score']:.3f}",
                memory["metadata"].get("memory_type", "unknown")
            )
        
        console.print(table)
    
    asyncio.run(_search())


@nexus.group()
def tools():
    """Tool management commands"""
    pass


@tools.command()
@click.pass_context
def list(ctx):
    """List available tools"""
    async def _list():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        tools = await cli_instance.mcp_gateway.discover_tools()
        
        if not tools:
            console.print("No tools available", style="yellow")
            return
        
        table = Table(title="Available Tools")
        table.add_column("Name", style="cyan")
        table.add_column("Description", style="white")
        table.add_column("Version", style="dim")
        table.add_column("Actions", style="green")
        table.add_column("Permissions", style="yellow")
        
        for tool in tools:
            actions = ", ".join(tool.actions)
            permissions = ", ".join([p.value for p in tool.permissions_required])
            
            table.add_row(
                tool.name,
                tool.description,
                tool.version,
                actions,
                permissions
            )
        
        console.print(table)
    
    asyncio.run(_list())


@tools.command()
@click.argument('tool_name')
@click.pass_context
def schema(ctx, tool_name):
    """Get tool schema"""
    async def _schema():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        try:
            schema = await cli_instance.mcp_gateway.get_tool_schema(tool_name)
            
            schema_json = json.dumps(schema, indent=2)
            syntax = Syntax(schema_json, "json", theme="monokai", line_numbers=True)
            
            panel = Panel(
                syntax,
                title=f"Tool Schema: {tool_name}",
                border_style="blue"
            )
            console.print(panel)
            
        except ValueError as e:
            console.print(f"❌ {str(e)}", style="red")
    
    asyncio.run(_schema())


@tools.command()
@click.argument('tool_name')
@click.argument('action')
@click.argument('parameters')
@click.option('--agent-id', default='cli-user', help='Agent ID for execution')
@click.pass_context
def execute(ctx, tool_name, action, parameters, agent_id):
    """Execute a tool action"""
    async def _execute():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        try:
            params = json.loads(parameters)
        except json.JSONDecodeError:
            console.print("❌ Invalid JSON parameters", style="red")
            return
        
        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                task = progress.add_task("Executing tool...", total=None)
                
                result = await cli_instance.mcp_gateway.execute_tool(
                    tool_name=tool_name,
                    action=action,
                    parameters=params,
                    agent_id=agent_id
                )
                
                progress.update(task, description="Completed")
            
            # Display result
            result_json = json.dumps(result, indent=2)
            syntax = Syntax(result_json, "json", theme="monokai", line_numbers=True)
            
            panel = Panel(
                syntax,
                title=f"Tool Execution Result: {tool_name}.{action}",
                border_style="green"
            )
            console.print(panel)
            
        except Exception as e:
            console.print(f"❌ Tool execution failed: {str(e)}", style="red")
    
    asyncio.run(_execute())


@nexus.group()
def trace():
    """Chain of custody and tracing commands"""
    pass


@trace.command()
@click.argument('task_id')
@click.pass_context
def task(ctx, task_id):
    """Trace a specific task"""
    async def _trace():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        trace_data = await cli_instance.chain_of_custody.trace_task(task_id)
        
        if "error" in trace_data:
            console.print(f"❌ {trace_data['error']}", style="red")
            return
        
        # Create trace tree
        tree = Tree(f"Task Trace: {task_id}")
        
        # Add summary
        summary_node = tree.add("📊 Summary")
        summary_node.add(f"Total Entries: {trace_data['total_entries']}")
        summary_node.add(f"Agents Involved: {', '.join(trace_data['agents_involved'])}")
        summary_node.add(f"Duration: {trace_data['total_duration']:.2f}s" if trace_data['total_duration'] else "Duration: N/A")
        
        # Add timeline
        timeline_node = tree.add("⏱️ Timeline")
        for entry in trace_data['timeline']:
            entry_text = f"[{entry['timestamp']}] {entry['agent']} - {entry['action']}"
            if entry['execution_time']:
                entry_text += f" ({entry['execution_time']:.2f}s)"
            
            entry_node = timeline_node.add(entry_text)
            entry_node.add(f"Reasoning: {entry['reasoning']}")
        
        console.print(tree)
    
    asyncio.run(_trace())


@trace.command()
@click.argument('agent_name')
@click.option('--task-id', help='Filter by task ID')
@click.pass_context
def agent(ctx, agent_name, task_id):
    """Trace actions by a specific agent"""
    async def _trace():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        trace_data = await cli_instance.chain_of_custody.trace_agent_actions(
            agent_name=agent_name,
            task_id=task_id
        )
        
        if not trace_data['actions']:
            console.print(f"No actions found for agent: {agent_name}", style="yellow")
            return
        
        table = Table(title=f"Agent Actions: {agent_name}")
        table.add_column("Timestamp", style="dim")
        table.add_column("Task ID", style="cyan")
        table.add_column("Action", style="green")
        table.add_column("Reasoning", style="white")
        table.add_column("Time", style="yellow")
        
        for action in trace_data['actions']:
            execution_time = f"{action['execution_time']:.2f}s" if action['execution_time'] else "N/A"
            
            table.add_row(
                action['timestamp'][:19],  # Remove microseconds
                action['task_id'][:12] + "...",  # Truncate task ID
                action['action'],
                action['reasoning'][:50] + "..." if len(action['reasoning']) > 50 else action['reasoning'],
                execution_time
            )
        
        console.print(table)
    
    asyncio.run(_trace())


@nexus.command()
@click.pass_context
def status(ctx):
    """Show system status"""
    async def _status():
        if not cli_instance.initialized:
            await cli_instance.initialize(ctx.obj.get('config'))
        
        # Get system status
        agents = await cli_instance.a2a_bus.discover_agents()
        tools = await cli_instance.mcp_gateway.discover_tools()
        
        # Create status panel
        status_tree = Tree("🚀 Nexus AI Engine Status")
        
        # System info
        system_node = status_tree.add("🖥️ System")
        system_node.add(f"Initialized: ✅")
        system_node.add(f"Config: {cli_instance.config.environment}")
        
        # Agents
        agents_node = status_tree.add(f"🤖 Agents ({len(agents)})")
        for agent in agents[:5]:  # Show first 5
            agents_node.add(f"{agent.name} ({agent.type}) - {agent.status}")
        if len(agents) > 5:
            agents_node.add(f"... and {len(agents) - 5} more")
        
        # Tools
        tools_node = status_tree.add(f"🔧 Tools ({len(tools)})")
        for tool in tools[:5]:  # Show first 5
            tools_node.add(f"{tool.name} v{tool.version}")
        if len(tools) > 5:
            tools_node.add(f"... and {len(tools) - 5} more")
        
        # Memory
        memory_node = status_tree.add("🧠 Memory Service")
        memory_node.add("Status: ✅ Active")
        
        # MCP Gateway
        mcp_node = status_tree.add("🌐 MCP Gateway")
        mcp_node.add("Status: ✅ Active")
        
        console.print(status_tree)
    
    asyncio.run(_status())


@nexus.command()
@click.pass_context
def shutdown(ctx):
    """Shutdown Nexus system"""
    async def _shutdown():
        if cli_instance.initialized:
            await cli_instance.shutdown()
        else:
            console.print("System not initialized", style="yellow")
    
    asyncio.run(_shutdown())


if __name__ == '__main__':
    nexus()
