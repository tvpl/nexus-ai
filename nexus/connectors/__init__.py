"""
Módulo de conectores para APIs de IA.

Este módulo contém as implementações dos conectores para diferentes
provedores de IA (OpenAI, Ollama, Anthropic, etc.).
"""

from .base_connector import BaseLLMConnector
from .openai_connector import OpenAIConnector
from .ollama_connector import OllamaConnector

__all__ = [
    'BaseLLMConnector',
    'OpenAIConnector', 
    'OllamaConnector'
]
