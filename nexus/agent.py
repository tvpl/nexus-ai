"""
Módulo que define a classe base Agent para o sistema Nexus.

Este módulo contém a implementação da classe Agent, que representa uma persona
de IA com prompt específico, configuração de LLM e ferramentas associadas.
"""

from typing import Dict, List, Any, Optional
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class AgentConfig:
    """
    Configuração de um agente.
    
    Esta classe encapsula todas as configurações necessárias para definir
    um agente, incluindo seu prompt, configuração de LLM e ferramentas.
    """
    name: str
    prompt: str
    llm_config: Dict[str, Any]
    tools: List[str] = field(default_factory=list)
    description: Optional[str] = None
    
    def __post_init__(self):
        """Validação básica da configuração após inicialização."""
        if not self.name:
            raise ValueError("Nome do agente é obrigatório")
        if not self.prompt:
            raise ValueError("Prompt do agente é obrigatório")
        if not self.llm_config:
            raise ValueError("Configuração de LLM é obrigatória")


class Agent:
    """
    Classe que representa um agente de IA no sistema Nexus.
    
    Um agente é uma entidade de IA com uma personalidade específica (prompt),
    configuração de modelo de linguagem e um conjunto de ferramentas que pode usar.
    
    Attributes:
        config (AgentConfig): Configuração do agente
        tools_registry (Dict): Registro de ferramentas disponíveis
        connector: Conector para API de IA
        conversation_history (List): Histórico da conversa
    """
    
    def __init__(self, config: AgentConfig, tools_registry: Dict[str, Any] = None, connector=None):
        """
        Inicializa um agente com a configuração fornecida.
        
        Args:
            config (AgentConfig): Configuração do agente
            tools_registry (Dict): Registro de ferramentas disponíveis
            connector: Conector para API de IA
        """
        self.config = config
        self.tools_registry = tools_registry or {}
        self.connector = connector
        self.conversation_history = []
        
        # Validar se as ferramentas especificadas estão disponíveis
        self._validate_tools()
        
        logger.info(f"Agente '{self.config.name}' inicializado com {len(self.config.tools)} ferramentas")
    
    def _validate_tools(self):
        """
        Valida se todas as ferramentas especificadas estão disponíveis no registro.
        
        Raises:
            ValueError: Se alguma ferramenta especificada não estiver disponível
        """
        for tool_name in self.config.tools:
            if tool_name not in self.tools_registry:
                raise ValueError(f"Ferramenta '{tool_name}' não encontrada no registro")
    
    def execute_task(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Executa uma tarefa usando o agente.
        
        Este método é o ponto de entrada principal para executar uma tarefa.
        Ele processa a tarefa, chama o LLM e executa ferramentas conforme necessário.
        
        Args:
            task (str): Descrição da tarefa a ser executada
            context (Dict): Contexto adicional da conversa
            
        Returns:
            Dict: Resultado da execução contendo resposta e metadados
        """
        context = context or {}
        
        logger.info(f"Agente '{self.config.name}' executando tarefa: {task[:100]}...")
        
        try:
            # Construir prompt completo com contexto
            full_prompt = self._build_prompt(task, context)
            
            # Chamar o LLM
            response = self._call_llm(full_prompt)
            
            # Processar resposta e executar ferramentas se necessário
            result = self._process_response(response, context)
            
            # Atualizar histórico da conversa
            self._update_conversation_history(task, result)
            
            logger.info(f"Agente '{self.config.name}' completou a tarefa")
            
            return {
                'agent_name': self.config.name,
                'task': task,
                'response': result,
                'tools_used': result.get('tools_used', []),
                'next_agent': result.get('next_agent'),
                'status': 'completed'
            }
            
        except Exception as e:
            logger.error(f"Erro na execução da tarefa pelo agente '{self.config.name}': {str(e)}")
            return {
                'agent_name': self.config.name,
                'task': task,
                'error': str(e),
                'status': 'error'
            }
    
    def _build_prompt(self, task: str, context: Dict[str, Any]) -> str:
        """
        Constrói o prompt completo para o LLM.
        
        Combina o prompt do sistema do agente com a tarefa atual e contexto.
        
        Args:
            task (str): Tarefa a ser executada
            context (Dict): Contexto da conversa
            
        Returns:
            str: Prompt completo formatado
        """
        # Prompt do sistema (personalidade do agente)
        system_prompt = self.config.prompt
        
        # Informações sobre ferramentas disponíveis
        tools_info = self._get_tools_info()
        
        # Contexto da conversa
        context_info = self._format_context(context)
        
        # Construir prompt completo
        full_prompt = f"""
{system_prompt}

FERRAMENTAS DISPONÍVEIS:
{tools_info}

CONTEXTO DA CONVERSA:
{context_info}

TAREFA ATUAL:
{task}

Por favor, execute a tarefa usando suas especialidades e ferramentas disponíveis.
Se precisar delegar para outro agente, indique claramente qual agente e que informações passar.
"""
        
        return full_prompt
    
    def _get_tools_info(self) -> str:
        """
        Gera informações sobre as ferramentas disponíveis para o agente.
        
        Returns:
            str: Descrição formatada das ferramentas disponíveis
        """
        if not self.config.tools:
            return "Nenhuma ferramenta específica disponível."
        
        tools_info = []
        for tool_name in self.config.tools:
            if tool_name in self.tools_registry:
                tool = self.tools_registry[tool_name]
                description = getattr(tool, 'description', f'Ferramenta {tool_name}')
                tools_info.append(f"- {tool_name}: {description}")
            else:
                tools_info.append(f"- {tool_name}: (não disponível)")
        
        return "\n".join(tools_info)
    
    def _format_context(self, context: Dict[str, Any]) -> str:
        """
        Formata o contexto da conversa para inclusão no prompt.
        
        Args:
            context (Dict): Contexto da conversa
            
        Returns:
            str: Contexto formatado
        """
        if not context:
            return "Nenhum contexto anterior."
        
        formatted_context = []
        for key, value in context.items():
            if key == 'conversation_history':
                formatted_context.append("Histórico da conversa:")
                for entry in value[-3:]:  # Últimas 3 entradas
                    formatted_context.append(f"  - {entry}")
            else:
                formatted_context.append(f"{key}: {value}")
        
        return "\n".join(formatted_context)
    
    def _call_llm(self, prompt: str) -> str:
        """
        Chama o modelo de linguagem com o prompt fornecido.
        
        Args:
            prompt (str): Prompt para o LLM
            
        Returns:
            str: Resposta do LLM
        """
        if not self.connector:
            raise ValueError("Conector de LLM não configurado")
        
        return self.connector.invoke(
            prompt=prompt,
            model=self.config.llm_config.get('model'),
            **self.config.llm_config.get('parameters', {})
        )
    
    def _process_response(self, response: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processa a resposta do LLM e executa ferramentas se necessário.
        
        Args:
            response (str): Resposta do LLM
            context (Dict): Contexto da conversa
            
        Returns:
            Dict: Resultado processado
        """
        result = {
            'content': response,
            'tools_used': [],
            'next_agent': None
        }
        
        # Aqui seria implementada a lógica para:
        # 1. Detectar chamadas de ferramentas na resposta
        # 2. Executar as ferramentas
        # 3. Detectar delegações para outros agentes
        # 4. Formatar o resultado final
        
        # Por enquanto, retorna a resposta básica
        return result
    
    def _update_conversation_history(self, task: str, result: Dict[str, Any]):
        """
        Atualiza o histórico da conversa com a tarefa e resultado.
        
        Args:
            task (str): Tarefa executada
            result (Dict): Resultado da execução
        """
        entry = {
            'agent': self.config.name,
            'task': task,
            'response': result.get('content', ''),
            'timestamp': self._get_timestamp()
        }
        
        self.conversation_history.append(entry)
        
        # Manter apenas os últimos 10 itens para evitar crescimento excessivo
        if len(self.conversation_history) > 10:
            self.conversation_history = self.conversation_history[-10:]
    
    def _get_timestamp(self) -> str:
        """
        Gera timestamp atual.
        
        Returns:
            str: Timestamp formatado
        """
        from datetime import datetime
        return datetime.now().isoformat()
    
    def get_capabilities(self) -> Dict[str, Any]:
        """
        Retorna informações sobre as capacidades do agente.
        
        Returns:
            Dict: Informações sobre o agente
        """
        return {
            'name': self.config.name,
            'description': self.config.description,
            'tools': self.config.tools,
            'llm_model': self.config.llm_config.get('model'),
            'connector': self.config.llm_config.get('connector')
        }
    
    def __str__(self) -> str:
        """Representação string do agente."""
        return f"Agent(name='{self.config.name}', tools={len(self.config.tools)})"
    
    def __repr__(self) -> str:
        """Representação detalhada do agente."""
        return f"Agent(name='{self.config.name}', tools={self.config.tools}, model='{self.config.llm_config.get('model')}')"
