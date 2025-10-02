"""
Nexus AI Engine 2.0

Advanced Multi-Agent AI Framework with A2A Communication and MCP Integration.
"""

__version__ = "2.0.0"
__author__ = "Nexus AI Team"
__email__ = "team@nexus-ai.dev"

from .core.orchestrator import OrchestratorAgent
from .core.config import NexusConfig
from .agents.base import BaseAgent
from .communication.a2a_bus import A2ABus
from .memory.service import MemoryService
from .tools.gateway import MCPGateway

__all__ = [
    "OrchestratorAgent",
    "NexusConfig", 
    "BaseAgent",
    "A2ABus",
    "MemoryService",
    "MCPGateway",
]
