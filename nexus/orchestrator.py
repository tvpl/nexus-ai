"""
Módulo do Orquestrador Central do sistema Nexus.

O orquestrador é responsável por gerenciar a comunicação entre agentes,
manter o estado da conversa e coordenar a execução de tarefas complexas.
"""

from typing import Dict, List, Any, Optional, Tuple
import logging
from dataclasses import dataclass, field
from enum import Enum

from .agent import Agent, AgentConfig
from .config import NexusConfig

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """Status possíveis de uma tarefa."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    DELEGATED = "delegated"


@dataclass
class TaskExecution:
    """
    Representa a execução de uma tarefa no sistema.
    
    Attributes:
        task_id (str): Identificador único da tarefa
        description (str): Descrição da tarefa
        status (TaskStatus): Status atual da tarefa
        current_agent (str): Agente atualmente responsável
        results (List): Resultados intermediários
        context (Dict): Contexto compartilhado
        created_at (str): Timestamp de criação
    """
    task_id: str
    description: str
    status: TaskStatus = TaskStatus.PENDING
    current_agent: Optional[str] = None
    results: List[Dict[str, Any]] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None
    
    def __post_init__(self):
        """Inicialização pós-criação."""
        if not self.created_at:
            from datetime import datetime
            self.created_at = datetime.now().isoformat()


class Orchestrator:
    """
    Orquestrador Central do sistema Nexus.
    
    O orquestrador implementa um padrão Supervisor, onde ele coordena
    a execução de tarefas entre múltiplos agentes especializados.
    
    Attributes:
        config (NexusConfig): Configuração do sistema
        agents (Dict[str, Agent]): Agentes disponíveis
        tools_registry (Dict): Registro de ferramentas
        connectors_registry (Dict): Registro de conectores de IA
        active_tasks (Dict): Tarefas ativas no sistema
    """
    
    def __init__(self, config: NexusConfig, tools_registry: Dict[str, Any] = None, 
                 connectors_registry: Dict[str, Any] = None):
        """
        Inicializa o orquestrador com a configuração fornecida.
        
        Args:
            config (NexusConfig): Configuração do sistema
            tools_registry (Dict): Registro de ferramentas disponíveis
            connectors_registry (Dict): Registro de conectores de IA
        """
        self.config = config
        self.tools_registry = tools_registry or {}
        self.connectors_registry = connectors_registry or {}
        self.agents: Dict[str, Agent] = {}
        self.active_tasks: Dict[str, TaskExecution] = {}
        
        # Inicializar agentes
        self._initialize_agents()
        
        logger.info(f"Orquestrador inicializado com {len(self.agents)} agentes")
    
    def _initialize_agents(self):
        """
        Inicializa todos os agentes definidos na configuração.
        
        Cria instâncias de Agent para cada configuração de agente,
        associando os conectores e ferramentas apropriados.
        """
        for agent_config in self.config.agents:
            try:
                # Obter conector apropriado
                connector_name = agent_config.llm_config.get('connector')
                connector = self.connectors_registry.get(connector_name)
                
                if not connector:
                    logger.warning(f"Conector '{connector_name}' não encontrado para agente '{agent_config.name}'")
                
                # Criar agente
                agent = Agent(
                    config=agent_config,
                    tools_registry=self.tools_registry,
                    connector=connector
                )
                
                self.agents[agent_config.name] = agent
                logger.info(f"Agente '{agent_config.name}' inicializado")
                
            except Exception as e:
                logger.error(f"Erro ao inicializar agente '{agent_config.name}': {str(e)}")
                raise
    
    def execute_task(self, task_description: str, initial_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Executa uma tarefa no sistema multi-agente.
        
        Este é o ponto de entrada principal para executar tarefas.
        O orquestrador decide qual agente deve começar e coordena
        a execução até a conclusão.
        
        Args:
            task_description (str): Descrição da tarefa a ser executada
            initial_context (Dict): Contexto inicial da tarefa
            
        Returns:
            Dict: Resultado final da execução
        """
        # Gerar ID único para a tarefa
        task_id = self._generate_task_id()
        
        # Criar execução da tarefa
        task_execution = TaskExecution(
            task_id=task_id,
            description=task_description,
            context=initial_context or {}
        )
        
        self.active_tasks[task_id] = task_execution
        
        logger.info(f"Iniciando execução da tarefa {task_id}: {task_description[:100]}...")
        
        try:
            # Determinar agente inicial
            initial_agent = self._determine_initial_agent(task_description, task_execution.context)
            
            if not initial_agent:
                raise ValueError("Não foi possível determinar um agente inicial para a tarefa")
            
            task_execution.current_agent = initial_agent
            task_execution.status = TaskStatus.IN_PROGRESS
            
            # Executar ciclo de agentes
            final_result = self._execute_agent_cycle(task_execution)
            
            task_execution.status = TaskStatus.COMPLETED
            
            logger.info(f"Tarefa {task_id} concluída com sucesso")
            
            return {
                'task_id': task_id,
                'status': 'completed',
                'result': final_result,
                'agents_involved': [r.get('agent_name') for r in task_execution.results],
                'execution_summary': self._generate_execution_summary(task_execution)
            }
            
        except Exception as e:
            task_execution.status = TaskStatus.FAILED
            logger.error(f"Erro na execução da tarefa {task_id}: {str(e)}")
            
            return {
                'task_id': task_id,
                'status': 'failed',
                'error': str(e),
                'partial_results': task_execution.results
            }
        
        finally:
            # Limpar tarefa ativa
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]
    
    def _determine_initial_agent(self, task_description: str, context: Dict[str, Any]) -> Optional[str]:
        """
        Determina qual agente deve iniciar a execução da tarefa.
        
        Args:
            task_description (str): Descrição da tarefa
            context (Dict): Contexto da tarefa
            
        Returns:
            Optional[str]: Nome do agente inicial ou None se não determinado
        """
        # Se há um agente principal configurado, usar ele
        if self.config.main_agent and self.config.main_agent in self.agents:
            return self.config.main_agent
        
        # Caso contrário, usar o primeiro agente disponível
        if self.agents:
            return list(self.agents.keys())[0]
        
        return None
    
    def _execute_agent_cycle(self, task_execution: TaskExecution) -> Dict[str, Any]:
        """
        Executa o ciclo de agentes até a conclusão da tarefa.
        
        Args:
            task_execution (TaskExecution): Execução da tarefa
            
        Returns:
            Dict: Resultado final da execução
        """
        max_iterations = 10  # Prevenir loops infinitos
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            
            current_agent_name = task_execution.current_agent
            if not current_agent_name or current_agent_name not in self.agents:
                raise ValueError(f"Agente '{current_agent_name}' não encontrado")
            
            current_agent = self.agents[current_agent_name]
            
            logger.info(f"Iteração {iteration}: Executando com agente '{current_agent_name}'")
            
            # Executar tarefa com o agente atual
            result = current_agent.execute_task(
                task=task_execution.description,
                context=task_execution.context
            )
            
            # Adicionar resultado à execução
            task_execution.results.append(result)
            
            # Atualizar contexto com o resultado
            self._update_task_context(task_execution, result)
            
            # Verificar se a tarefa foi concluída
            if result.get('status') == 'completed' and not result.get('next_agent'):
                logger.info(f"Tarefa concluída pelo agente '{current_agent_name}'")
                return result
            
            # Verificar se há delegação para outro agente
            next_agent = result.get('next_agent')
            if next_agent:
                if next_agent in self.agents:
                    task_execution.current_agent = next_agent
                    task_execution.status = TaskStatus.DELEGATED
                    logger.info(f"Tarefa delegada para agente '{next_agent}'")
                else:
                    logger.warning(f"Agente '{next_agent}' não encontrado, continuando com agente atual")
            
            # Verificar se houve erro
            if result.get('status') == 'error':
                raise Exception(f"Erro no agente '{current_agent_name}': {result.get('error')}")
        
        # Se chegou aqui, excedeu o número máximo de iterações
        raise Exception(f"Número máximo de iterações ({max_iterations}) excedido")
    
    def _update_task_context(self, task_execution: TaskExecution, result: Dict[str, Any]):
        """
        Atualiza o contexto da tarefa com o resultado da execução.
        
        Args:
            task_execution (TaskExecution): Execução da tarefa
            result (Dict): Resultado da execução do agente
        """
        # Adicionar resultado ao contexto
        if 'agent_results' not in task_execution.context:
            task_execution.context['agent_results'] = []
        
        task_execution.context['agent_results'].append({
            'agent': result.get('agent_name'),
            'response': result.get('response'),
            'tools_used': result.get('tools_used', [])
        })
        
        # Manter histórico da conversa
        if 'conversation_history' not in task_execution.context:
            task_execution.context['conversation_history'] = []
        
        task_execution.context['conversation_history'].append(
            f"{result.get('agent_name')}: {result.get('response', {}).get('content', '')[:200]}..."
        )
        
        # Manter apenas os últimos 5 itens do histórico
        if len(task_execution.context['conversation_history']) > 5:
            task_execution.context['conversation_history'] = task_execution.context['conversation_history'][-5:]
    
    def _generate_execution_summary(self, task_execution: TaskExecution) -> Dict[str, Any]:
        """
        Gera um resumo da execução da tarefa.
        
        Args:
            task_execution (TaskExecution): Execução da tarefa
            
        Returns:
            Dict: Resumo da execução
        """
        agents_used = list(set(r.get('agent_name') for r in task_execution.results))
        tools_used = []
        
        for result in task_execution.results:
            tools_used.extend(result.get('tools_used', []))
        
        tools_used = list(set(tools_used))
        
        return {
            'total_iterations': len(task_execution.results),
            'agents_used': agents_used,
            'tools_used': tools_used,
            'execution_time': self._calculate_execution_time(task_execution),
            'final_status': task_execution.status.value
        }
    
    def _calculate_execution_time(self, task_execution: TaskExecution) -> str:
        """
        Calcula o tempo de execução da tarefa.
        
        Args:
            task_execution (TaskExecution): Execução da tarefa
            
        Returns:
            str: Tempo de execução formatado
        """
        # Implementação simplificada
        return "< 1 minuto"
    
    def _generate_task_id(self) -> str:
        """
        Gera um ID único para a tarefa.
        
        Returns:
            str: ID único da tarefa
        """
        import uuid
        return str(uuid.uuid4())[:8]
    
    def get_available_agents(self) -> List[Dict[str, Any]]:
        """
        Retorna informações sobre os agentes disponíveis.
        
        Returns:
            List[Dict]: Lista de informações dos agentes
        """
        return [agent.get_capabilities() for agent in self.agents.values()]
    
    def get_system_status(self) -> Dict[str, Any]:
        """
        Retorna o status atual do sistema.
        
        Returns:
            Dict: Status do sistema
        """
        return {
            'total_agents': len(self.agents),
            'available_tools': len(self.tools_registry),
            'available_connectors': len(self.connectors_registry),
            'active_tasks': len(self.active_tasks),
            'main_agent': self.config.main_agent,
            'agents': list(self.agents.keys())
        }
    
    def __str__(self) -> str:
        """Representação string do orquestrador."""
        return f"Orchestrator(agents={len(self.agents)}, tools={len(self.tools_registry)})"
