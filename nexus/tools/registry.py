"""
Registry de ferramentas do sistema Nexus.

Este módulo gerencia o registro, descoberta e carregamento de ferramentas,
permitindo fácil adição de novas funcionalidades.
"""

import os
import importlib
import inspect
from typing import Dict, Any, Type, List, Optional
from pathlib import Path
import logging

from .base_tool import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class ToolRegistry:
    """
    Registry para gerenciar ferramentas do sistema.
    
    Esta classe implementa um padrão Registry para descoberta automática
    e instanciação de ferramentas, facilitando a extensibilidade do sistema.
    
    Attributes:
        _tools (Dict): Mapeamento de nomes para classes de ferramentas
        _instances (Dict): Instâncias ativas de ferramentas
        _tools_directory (str): Diretório onde as ferramentas estão localizadas
    """
    
    def __init__(self, tools_directory: str = None):
        """
        Inicializa o registry de ferramentas.
        
        Args:
            tools_directory (str): Diretório das ferramentas (opcional)
        """
        self._tools: Dict[str, Type[BaseTool]] = {}
        self._instances: Dict[str, BaseTool] = {}
        self._tools_directory = tools_directory
        
        # Descobrir e registrar ferramentas automaticamente
        if self._tools_directory:
            self.discover_tools()
    
    def register_tool(self, tool_class: Type[BaseTool], name: str = None):
        """
        Registra uma classe de ferramenta.
        
        Args:
            tool_class (Type[BaseTool]): Classe da ferramenta
            name (str): Nome da ferramenta (opcional, usa o nome da classe)
            
        Raises:
            ValueError: Se a classe não herdar de BaseTool
        """
        if not issubclass(tool_class, BaseTool):
            raise ValueError(f"Classe {tool_class} deve herdar de BaseTool")
        
        tool_name = name or tool_class.__name__.lower().replace('tool', '')
        
        if tool_name in self._tools:
            logger.warning(f"Ferramenta '{tool_name}' já registrada, sobrescrevendo")
        
        self._tools[tool_name] = tool_class
        logger.info(f"Ferramenta '{tool_name}' registrada: {tool_class.__name__}")
    
    def discover_tools(self):
        """
        Descobre automaticamente ferramentas no diretório especificado.
        
        Este método procura por arquivos Python no diretório de ferramentas
        e tenta importar classes que herdam de BaseTool.
        """
        if not self._tools_directory:
            logger.warning("Diretório de ferramentas não especificado")
            return
        
        tools_path = Path(self._tools_directory)
        
        if not tools_path.exists():
            logger.warning(f"Diretório de ferramentas não encontrado: {tools_path}")
            return
        
        logger.info(f"Descobrindo ferramentas em: {tools_path}")
        
        # Procurar por diretórios de ferramentas
        for tool_dir in tools_path.iterdir():
            if tool_dir.is_dir() and not tool_dir.name.startswith('_'):
                self._discover_tool_in_directory(tool_dir)
    
    def _discover_tool_in_directory(self, tool_dir: Path):
        """
        Descobre uma ferramenta em um diretório específico.
        
        Args:
            tool_dir (Path): Diretório da ferramenta
        """
        tool_file = tool_dir / 'tool.py'
        
        if not tool_file.exists():
            logger.debug(f"Arquivo tool.py não encontrado em: {tool_dir}")
            return
        
        try:
            # Importar o módulo da ferramenta
            spec = importlib.util.spec_from_file_location(
                f"tools.{tool_dir.name}",
                tool_file
            )
            
            if spec is None or spec.loader is None:
                logger.error(f"Não foi possível carregar spec para: {tool_file}")
                return
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # Procurar por classes que herdam de BaseTool
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if (issubclass(obj, BaseTool) and 
                    obj != BaseTool and 
                    obj.__module__ == module.__name__):
                    
                    self.register_tool(obj, tool_dir.name)
                    logger.info(f"Ferramenta descoberta: {tool_dir.name} ({obj.__name__})")
                    break
            else:
                logger.warning(f"Nenhuma classe BaseTool encontrada em: {tool_file}")
                
        except Exception as e:
            logger.error(f"Erro ao carregar ferramenta de {tool_dir}: {str(e)}")
    
    def create_tool(self, name: str, config: Dict[str, Any] = None) -> BaseTool:
        """
        Cria uma instância de ferramenta.
        
        Args:
            name (str): Nome da ferramenta
            config (Dict): Configuração da ferramenta
            
        Returns:
            BaseTool: Instância da ferramenta
            
        Raises:
            ValueError: Se a ferramenta não estiver registrada
        """
        if name not in self._tools:
            available = list(self._tools.keys())
            raise ValueError(f"Ferramenta '{name}' não registrada. Disponíveis: {available}")
        
        tool_class = self._tools[name]
        
        try:
            # Criar instância com configuração
            instance = tool_class(
                name=name,
                description=getattr(tool_class, 'description', f'Ferramenta {name}'),
                version=getattr(tool_class, 'version', '1.0.0'),
                config=config or {}
            )
            
            logger.info(f"Ferramenta '{name}' criada com sucesso")
            return instance
            
        except Exception as e:
            logger.error(f"Erro ao criar ferramenta '{name}': {str(e)}")
            raise
    
    def get_or_create_tool(self, name: str, config: Dict[str, Any] = None) -> BaseTool:
        """
        Obtém uma instância existente ou cria uma nova.
        
        Args:
            name (str): Nome da ferramenta
            config (Dict): Configuração da ferramenta
            
        Returns:
            BaseTool: Instância da ferramenta
        """
        # Criar chave única baseada no nome e configuração
        config_key = self._generate_config_key(name, config or {})
        
        if config_key not in self._instances:
            self._instances[config_key] = self.create_tool(name, config)
        
        return self._instances[config_key]
    
    def _generate_config_key(self, name: str, config: Dict[str, Any]) -> str:
        """
        Gera uma chave única para a configuração.
        
        Args:
            name (str): Nome da ferramenta
            config (Dict): Configuração
            
        Returns:
            str: Chave única
        """
        # Criar hash simples da configuração (excluindo chaves sensíveis)
        config_hash = hash(frozenset(
            (k, v) for k, v in config.items() 
            if k not in ['api_key', 'token', 'password', 'secret']
        ))
        
        return f"{name}_{config_hash}"
    
    def get_available_tools(self) -> List[str]:
        """
        Retorna lista de ferramentas disponíveis.
        
        Returns:
            List[str]: Nomes das ferramentas registradas
        """
        return list(self._tools.keys())
    
    def get_tool_info(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Obtém informações sobre uma ferramenta.
        
        Args:
            name (str): Nome da ferramenta
            
        Returns:
            Optional[Dict]: Informações da ferramenta ou None se não encontrada
        """
        if name not in self._tools:
            return None
        
        tool_class = self._tools[name]
        
        # Tentar criar uma instância temporária para obter informações
        try:
            temp_instance = self.create_tool(name)
            return temp_instance.get_tool_info()
        except Exception as e:
            logger.error(f"Erro ao obter informações da ferramenta '{name}': {str(e)}")
            
            # Retornar informações básicas da classe
            return {
                'name': name,
                'class': tool_class.__name__,
                'module': tool_class.__module__,
                'doc': tool_class.__doc__,
                'error': f"Erro ao instanciar: {str(e)}"
            }
    
    def test_tool(self, name: str, config: Dict[str, Any] = None) -> ToolResult:
        """
        Testa uma ferramenta específica.
        
        Args:
            name (str): Nome da ferramenta
            config (Dict): Configuração da ferramenta
            
        Returns:
            ToolResult: Resultado do teste
        """
        try:
            tool = self.create_tool(name, config)
            return tool.test()
            
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Erro ao testar ferramenta '{name}': {str(e)}",
                tool_name=name
            )
    
    def test_all_tools(self, configs: Dict[str, Dict[str, Any]] = None) -> Dict[str, ToolResult]:
        """
        Testa todas as ferramentas registradas.
        
        Args:
            configs (Dict): Configurações por ferramenta
            
        Returns:
            Dict: Resultados dos testes por ferramenta
        """
        configs = configs or {}
        results = {}
        
        for tool_name in self._tools.keys():
            config = configs.get(tool_name, {})
            results[tool_name] = self.test_tool(tool_name, config)
        
        return results
    
    def get_tools_by_category(self, category: str) -> List[str]:
        """
        Retorna ferramentas de uma categoria específica.
        
        Args:
            category (str): Categoria das ferramentas
            
        Returns:
            List[str]: Nomes das ferramentas da categoria
        """
        tools_in_category = []
        
        for tool_name in self._tools.keys():
            try:
                tool_info = self.get_tool_info(tool_name)
                if tool_info and tool_info.get('category') == category:
                    tools_in_category.append(tool_name)
            except Exception:
                continue
        
        return tools_in_category
    
    def get_tool_usage_instructions(self, name: str) -> Optional[str]:
        """
        Obtém instruções de uso de uma ferramenta.
        
        Args:
            name (str): Nome da ferramenta
            
        Returns:
            Optional[str]: Instruções de uso ou None se não encontrada
        """
        try:
            tool = self.create_tool(name)
            return tool.get_usage_instructions()
        except Exception as e:
            logger.error(f"Erro ao obter instruções da ferramenta '{name}': {str(e)}")
            return None
    
    def clear_instances(self):
        """Remove todas as instâncias em cache."""
        self._instances.clear()
        logger.info("Cache de instâncias de ferramentas limpo")
    
    def unregister_tool(self, name: str):
        """
        Remove uma ferramenta do registry.
        
        Args:
            name (str): Nome da ferramenta a ser removida
        """
        if name in self._tools:
            del self._tools[name]
            
            # Remover instâncias relacionadas
            keys_to_remove = [k for k in self._instances.keys() if k.startswith(f"{name}_")]
            for key in keys_to_remove:
                del self._instances[key]
            
            logger.info(f"Ferramenta '{name}' removida do registry")
        else:
            logger.warning(f"Ferramenta '{name}' não encontrada para remoção")
    
    def reload_tools(self):
        """
        Recarrega todas as ferramentas do diretório.
        
        Útil durante desenvolvimento para recarregar ferramentas modificadas.
        """
        logger.info("Recarregando ferramentas...")
        
        # Limpar registry atual
        self._tools.clear()
        self._instances.clear()
        
        # Redescobrir ferramentas
        self.discover_tools()
        
        logger.info(f"Ferramentas recarregadas: {len(self._tools)} encontradas")
    
    def __len__(self) -> int:
        """Retorna o número de ferramentas registradas."""
        return len(self._tools)
    
    def __contains__(self, name: str) -> bool:
        """Verifica se uma ferramenta está registrada."""
        return name in self._tools
    
    def __iter__(self):
        """Permite iteração sobre os nomes das ferramentas."""
        return iter(self._tools.keys())


# Instância global do registry
_tool_registry = None


def get_tool_registry(tools_directory: str = None) -> ToolRegistry:
    """
    Obtém a instância global do registry de ferramentas.
    
    Args:
        tools_directory (str): Diretório das ferramentas (apenas na primeira chamada)
        
    Returns:
        ToolRegistry: Instância do registry
    """
    global _tool_registry
    
    if _tool_registry is None:
        _tool_registry = ToolRegistry(tools_directory)
    
    return _tool_registry


def create_tool_from_config(tool_config: Dict[str, Any]) -> BaseTool:
    """
    Cria uma ferramenta a partir de uma configuração.
    
    Args:
        tool_config (Dict): Configuração contendo 'name' e outros parâmetros
        
    Returns:
        BaseTool: Instância da ferramenta
        
    Raises:
        ValueError: Se a configuração for inválida
    """
    if 'name' not in tool_config:
        raise ValueError("Configuração deve conter campo 'name'")
    
    tool_name = tool_config['name']
    config = {k: v for k, v in tool_config.items() if k != 'name'}
    
    registry = get_tool_registry()
    return registry.create_tool(tool_name, config)
