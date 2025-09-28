"""
Módulo de configuração do sistema Nexus.

Este módulo é responsável por carregar, validar e gerenciar as configurações
do sistema, incluindo definições de agentes, fluxos de comunicação e conectores.
"""

import yaml
import os
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from pathlib import Path
import logging

from .agent import AgentConfig

logger = logging.getLogger(__name__)


@dataclass
class CommunicationFlow:
    """
    Representa um fluxo de comunicação entre agentes.
    
    Attributes:
        from_agent (str): Agente de origem
        to_agents (List[str]): Lista de agentes de destino
        conditions (Dict): Condições para o fluxo (opcional)
    """
    from_agent: str
    to_agents: List[str]
    conditions: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NexusConfig:
    """
    Configuração principal do sistema Nexus.
    
    Esta classe encapsula toda a configuração necessária para executar
    o sistema multi-agente, incluindo agentes, fluxos e conectores.
    
    Attributes:
        main_agent (str): Nome do agente principal
        agents (List[AgentConfig]): Lista de configurações de agentes
        communication_flows (List[CommunicationFlow]): Fluxos de comunicação
        global_settings (Dict): Configurações globais do sistema
    """
    main_agent: Optional[str] = None
    agents: List[AgentConfig] = field(default_factory=list)
    communication_flows: List[CommunicationFlow] = field(default_factory=list)
    global_settings: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validação pós-inicialização."""
        self._validate_config()
    
    def _validate_config(self):
        """
        Valida a configuração carregada.
        
        Raises:
            ValueError: Se a configuração for inválida
        """
        if not self.agents:
            raise ValueError("Pelo menos um agente deve ser configurado")
        
        agent_names = [agent.name for agent in self.agents]
        
        # Validar agente principal
        if self.main_agent and self.main_agent not in agent_names:
            raise ValueError(f"Agente principal '{self.main_agent}' não encontrado na lista de agentes")
        
        # Validar fluxos de comunicação
        for flow in self.communication_flows:
            if flow.from_agent not in agent_names:
                raise ValueError(f"Agente de origem '{flow.from_agent}' não encontrado")
            
            for to_agent in flow.to_agents:
                if to_agent not in agent_names:
                    raise ValueError(f"Agente de destino '{to_agent}' não encontrado")
        
        logger.info("Configuração validada com sucesso")


class ConfigLoader:
    """
    Carregador de configurações do sistema Nexus.
    
    Esta classe é responsável por carregar configurações de arquivos YAML,
    validar e converter para objetos de configuração apropriados.
    """
    
    @staticmethod
    def load_from_file(config_path: str) -> NexusConfig:
        """
        Carrega configuração de um arquivo YAML.
        
        Args:
            config_path (str): Caminho para o arquivo de configuração
            
        Returns:
            NexusConfig: Configuração carregada e validada
            
        Raises:
            FileNotFoundError: Se o arquivo não for encontrado
            yaml.YAMLError: Se houver erro na sintaxe YAML
            ValueError: Se a configuração for inválida
        """
        config_path = Path(config_path)
        
        if not config_path.exists():
            raise FileNotFoundError(f"Arquivo de configuração não encontrado: {config_path}")
        
        logger.info(f"Carregando configuração de: {config_path}")
        
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                config_data = yaml.safe_load(file)
            
            return ConfigLoader._parse_config(config_data)
            
        except yaml.YAMLError as e:
            logger.error(f"Erro na sintaxe YAML: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Erro ao carregar configuração: {str(e)}")
            raise
    
    @staticmethod
    def load_from_dict(config_data: Dict[str, Any]) -> NexusConfig:
        """
        Carrega configuração de um dicionário.
        
        Args:
            config_data (Dict): Dados de configuração
            
        Returns:
            NexusConfig: Configuração carregada e validada
        """
        return ConfigLoader._parse_config(config_data)
    
    @staticmethod
    def _parse_config(config_data: Dict[str, Any]) -> NexusConfig:
        """
        Converte dados de configuração em objeto NexusConfig.
        
        Args:
            config_data (Dict): Dados brutos de configuração
            
        Returns:
            NexusConfig: Configuração estruturada
        """
        # Extrair agente principal
        main_agent = config_data.get('main_agent')
        
        # Parsear agentes
        agents = []
        agents_data = config_data.get('agents', [])
        
        for agent_data in agents_data:
            agent_config = AgentConfig(
                name=agent_data['name'],
                prompt=agent_data['prompt'],
                llm_config=agent_data['llm_config'],
                tools=agent_data.get('tools', []),
                description=agent_data.get('description')
            )
            agents.append(agent_config)
        
        # Parsear fluxos de comunicação
        communication_flows = []
        flows_data = config_data.get('communication_flow', [])
        
        for flow_data in flows_data:
            flow = CommunicationFlow(
                from_agent=flow_data['from'],
                to_agents=flow_data['to'] if isinstance(flow_data['to'], list) else [flow_data['to']],
                conditions=flow_data.get('conditions', {})
            )
            communication_flows.append(flow)
        
        # Configurações globais
        global_settings = config_data.get('global_settings', {})
        
        return NexusConfig(
            main_agent=main_agent,
            agents=agents,
            communication_flows=communication_flows,
            global_settings=global_settings
        )
    
    @staticmethod
    def create_example_config() -> Dict[str, Any]:
        """
        Cria um exemplo de configuração para referência.
        
        Returns:
            Dict: Configuração de exemplo
        """
        return {
            'main_agent': 'project_manager',
            'agents': [
                {
                    'name': 'project_manager',
                    'description': 'Gerente de projetos responsável por coordenar tarefas',
                    'prompt': '''Você é um gerente de projetos de IA experiente. 
Sua responsabilidade é analisar solicitações, quebrá-las em subtarefas 
e delegar para os especialistas apropriados. Você deve:

1. Analisar a tarefa recebida
2. Identificar que tipo de especialista é necessário
3. Formular subtarefas claras
4. Delegar para o agente apropriado

Agentes disponíveis para delegação:
- data_analyst: Para análise de dados e coleta de informações
- report_writer: Para criação de relatórios e documentos

Sempre explique seu raciocínio e seja claro sobre qual agente deve receber a tarefa.''',
                    'llm_config': {
                        'connector': 'openai',
                        'model': 'gpt-4o',
                        'parameters': {
                            'temperature': 0.3,
                            'max_tokens': 1000
                        }
                    },
                    'tools': []
                },
                {
                    'name': 'data_analyst',
                    'description': 'Especialista em análise de dados e coleta de informações',
                    'prompt': '''Você é um analista de dados especializado. 
Sua função é coletar, analisar e processar informações de diversas fontes.
Você tem acesso a ferramentas para:

- Consultar sistemas como Jira e GitLab
- Extrair dados de APIs
- Processar e estruturar informações

Sempre forneça dados estruturados e insights relevantes.
Se precisar de mais processamento dos dados, delegue para o report_writer.''',
                    'llm_config': {
                        'connector': 'openai',
                        'model': 'gpt-4-turbo',
                        'parameters': {
                            'temperature': 0.1
                        }
                    },
                    'tools': ['jira_reader', 'gitlab_reader', 'data_processor']
                },
                {
                    'name': 'report_writer',
                    'description': 'Especialista em criação de relatórios e documentos',
                    'prompt': '''Você é um escritor técnico especializado em relatórios.
Sua função é transformar dados brutos em relatórios bem formatados,
gráficos e documentos profissionais.

Você pode:
- Criar relatórios em PDF
- Gerar gráficos e visualizações
- Formatar documentos técnicos
- Compilar informações de múltiplas fontes

Sempre produza conteúdo claro, bem estruturado e visualmente atrativo.''',
                    'llm_config': {
                        'connector': 'ollama',
                        'model': 'llama3',
                        'parameters': {
                            'temperature': 0.7
                        }
                    },
                    'tools': ['pdf_generator', 'chart_generator', 'document_formatter']
                }
            ],
            'communication_flow': [
                {
                    'from': 'project_manager',
                    'to': ['data_analyst', 'report_writer']
                },
                {
                    'from': 'data_analyst',
                    'to': ['report_writer', 'project_manager']
                },
                {
                    'from': 'report_writer',
                    'to': ['project_manager']
                }
            ],
            'global_settings': {
                'max_iterations': 10,
                'timeout_seconds': 300,
                'log_level': 'INFO',
                'enable_tool_validation': True
            }
        }
    
    @staticmethod
    def save_example_config(output_path: str):
        """
        Salva um arquivo de configuração de exemplo.
        
        Args:
            output_path (str): Caminho onde salvar o arquivo
        """
        example_config = ConfigLoader.create_example_config()
        
        with open(output_path, 'w', encoding='utf-8') as file:
            yaml.dump(example_config, file, default_flow_style=False, 
                     allow_unicode=True, indent=2)
        
        logger.info(f"Configuração de exemplo salva em: {output_path}")


class EnvironmentManager:
    """
    Gerenciador de variáveis de ambiente e configurações sensíveis.
    
    Esta classe é responsável por carregar e gerenciar variáveis de ambiente,
    especialmente chaves de API e outras configurações sensíveis.
    """
    
    @staticmethod
    def load_environment(env_file: str = '.env'):
        """
        Carrega variáveis de ambiente de um arquivo .env.
        
        Args:
            env_file (str): Caminho para o arquivo .env
        """
        env_path = Path(env_file)
        
        if not env_path.exists():
            logger.warning(f"Arquivo .env não encontrado: {env_path}")
            return
        
        try:
            with open(env_path, 'r', encoding='utf-8') as file:
                for line in file:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ[key.strip()] = value.strip()
            
            logger.info(f"Variáveis de ambiente carregadas de: {env_path}")
            
        except Exception as e:
            logger.error(f"Erro ao carregar arquivo .env: {str(e)}")
    
    @staticmethod
    def get_api_key(service: str) -> Optional[str]:
        """
        Obtém chave de API para um serviço específico.
        
        Args:
            service (str): Nome do serviço (ex: 'openai', 'anthropic')
            
        Returns:
            Optional[str]: Chave de API ou None se não encontrada
        """
        key_name = f"{service.upper()}_API_KEY"
        api_key = os.getenv(key_name)
        
        if not api_key:
            logger.warning(f"Chave de API não encontrada para {service}: {key_name}")
        
        return api_key
    
    @staticmethod
    def create_example_env(output_path: str = '.env.example'):
        """
        Cria um arquivo .env de exemplo.
        
        Args:
            output_path (str): Caminho onde salvar o arquivo
        """
        example_content = """# Configurações de API Keys para o Nexus AI Engine
# Copie este arquivo para .env e preencha com suas chaves reais

# OpenAI API Key
OPENAI_API_KEY=your_openai_api_key_here

# Anthropic API Key (Claude)
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Ollama Configuration (para modelos locais)
OLLAMA_BASE_URL=http://localhost:11434

# Jira Configuration
JIRA_URL=https://your-domain.atlassian.net
JIRA_USERNAME=your_email@domain.com
JIRA_API_TOKEN=your_jira_api_token

# GitLab Configuration
GITLAB_URL=https://gitlab.com
GITLAB_TOKEN=your_gitlab_token

# Configurações Gerais
LOG_LEVEL=INFO
DEBUG_MODE=false
"""
        
        with open(output_path, 'w', encoding='utf-8') as file:
            file.write(example_content)
        
        logger.info(f"Arquivo .env de exemplo criado: {output_path}")


def validate_config_file(config_path: str) -> bool:
    """
    Valida um arquivo de configuração sem carregá-lo completamente.
    
    Args:
        config_path (str): Caminho para o arquivo de configuração
        
    Returns:
        bool: True se válido, False caso contrário
    """
    try:
        ConfigLoader.load_from_file(config_path)
        return True
    except Exception as e:
        logger.error(f"Configuração inválida: {str(e)}")
        return False
