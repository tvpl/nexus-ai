"""
Registry de conectores de IA.

Este módulo gerencia o registro e descoberta de conectores de IA,
permitindo fácil adição de novos provedores.
"""

from typing import Dict, Any, Type, List, Optional
import logging

from .base_connector import BaseLLMConnector
from .openai_connector import OpenAIConnector
from .ollama_connector import OllamaConnector

logger = logging.getLogger(__name__)


class ConnectorRegistry:
    """
    Registry para gerenciar conectores de IA.
    
    Esta classe implementa um padrão Registry para descoberta e instanciação
    de conectores de IA, facilitando a adição de novos provedores.
    
    Attributes:
        _connectors (Dict): Mapeamento de nomes para classes de conectores
        _instances (Dict): Instâncias ativas de conectores
    """
    
    def __init__(self):
        """Inicializa o registry com conectores padrão."""
        self._connectors: Dict[str, Type[BaseLLMConnector]] = {}
        self._instances: Dict[str, BaseLLMConnector] = {}
        
        # Registrar conectores padrão
        self._register_default_connectors()
    
    def _register_default_connectors(self):
        """Registra os conectores padrão do sistema."""
        self.register_connector('openai', OpenAIConnector)
        self.register_connector('ollama', OllamaConnector)
        
        logger.info("Conectores padrão registrados")
    
    def register_connector(self, name: str, connector_class: Type[BaseLLMConnector]):
        """
        Registra uma nova classe de conector.
        
        Args:
            name (str): Nome identificador do conector
            connector_class (Type): Classe do conector
            
        Raises:
            ValueError: Se o nome já estiver registrado ou a classe for inválida
        """
        if not issubclass(connector_class, BaseLLMConnector):
            raise ValueError(f"Classe {connector_class} deve herdar de BaseLLMConnector")
        
        if name in self._connectors:
            logger.warning(f"Conector '{name}' já registrado, sobrescrevendo")
        
        self._connectors[name] = connector_class
        logger.info(f"Conector '{name}' registrado: {connector_class.__name__}")
    
    def create_connector(self, name: str, config: Dict[str, Any] = None) -> BaseLLMConnector:
        """
        Cria uma instância de conector.
        
        Args:
            name (str): Nome do conector
            config (Dict): Configuração do conector
            
        Returns:
            BaseLLMConnector: Instância do conector
            
        Raises:
            ValueError: Se o conector não estiver registrado
        """
        if name not in self._connectors:
            available = list(self._connectors.keys())
            raise ValueError(f"Conector '{name}' não registrado. Disponíveis: {available}")
        
        connector_class = self._connectors[name]
        
        try:
            instance = connector_class(config or {})
            logger.info(f"Conector '{name}' criado com sucesso")
            return instance
            
        except Exception as e:
            logger.error(f"Erro ao criar conector '{name}': {str(e)}")
            raise
    
    def get_or_create_connector(self, name: str, config: Dict[str, Any] = None) -> BaseLLMConnector:
        """
        Obtém uma instância existente ou cria uma nova.
        
        Args:
            name (str): Nome do conector
            config (Dict): Configuração do conector
            
        Returns:
            BaseLLMConnector: Instância do conector
        """
        # Criar chave única baseada no nome e configuração
        config_key = self._generate_config_key(name, config or {})
        
        if config_key not in self._instances:
            self._instances[config_key] = self.create_connector(name, config)
        
        return self._instances[config_key]
    
    def _generate_config_key(self, name: str, config: Dict[str, Any]) -> str:
        """
        Gera uma chave única para a configuração.
        
        Args:
            name (str): Nome do conector
            config (Dict): Configuração
            
        Returns:
            str: Chave única
        """
        # Criar hash simples da configuração (excluindo chaves sensíveis)
        config_hash = hash(frozenset(
            (k, v) for k, v in config.items() 
            if k not in ['api_key', 'token', 'password']
        ))
        
        return f"{name}_{config_hash}"
    
    def get_available_connectors(self) -> List[str]:
        """
        Retorna lista de conectores disponíveis.
        
        Returns:
            List[str]: Nomes dos conectores registrados
        """
        return list(self._connectors.keys())
    
    def get_connector_info(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Obtém informações sobre um conector.
        
        Args:
            name (str): Nome do conector
            
        Returns:
            Optional[Dict]: Informações do conector ou None se não encontrado
        """
        if name not in self._connectors:
            return None
        
        connector_class = self._connectors[name]
        
        return {
            'name': name,
            'class': connector_class.__name__,
            'module': connector_class.__module__,
            'doc': connector_class.__doc__
        }
    
    def test_connector(self, name: str, config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Testa um conector específico.
        
        Args:
            name (str): Nome do conector
            config (Dict): Configuração do conector
            
        Returns:
            Dict: Resultado do teste
        """
        try:
            connector = self.create_connector(name, config)
            
            # Testar conexão
            connection_ok = connector.test_connection()
            
            # Obter modelos disponíveis
            try:
                models = connector.get_available_models()
            except Exception as e:
                models = f"Erro ao obter modelos: {str(e)}"
            
            return {
                'connector': name,
                'status': 'success' if connection_ok else 'connection_failed',
                'connection_test': connection_ok,
                'available_models': models,
                'info': connector.get_connector_info()
            }
            
        except Exception as e:
            return {
                'connector': name,
                'status': 'error',
                'error': str(e)
            }
    
    def test_all_connectors(self, configs: Dict[str, Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Testa todos os conectores registrados.
        
        Args:
            configs (Dict): Configurações por conector
            
        Returns:
            Dict: Resultados dos testes
        """
        configs = configs or {}
        results = {}
        
        for connector_name in self._connectors.keys():
            config = configs.get(connector_name, {})
            results[connector_name] = self.test_connector(connector_name, config)
        
        return results
    
    def clear_instances(self):
        """Remove todas as instâncias em cache."""
        self._instances.clear()
        logger.info("Cache de instâncias de conectores limpo")
    
    def unregister_connector(self, name: str):
        """
        Remove um conector do registry.
        
        Args:
            name (str): Nome do conector a ser removido
        """
        if name in self._connectors:
            del self._connectors[name]
            
            # Remover instâncias relacionadas
            keys_to_remove = [k for k in self._instances.keys() if k.startswith(f"{name}_")]
            for key in keys_to_remove:
                del self._instances[key]
            
            logger.info(f"Conector '{name}' removido do registry")
        else:
            logger.warning(f"Conector '{name}' não encontrado para remoção")
    
    def __len__(self) -> int:
        """Retorna o número de conectores registrados."""
        return len(self._connectors)
    
    def __contains__(self, name: str) -> bool:
        """Verifica se um conector está registrado."""
        return name in self._connectors
    
    def __iter__(self):
        """Permite iteração sobre os nomes dos conectores."""
        return iter(self._connectors.keys())


# Instância global do registry
connector_registry = ConnectorRegistry()


def get_connector_registry() -> ConnectorRegistry:
    """
    Obtém a instância global do registry de conectores.
    
    Returns:
        ConnectorRegistry: Instância do registry
    """
    return connector_registry


def create_connector_from_config(connector_config: Dict[str, Any]) -> BaseLLMConnector:
    """
    Cria um conector a partir de uma configuração.
    
    Args:
        connector_config (Dict): Configuração contendo 'type' e outros parâmetros
        
    Returns:
        BaseLLMConnector: Instância do conector
        
    Raises:
        ValueError: Se a configuração for inválida
    """
    if 'type' not in connector_config:
        raise ValueError("Configuração deve conter campo 'type'")
    
    connector_type = connector_config['type']
    config = {k: v for k, v in connector_config.items() if k != 'type'}
    
    return connector_registry.create_connector(connector_type, config)
