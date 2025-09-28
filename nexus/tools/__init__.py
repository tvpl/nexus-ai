"""
Sistema de ferramentas (tools) do Nexus.

Este módulo contém o sistema de ferramentas modulares que permite
aos agentes interagir com sistemas externos e executar tarefas específicas.
"""

from .base_tool import BaseTool, ToolResult, ToolError
from .registry import ToolRegistry, get_tool_registry

__all__ = [
    'BaseTool',
    'ToolResult', 
    'ToolError',
    'ToolRegistry',
    'get_tool_registry'
]
