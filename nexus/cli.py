"""
Interface de linha de comando (CLI) para o Nexus AI Engine.

Este módulo fornece uma interface amigável para interagir com o sistema
multi-agente através da linha de comando.
"""

import os
import sys
import argparse
import json
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional
import logging

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Importações do Nexus
try:
    from .orchestrator import Orchestrator
    from .config import ConfigManager
    from .connectors.registry import get_connector_registry
    from .tools.registry import get_tool_registry
except ImportError:
    # Para execução standalone
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from nexus.orchestrator import Orchestrator
    from nexus.config import ConfigManager
    from nexus.connectors.registry import get_connector_registry
    from nexus.tools.registry import get_tool_registry


class NexusCLI:
    """
    Interface de linha de comando para o Nexus AI Engine.
    
    Esta classe fornece comandos para gerenciar agentes, executar tarefas,
    configurar conectores e tools, e monitorar o sistema.
    """
    
    def __init__(self):
        """Inicializa a CLI do Nexus."""
        self.config_manager = ConfigManager()
        self.orchestrator = None
        self.connector_registry = get_connector_registry()
        self.tool_registry = None
        
    def create_parser(self) -> argparse.ArgumentParser:
        """
        Cria o parser de argumentos da CLI.
        
        Returns:
            argparse.ArgumentParser: Parser configurado
        """
        parser = argparse.ArgumentParser(
            prog='nexus',
            description='Nexus AI Engine - Sistema Multi-Agente de IA',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Exemplos de uso:
  nexus init                          # Inicializar projeto
  nexus agent list                    # Listar agentes
  nexus agent run data_analyst        # Executar agente específico
  nexus task "Analise dados do Jira"  # Executar tarefa
  nexus config show                   # Mostrar configuração
  nexus tools list                    # Listar ferramentas
  nexus connectors test               # Testar conectores
            """
        )
        
        # Argumentos globais
        parser.add_argument(
            '--config', '-c',
            type=str,
            default='config.yaml',
            help='Arquivo de configuração (padrão: config.yaml)'
        )
        
        parser.add_argument(
            '--verbose', '-v',
            action='store_true',
            help='Modo verboso'
        )
        
        parser.add_argument(
            '--debug',
            action='store_true',
            help='Modo debug'
        )
        
        # Subcomandos
        subparsers = parser.add_subparsers(dest='command', help='Comandos disponíveis')
        
        # Comando init
        self._add_init_parser(subparsers)
        
        # Comando agent
        self._add_agent_parser(subparsers)
        
        # Comando task
        self._add_task_parser(subparsers)
        
        # Comando config
        self._add_config_parser(subparsers)
        
        # Comando tools
        self._add_tools_parser(subparsers)
        
        # Comando connectors
        self._add_connectors_parser(subparsers)
        
        # Comando status
        self._add_status_parser(subparsers)
        
        return parser
    
    def _add_init_parser(self, subparsers):
        """Adiciona parser para comando init."""
        init_parser = subparsers.add_parser(
            'init',
            help='Inicializar novo projeto Nexus'
        )
        
        init_parser.add_argument(
            '--template', '-t',
            choices=['basic', 'project_manager', 'data_analyst', 'custom'],
            default='basic',
            help='Template de configuração inicial'
        )
        
        init_parser.add_argument(
            '--force', '-f',
            action='store_true',
            help='Sobrescrever arquivos existentes'
        )
    
    def _add_agent_parser(self, subparsers):
        """Adiciona parser para comandos de agente."""
        agent_parser = subparsers.add_parser(
            'agent',
            help='Gerenciar agentes'
        )
        
        agent_subparsers = agent_parser.add_subparsers(dest='agent_action')
        
        # agent list
        agent_subparsers.add_parser('list', help='Listar agentes configurados')
        
        # agent run
        run_parser = agent_subparsers.add_parser('run', help='Executar agente')
        run_parser.add_argument('agent_name', help='Nome do agente')
        run_parser.add_argument('--input', '-i', help='Entrada para o agente')
        run_parser.add_argument('--interactive', action='store_true', help='Modo interativo')
        
        # agent create
        create_parser = agent_subparsers.add_parser('create', help='Criar novo agente')
        create_parser.add_argument('name', help='Nome do agente')
        create_parser.add_argument('--prompt', help='Prompt do agente')
        create_parser.add_argument('--tools', nargs='+', help='Tools do agente')
        create_parser.add_argument('--connector', help='Conector de IA')
        
        # agent info
        info_parser = agent_subparsers.add_parser('info', help='Informações do agente')
        info_parser.add_argument('agent_name', help='Nome do agente')
    
    def _add_task_parser(self, subparsers):
        """Adiciona parser para comando task."""
        task_parser = subparsers.add_parser(
            'task',
            help='Executar tarefa'
        )
        
        task_parser.add_argument(
            'description',
            help='Descrição da tarefa'
        )
        
        task_parser.add_argument(
            '--agent', '-a',
            help='Agente específico para executar a tarefa'
        )
        
        task_parser.add_argument(
            '--output', '-o',
            help='Arquivo de saída para o resultado'
        )
    
    def _add_config_parser(self, subparsers):
        """Adiciona parser para comandos de configuração."""
        config_parser = subparsers.add_parser(
            'config',
            help='Gerenciar configuração'
        )
        
        config_subparsers = config_parser.add_subparsers(dest='config_action')
        
        # config show
        config_subparsers.add_parser('show', help='Mostrar configuração atual')
        
        # config validate
        config_subparsers.add_parser('validate', help='Validar configuração')
        
        # config set
        set_parser = config_subparsers.add_parser('set', help='Definir valor de configuração')
        set_parser.add_argument('key', help='Chave da configuração')
        set_parser.add_argument('value', help='Valor da configuração')
        
        # config get
        get_parser = config_subparsers.add_parser('get', help='Obter valor de configuração')
        get_parser.add_argument('key', help='Chave da configuração')
    
    def _add_tools_parser(self, subparsers):
        """Adiciona parser para comandos de tools."""
        tools_parser = subparsers.add_parser(
            'tools',
            help='Gerenciar ferramentas'
        )
        
        tools_subparsers = tools_parser.add_subparsers(dest='tools_action')
        
        # tools list
        tools_subparsers.add_parser('list', help='Listar ferramentas disponíveis')
        
        # tools test
        test_parser = tools_subparsers.add_parser('test', help='Testar ferramenta')
        test_parser.add_argument('tool_name', nargs='?', help='Nome da ferramenta (todas se omitido)')
        
        # tools info
        info_parser = tools_subparsers.add_parser('info', help='Informações da ferramenta')
        info_parser.add_argument('tool_name', help='Nome da ferramenta')
        
        # tools reload
        tools_subparsers.add_parser('reload', help='Recarregar ferramentas')
    
    def _add_connectors_parser(self, subparsers):
        """Adiciona parser para comandos de conectores."""
        connectors_parser = subparsers.add_parser(
            'connectors',
            help='Gerenciar conectores de IA'
        )
        
        connectors_subparsers = connectors_parser.add_subparsers(dest='connectors_action')
        
        # connectors list
        connectors_subparsers.add_parser('list', help='Listar conectores disponíveis')
        
        # connectors test
        test_parser = connectors_subparsers.add_parser('test', help='Testar conector')
        test_parser.add_argument('connector_name', nargs='?', help='Nome do conector (todos se omitido)')
        
        # connectors info
        info_parser = connectors_subparsers.add_parser('info', help='Informações do conector')
        info_parser.add_argument('connector_name', help='Nome do conector')
    
    def _add_status_parser(self, subparsers):
        """Adiciona parser para comando status."""
        subparsers.add_parser(
            'status',
            help='Status do sistema'
        )
    
    def run(self, args: List[str] = None) -> int:
        """
        Executa a CLI com os argumentos fornecidos.
        
        Args:
            args (List[str]): Argumentos da linha de comando
            
        Returns:
            int: Código de saída (0 = sucesso, 1 = erro)
        """
        parser = self.create_parser()
        parsed_args = parser.parse_args(args)
        
        # Configurar logging
        if parsed_args.debug:
            logging.getLogger().setLevel(logging.DEBUG)
        elif parsed_args.verbose:
            logging.getLogger().setLevel(logging.INFO)
        else:
            logging.getLogger().setLevel(logging.WARNING)
        
        try:
            # Carregar configuração
            if os.path.exists(parsed_args.config):
                self.config_manager.load_config(parsed_args.config)
            
            # Executar comando
            if not parsed_args.command:
                parser.print_help()
                return 0
            
            return self._execute_command(parsed_args)
            
        except Exception as e:
            logger.error(f"Erro na execução: {str(e)}")
            if parsed_args.debug:
                import traceback
                traceback.print_exc()
            return 1
    
    def _execute_command(self, args) -> int:
        """
        Executa o comando especificado.
        
        Args:
            args: Argumentos parseados
            
        Returns:
            int: Código de saída
        """
        command = args.command
        
        if command == 'init':
            return self._cmd_init(args)
        elif command == 'agent':
            return self._cmd_agent(args)
        elif command == 'task':
            return self._cmd_task(args)
        elif command == 'config':
            return self._cmd_config(args)
        elif command == 'tools':
            return self._cmd_tools(args)
        elif command == 'connectors':
            return self._cmd_connectors(args)
        elif command == 'status':
            return self._cmd_status(args)
        else:
            print(f"Comando desconhecido: {command}")
            return 1
    
    def _cmd_init(self, args) -> int:
        """Executa comando init."""
        print("🚀 Inicializando projeto Nexus...")
        
        config_file = 'config.yaml'
        
        if os.path.exists(config_file) and not args.force:
            print(f"❌ Arquivo {config_file} já existe. Use --force para sobrescrever.")
            return 1
        
        # Criar configuração baseada no template
        template_config = self._get_template_config(args.template)
        
        # Salvar configuração
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(template_config, f, default_flow_style=False, allow_unicode=True)
        
        # Criar diretórios
        os.makedirs('tools', exist_ok=True)
        os.makedirs('logs', exist_ok=True)
        os.makedirs('outputs', exist_ok=True)
        
        # Criar arquivo .env de exemplo
        env_content = """# Configurações do Nexus AI Engine
# Copie este arquivo para .env e configure suas chaves

# OpenAI
OPENAI_API_KEY=sua_chave_openai_aqui

# Ollama (se usando modelos locais)
OLLAMA_BASE_URL=http://localhost:11434

# Jira (se usando jira_reader tool)
JIRA_URL=https://sua-empresa.atlassian.net
JIRA_USERNAME=seu-email@empresa.com
JIRA_API_TOKEN=seu_token_jira

# GitLab (se usando gitlab_reader tool)
GITLAB_URL=https://gitlab.empresa.com
GITLAB_TOKEN=seu_token_gitlab

# Slack (se usando slack_notifier tool)
SLACK_BOT_TOKEN=xoxb-seu-token-slack
"""
        
        with open('.env.example', 'w', encoding='utf-8') as f:
            f.write(env_content)
        
        print(f"✅ Projeto inicializado com template '{args.template}'")
        print(f"📁 Arquivos criados:")
        print(f"   - {config_file}")
        print(f"   - .env.example")
        print(f"   - tools/ (diretório)")
        print(f"   - logs/ (diretório)")
        print(f"   - outputs/ (diretório)")
        print()
        print("📋 Próximos passos:")
        print("   1. Copie .env.example para .env e configure suas chaves de API")
        print("   2. Execute 'nexus config validate' para verificar a configuração")
        print("   3. Execute 'nexus agent list' para ver os agentes disponíveis")
        print("   4. Execute 'nexus task \"sua tarefa aqui\"' para começar")
        
        return 0
    
    def _cmd_agent(self, args) -> int:
        """Executa comandos de agente."""
        action = args.agent_action
        
        if not action:
            print("❌ Ação do agente não especificada. Use: list, run, create, info")
            return 1
        
        # Inicializar orquestrador se necessário
        if not self.orchestrator:
            self.orchestrator = Orchestrator(self.config_manager.config)
        
        if action == 'list':
            agents = self.orchestrator.get_available_agents()
            if not agents:
                print("📭 Nenhum agente configurado.")
                return 0
            
            print("🤖 Agentes disponíveis:")
            for agent_name in agents:
                agent_info = self.orchestrator.get_agent_info(agent_name)
                print(f"   - {agent_name}: {agent_info.get('description', 'Sem descrição')}")
            
        elif action == 'run':
            agent_name = args.agent_name
            
            if args.interactive:
                return self._run_interactive_agent(agent_name)
            else:
                user_input = args.input or input("💬 Digite sua mensagem: ")
                result = self.orchestrator.process_task(user_input, preferred_agent=agent_name)
                print(f"🤖 {agent_name}: {result}")
        
        elif action == 'create':
            # TODO: Implementar criação de agente via CLI
            print("🚧 Funcionalidade em desenvolvimento. Edite o arquivo config.yaml manualmente.")
            
        elif action == 'info':
            agent_name = args.agent_name
            info = self.orchestrator.get_agent_info(agent_name)
            
            if not info:
                print(f"❌ Agente '{agent_name}' não encontrado.")
                return 1
            
            print(f"🤖 Informações do agente '{agent_name}':")
            print(f"   Descrição: {info.get('description', 'N/A')}")
            print(f"   Conector: {info.get('connector', 'N/A')}")
            print(f"   Tools: {', '.join(info.get('tools', []))}")
            print(f"   Modelo: {info.get('model', 'N/A')}")
        
        return 0
    
    def _cmd_task(self, args) -> int:
        """Executa comando task."""
        if not self.orchestrator:
            self.orchestrator = Orchestrator(self.config_manager.config)
        
        print(f"🎯 Executando tarefa: {args.description}")
        
        try:
            result = self.orchestrator.process_task(
                args.description,
                preferred_agent=args.agent
            )
            
            print(f"✅ Resultado:")
            print(result)
            
            # Salvar resultado se especificado
            if args.output:
                with open(args.output, 'w', encoding='utf-8') as f:
                    f.write(result)
                print(f"💾 Resultado salvo em: {args.output}")
            
        except Exception as e:
            print(f"❌ Erro na execução da tarefa: {str(e)}")
            return 1
        
        return 0
    
    def _cmd_config(self, args) -> int:
        """Executa comandos de configuração."""
        action = args.config_action
        
        if not action:
            print("❌ Ação de configuração não especificada. Use: show, validate, set, get")
            return 1
        
        if action == 'show':
            print("⚙️ Configuração atual:")
            print(yaml.dump(self.config_manager.config, default_flow_style=False))
            
        elif action == 'validate':
            try:
                self.config_manager.validate_config()
                print("✅ Configuração válida!")
            except Exception as e:
                print(f"❌ Configuração inválida: {str(e)}")
                return 1
                
        elif action == 'set':
            # TODO: Implementar set de configuração
            print("🚧 Funcionalidade em desenvolvimento.")
            
        elif action == 'get':
            # TODO: Implementar get de configuração
            print("🚧 Funcionalidade em desenvolvimento.")
        
        return 0
    
    def _cmd_tools(self, args) -> int:
        """Executa comandos de tools."""
        action = args.tools_action
        
        if not action:
            print("❌ Ação de tools não especificada. Use: list, test, info, reload")
            return 1
        
        # Inicializar registry de tools
        if not self.tool_registry:
            tools_dir = self.config_manager.config.get('tools_directory', './tools')
            self.tool_registry = get_tool_registry(tools_dir)
        
        if action == 'list':
            tools = self.tool_registry.get_available_tools()
            if not tools:
                print("📭 Nenhuma ferramenta encontrada.")
                return 0
            
            print("🔧 Ferramentas disponíveis:")
            for tool_name in tools:
                tool_info = self.tool_registry.get_tool_info(tool_name)
                description = tool_info.get('description', 'Sem descrição') if tool_info else 'Erro ao carregar'
                print(f"   - {tool_name}: {description}")
        
        elif action == 'test':
            if args.tool_name:
                # Testar ferramenta específica
                result = self.tool_registry.test_tool(args.tool_name)
                status = "✅" if result.success else "❌"
                print(f"{status} {args.tool_name}: {result.message}")
            else:
                # Testar todas as ferramentas
                results = self.tool_registry.test_all_tools()
                print("🧪 Testando todas as ferramentas:")
                for tool_name, result in results.items():
                    status = "✅" if result.success else "❌"
                    print(f"   {status} {tool_name}: {result.message}")
        
        elif action == 'info':
            tool_name = args.tool_name
            info = self.tool_registry.get_tool_info(tool_name)
            
            if not info:
                print(f"❌ Ferramenta '{tool_name}' não encontrada.")
                return 1
            
            print(f"🔧 Informações da ferramenta '{tool_name}':")
            print(f"   Descrição: {info.get('description', 'N/A')}")
            print(f"   Versão: {info.get('version', 'N/A')}")
            print(f"   Categoria: {info.get('category', 'N/A')}")
            print(f"   Classe: {info.get('type', 'N/A')}")
        
        elif action == 'reload':
            self.tool_registry.reload_tools()
            print("🔄 Ferramentas recarregadas.")
        
        return 0
    
    def _cmd_connectors(self, args) -> int:
        """Executa comandos de conectores."""
        action = args.connectors_action
        
        if not action:
            print("❌ Ação de conectores não especificada. Use: list, test, info")
            return 1
        
        if action == 'list':
            connectors = self.connector_registry.get_available_connectors()
            print("🔌 Conectores disponíveis:")
            for connector_name in connectors:
                info = self.connector_registry.get_connector_info(connector_name)
                description = info.get('doc', 'Sem descrição') if info else 'Erro ao carregar'
                print(f"   - {connector_name}: {description}")
        
        elif action == 'test':
            configs = self.config_manager.config.get('connectors', {})
            
            if args.connector_name:
                # Testar conector específico
                config = configs.get(args.connector_name, {})
                result = self.connector_registry.test_connector(args.connector_name, config)
                status = "✅" if result.get('status') == 'success' else "❌"
                print(f"{status} {args.connector_name}: {result.get('status', 'erro')}")
                if 'error' in result:
                    print(f"   Erro: {result['error']}")
            else:
                # Testar todos os conectores
                results = self.connector_registry.test_all_connectors(configs)
                print("🧪 Testando todos os conectores:")
                for connector_name, result in results.items():
                    status = "✅" if result.get('status') == 'success' else "❌"
                    print(f"   {status} {connector_name}: {result.get('status', 'erro')}")
                    if 'error' in result:
                        print(f"      Erro: {result['error']}")
        
        elif action == 'info':
            connector_name = args.connector_name
            info = self.connector_registry.get_connector_info(connector_name)
            
            if not info:
                print(f"❌ Conector '{connector_name}' não encontrado.")
                return 1
            
            print(f"🔌 Informações do conector '{connector_name}':")
            print(f"   Classe: {info.get('class', 'N/A')}")
            print(f"   Módulo: {info.get('module', 'N/A')}")
            print(f"   Descrição: {info.get('doc', 'N/A')}")
        
        return 0
    
    def _cmd_status(self, args) -> int:
        """Executa comando status."""
        print("📊 Status do Sistema Nexus")
        print("=" * 40)
        
        # Status da configuração
        try:
            self.config_manager.validate_config()
            print("✅ Configuração: Válida")
        except Exception as e:
            print(f"❌ Configuração: Inválida ({str(e)})")
        
        # Status dos conectores
        configs = self.config_manager.config.get('connectors', {})
        connector_results = self.connector_registry.test_all_connectors(configs)
        
        working_connectors = sum(1 for r in connector_results.values() if r.get('status') == 'success')
        total_connectors = len(connector_results)
        
        print(f"🔌 Conectores: {working_connectors}/{total_connectors} funcionando")
        
        # Status das tools
        if not self.tool_registry:
            tools_dir = self.config_manager.config.get('tools_directory', './tools')
            self.tool_registry = get_tool_registry(tools_dir)
        
        tool_results = self.tool_registry.test_all_tools()
        working_tools = sum(1 for r in tool_results.values() if r.success)
        total_tools = len(tool_results)
        
        print(f"🔧 Ferramentas: {working_tools}/{total_tools} funcionando")
        
        # Status dos agentes
        if not self.orchestrator:
            self.orchestrator = Orchestrator(self.config_manager.config)
        
        agents = self.orchestrator.get_available_agents()
        print(f"🤖 Agentes: {len(agents)} configurados")
        
        return 0
    
    def _run_interactive_agent(self, agent_name: str) -> int:
        """
        Executa agente em modo interativo.
        
        Args:
            agent_name (str): Nome do agente
            
        Returns:
            int: Código de saída
        """
        print(f"🤖 Modo interativo com agente '{agent_name}'")
        print("Digite 'quit' ou 'exit' para sair")
        print("-" * 40)
        
        while True:
            try:
                user_input = input(f"\n💬 Você: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'sair']:
                    print("👋 Até logo!")
                    break
                
                if not user_input:
                    continue
                
                print(f"🤖 {agent_name}: ", end="", flush=True)
                result = self.orchestrator.process_task(user_input, preferred_agent=agent_name)
                print(result)
                
            except KeyboardInterrupt:
                print("\n👋 Até logo!")
                break
            except Exception as e:
                print(f"\n❌ Erro: {str(e)}")
        
        return 0
    
    def _get_template_config(self, template: str) -> Dict[str, Any]:
        """
        Obtém configuração baseada no template.
        
        Args:
            template (str): Nome do template
            
        Returns:
            Dict: Configuração do template
        """
        base_config = {
            'version': '1.0',
            'connectors': {
                'openai': {
                    'type': 'openai',
                    'api_key': '${OPENAI_API_KEY}',
                    'default_model': 'gpt-4o'
                },
                'ollama': {
                    'type': 'ollama',
                    'base_url': '${OLLAMA_BASE_URL:-http://localhost:11434}',
                    'default_model': 'llama3'
                }
            },
            'tools_directory': './tools',
            'logging': {
                'level': 'INFO',
                'file': 'logs/nexus.log'
            }
        }
        
        if template == 'basic':
            base_config['agents'] = [
                {
                    'name': 'assistant',
                    'description': 'Assistente geral',
                    'prompt': 'Você é um assistente útil e prestativo.',
                    'connector': 'openai',
                    'model': 'gpt-4o',
                    'tools': []
                }
            ]
        
        elif template == 'project_manager':
            base_config['agents'] = [
                {
                    'name': 'project_manager',
                    'description': 'Gerente de projetos especializado',
                    'prompt': '''Você é um gerente de projetos experiente especializado em metodologias ágeis.
Você pode analisar dados do Jira, criar relatórios de status, gerar gráficos de progresso
e fornecer insights sobre o andamento dos projetos.''',
                    'connector': 'openai',
                    'model': 'gpt-4o',
                    'tools': ['jira_reader', 'chart_generator', 'pdf_generator']
                }
            ]
        
        elif template == 'data_analyst':
            base_config['agents'] = [
                {
                    'name': 'data_analyst',
                    'description': 'Analista de dados especializado',
                    'prompt': '''Você é um analista de dados experiente especializado em análise estatística
e visualização de dados. Você pode processar datasets, criar gráficos informativos,
gerar relatórios analíticos e extrair insights valiosos dos dados.''',
                    'connector': 'openai',
                    'model': 'gpt-4o',
                    'tools': ['chart_generator', 'data_analyzer', 'pdf_generator']
                }
            ]
        
        return base_config


def main():
    """Função principal da CLI."""
    cli = NexusCLI()
    return cli.run()


if __name__ == '__main__':
    sys.exit(main())
