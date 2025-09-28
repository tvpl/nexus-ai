"""
Classe base para conectores de LLM.

Este módulo define a interface comum que todos os conectores de IA devem implementar,
garantindo consistência e intercambiabilidade entre diferentes provedores.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)


class BaseLLMConnector(ABC):
    """
    Classe base abstrata para conectores de LLM.
    
    Esta classe define a interface comum que todos os conectores devem implementar.
    Ela utiliza o padrão Strategy para permitir que diferentes provedores de IA
    sejam usados de forma intercambiável.
    
    Attributes:
        name (str): Nome do conector
        config (Dict): Configuração específica do conector
    """
    
    def __init__(self, name: str, config: Dict[str, Any] = None):
        """
        Inicializa o conector base.
        
        Args:
            name (str): Nome identificador do conector
            config (Dict): Configuração específica do conector
        """
        self.name = name
        self.config = config or {}
        self._validate_config()
        
        logger.info(f"Conector '{self.name}' inicializado")
    
    @abstractmethod
    def _validate_config(self):
        """
        Valida a configuração específica do conector.
        
        Este método deve ser implementado por cada conector para validar
        suas configurações específicas (chaves de API, URLs, etc.).
        
        Raises:
            ValueError: Se a configuração for inválida
        """
        pass
    
    @abstractmethod
    def invoke(self, prompt: str, model: str = None, **kwargs) -> str:
        """
        Invoca o modelo de linguagem com o prompt fornecido.
        
        Este é o método principal que cada conector deve implementar.
        Ele deve lidar com a comunicação com a API do provedor específico.
        
        Args:
            prompt (str): Prompt para o modelo
            model (str): Nome do modelo específico (opcional)
            **kwargs: Parâmetros adicionais específicos do modelo
            
        Returns:
            str: Resposta do modelo de linguagem
            
        Raises:
            Exception: Se houver erro na comunicação com a API
        """
        pass
    
    @abstractmethod
    def get_available_models(self) -> List[str]:
        """
        Retorna lista de modelos disponíveis no provedor.
        
        Returns:
            List[str]: Lista de nomes de modelos disponíveis
        """
        pass
    
    def test_connection(self) -> bool:
        """
        Testa a conexão com o provedor de IA.
        
        Este método pode ser sobrescrito por conectores específicos
        para implementar testes de conectividade mais sofisticados.
        
        Returns:
            bool: True se a conexão estiver funcionando
        """
        try:
            # Teste básico com prompt simples
            response = self.invoke("Test", model=None)
            return bool(response)
        except Exception as e:
            logger.error(f"Teste de conexão falhou para '{self.name}': {str(e)}")
            return False
    
    def get_connector_info(self) -> Dict[str, Any]:
        """
        Retorna informações sobre o conector.
        
        Returns:
            Dict: Informações do conector
        """
        return {
            'name': self.name,
            'type': self.__class__.__name__,
            'config_keys': list(self.config.keys()),
            'available_models': self.get_available_models()
        }
    
    def __str__(self) -> str:
        """Representação string do conector."""
        return f"{self.__class__.__name__}(name='{self.name}')"
    
    def __repr__(self) -> str:
        """Representação detalhada do conector."""
        return f"{self.__class__.__name__}(name='{self.name}', config={list(self.config.keys())})"


class LLMResponse:
    """
    Classe para encapsular respostas de LLM com metadados.
    
    Esta classe pode ser usada por conectores que precisam retornar
    informações adicionais além do texto da resposta.
    
    Attributes:
        content (str): Conteúdo da resposta
        model (str): Modelo usado para gerar a resposta
        usage (Dict): Informações de uso (tokens, custo, etc.)
        metadata (Dict): Metadados adicionais
    """
    
    def __init__(self, content: str, model: str = None, usage: Dict[str, Any] = None, 
                 metadata: Dict[str, Any] = None):
        """
        Inicializa a resposta do LLM.
        
        Args:
            content (str): Conteúdo da resposta
            model (str): Modelo usado
            usage (Dict): Informações de uso
            metadata (Dict): Metadados adicionais
        """
        self.content = content
        self.model = model
        self.usage = usage or {}
        self.metadata = metadata or {}
    
    def __str__(self) -> str:
        """Retorna o conteúdo da resposta."""
        return self.content
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Converte a resposta para dicionário.
        
        Returns:
            Dict: Representação em dicionário
        """
        return {
            'content': self.content,
            'model': self.model,
            'usage': self.usage,
            'metadata': self.metadata
        }
