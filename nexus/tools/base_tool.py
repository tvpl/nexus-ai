"""
Classe base para ferramentas do sistema Nexus.

Este módulo define a interface comum que todas as ferramentas devem implementar,
garantindo consistência e facilidade de uso pelos agentes.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class ToolResult:
    """
    Resultado da execução de uma ferramenta.
    
    Esta classe encapsula o resultado de uma execução de ferramenta,
    incluindo dados, metadados e informações de status.
    
    Attributes:
        success (bool): Se a execução foi bem-sucedida
        data (Any): Dados retornados pela ferramenta
        message (str): Mensagem descritiva do resultado
        metadata (Dict): Metadados adicionais
        execution_time (float): Tempo de execução em segundos
        tool_name (str): Nome da ferramenta que gerou o resultado
    """
    success: bool
    data: Any = None
    message: str = ""
    metadata: Dict[str, Any] = None
    execution_time: Optional[float] = None
    tool_name: Optional[str] = None
    
    def __post_init__(self):
        """Inicialização pós-criação."""
        if self.metadata is None:
            self.metadata = {}
        
        if 'timestamp' not in self.metadata:
            self.metadata['timestamp'] = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Converte o resultado para dicionário.
        
        Returns:
            Dict: Representação em dicionário
        """
        return {
            'success': self.success,
            'data': self.data,
            'message': self.message,
            'metadata': self.metadata,
            'execution_time': self.execution_time,
            'tool_name': self.tool_name
        }
    
    def __str__(self) -> str:
        """Representação string do resultado."""
        status = "SUCCESS" if self.success else "FAILED"
        return f"ToolResult({status}: {self.message})"


class ToolError(Exception):
    """
    Exceção específica para erros de ferramentas.
    
    Esta exceção é lançada quando uma ferramenta encontra um erro
    durante sua execução.
    
    Attributes:
        tool_name (str): Nome da ferramenta que gerou o erro
        error_code (str): Código do erro (opcional)
        details (Dict): Detalhes adicionais do erro
    """
    
    def __init__(self, message: str, tool_name: str = None, error_code: str = None, 
                 details: Dict[str, Any] = None):
        """
        Inicializa a exceção de ferramenta.
        
        Args:
            message (str): Mensagem de erro
            tool_name (str): Nome da ferramenta
            error_code (str): Código do erro
            details (Dict): Detalhes adicionais
        """
        super().__init__(message)
        self.tool_name = tool_name
        self.error_code = error_code
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Converte o erro para dicionário.
        
        Returns:
            Dict: Representação em dicionário
        """
        return {
            'error': str(self),
            'tool_name': self.tool_name,
            'error_code': self.error_code,
            'details': self.details
        }


class BaseTool(ABC):
    """
    Classe base abstrata para todas as ferramentas do Nexus.
    
    Esta classe define a interface comum que todas as ferramentas devem implementar.
    Ela garante consistência na execução e facilita a integração com os agentes.
    
    Attributes:
        name (str): Nome único da ferramenta
        description (str): Descrição da funcionalidade
        version (str): Versão da ferramenta
        config (Dict): Configuração específica da ferramenta
    """
    
    def __init__(self, name: str, description: str, version: str = "1.0.0", 
                 config: Dict[str, Any] = None):
        """
        Inicializa a ferramenta base.
        
        Args:
            name (str): Nome único da ferramenta
            description (str): Descrição da funcionalidade
            version (str): Versão da ferramenta
            config (Dict): Configuração específica
        """
        self.name = name
        self.description = description
        self.version = version
        self.config = config or {}
        
        # Validar configuração
        self._validate_config()
        
        logger.info(f"Ferramenta '{self.name}' v{self.version} inicializada")
    
    @abstractmethod
    def _validate_config(self):
        """
        Valida a configuração específica da ferramenta.
        
        Este método deve ser implementado por cada ferramenta para validar
        suas configurações específicas.
        
        Raises:
            ToolError: Se a configuração for inválida
        """
        pass
    
    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """
        Executa a funcionalidade principal da ferramenta.
        
        Este é o método principal que cada ferramenta deve implementar.
        Ele deve executar a lógica específica da ferramenta e retornar um resultado.
        
        Args:
            **kwargs: Parâmetros específicos da ferramenta
            
        Returns:
            ToolResult: Resultado da execução
            
        Raises:
            ToolError: Se houver erro na execução
        """
        pass
    
    @abstractmethod
    def get_parameters_schema(self) -> Dict[str, Any]:
        """
        Retorna o schema dos parâmetros aceitos pela ferramenta.
        
        Este método deve retornar um dicionário descrevendo os parâmetros
        que a ferramenta aceita, incluindo tipos, descrições e se são obrigatórios.
        
        Returns:
            Dict: Schema dos parâmetros no formato JSON Schema
        """
        pass
    
    def validate_parameters(self, parameters: Dict[str, Any]) -> bool:
        """
        Valida os parâmetros fornecidos contra o schema.
        
        Args:
            parameters (Dict): Parâmetros a serem validados
            
        Returns:
            bool: True se os parâmetros são válidos
            
        Raises:
            ToolError: Se os parâmetros forem inválidos
        """
        schema = self.get_parameters_schema()
        
        # Validação básica - pode ser expandida com jsonschema
        required_params = schema.get('required', [])
        
        for param in required_params:
            if param not in parameters:
                raise ToolError(
                    f"Parâmetro obrigatório '{param}' não fornecido",
                    tool_name=self.name,
                    error_code="MISSING_PARAMETER"
                )
        
        return True
    
    def safe_execute(self, **kwargs) -> ToolResult:
        """
        Executa a ferramenta com tratamento de erros.
        
        Este método encapsula a execução da ferramenta com tratamento
        de erros e medição de tempo.
        
        Args:
            **kwargs: Parâmetros da ferramenta
            
        Returns:
            ToolResult: Resultado da execução
        """
        start_time = datetime.now()
        
        try:
            # Validar parâmetros
            self.validate_parameters(kwargs)
            
            # Executar ferramenta
            result = self.execute(**kwargs)
            
            # Calcular tempo de execução
            execution_time = (datetime.now() - start_time).total_seconds()
            result.execution_time = execution_time
            result.tool_name = self.name
            
            logger.info(f"Ferramenta '{self.name}' executada com sucesso em {execution_time:.2f}s")
            
            return result
            
        except ToolError as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"Erro na ferramenta '{self.name}': {str(e)}")
            
            return ToolResult(
                success=False,
                message=str(e),
                metadata={'error_code': e.error_code, 'details': e.details},
                execution_time=execution_time,
                tool_name=self.name
            )
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"Erro inesperado na ferramenta '{self.name}': {str(e)}")
            
            return ToolResult(
                success=False,
                message=f"Erro inesperado: {str(e)}",
                metadata={'error_type': type(e).__name__},
                execution_time=execution_time,
                tool_name=self.name
            )
    
    def test(self) -> ToolResult:
        """
        Executa um teste básico da ferramenta.
        
        Este método pode ser sobrescrito por ferramentas específicas
        para implementar testes mais sofisticados.
        
        Returns:
            ToolResult: Resultado do teste
        """
        try:
            # Teste básico - verificar se a ferramenta pode ser instanciada
            return ToolResult(
                success=True,
                message=f"Ferramenta '{self.name}' passou no teste básico",
                data={'test_type': 'basic', 'status': 'ok'}
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Ferramenta '{self.name}' falhou no teste: {str(e)}",
                data={'test_type': 'basic', 'status': 'failed', 'error': str(e)}
            )
    
    def get_tool_info(self) -> Dict[str, Any]:
        """
        Retorna informações sobre a ferramenta.
        
        Returns:
            Dict: Informações da ferramenta
        """
        return {
            'name': self.name,
            'description': self.description,
            'version': self.version,
            'type': self.__class__.__name__,
            'module': self.__class__.__module__,
            'parameters_schema': self.get_parameters_schema(),
            'config_keys': list(self.config.keys())
        }
    
    def get_usage_instructions(self) -> str:
        """
        Retorna instruções de uso para agentes.
        
        Este método pode ser sobrescrito para fornecer instruções
        específicas sobre como usar a ferramenta.
        
        Returns:
            str: Instruções de uso
        """
        schema = self.get_parameters_schema()
        
        instructions = f"""
Ferramenta: {self.name}
Descrição: {self.description}
Versão: {self.version}

Parâmetros aceitos:
"""
        
        properties = schema.get('properties', {})
        required = schema.get('required', [])
        
        for param_name, param_info in properties.items():
            required_marker = " (obrigatório)" if param_name in required else " (opcional)"
            param_type = param_info.get('type', 'any')
            param_desc = param_info.get('description', 'Sem descrição')
            
            instructions += f"- {param_name} ({param_type}){required_marker}: {param_desc}\n"
        
        return instructions.strip()
    
    def __str__(self) -> str:
        """Representação string da ferramenta."""
        return f"Tool(name='{self.name}', version='{self.version}')"
    
    def __repr__(self) -> str:
        """Representação detalhada da ferramenta."""
        return f"Tool(name='{self.name}', description='{self.description}', version='{self.version}')"
