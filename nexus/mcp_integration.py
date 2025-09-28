"""
Integração com Model Context Protocol (MCP) para AIgents.

Este módulo implementa suporte completo ao MCP, permitindo que agentes
se conectem a servidores MCP para acessar recursos externos como
APIs, bancos de dados, ferramentas e serviços de forma padronizada.
"""

import json
import asyncio
import subprocess
import logging
from typing import Dict, List, Any, Optional, Union, Callable
from dataclasses import dataclass, asdict
from pathlib import Path
import tempfile
import os
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class MCPResource:
    """Representa um recurso MCP."""
    uri: str
    name: str
    description: Optional[str] = None
    mime_type: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class MCPTool:
    """Representa uma ferramenta MCP."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class MCPPrompt:
    """Representa um prompt MCP."""
    name: str
    description: str
    arguments: List[Dict[str, Any]]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class MCPClient:
    """
    Cliente MCP para comunicação com servidores MCP.
    
    O Model Context Protocol (MCP) é um protocolo padronizado que permite
    que aplicações de IA se conectem a recursos externos de forma segura
    e estruturada.
    """
    
    def __init__(self, server_config: Dict[str, Any]):
        """
        Inicializa o cliente MCP.
        
        Args:
            server_config (Dict): Configuração do servidor MCP
        """
        self.server_config = server_config
        self.server_name = server_config.get('name', 'unknown')
        self.command = server_config.get('command', [])
        self.args = server_config.get('args', [])
        self.env = server_config.get('env', {})
        self.working_dir = server_config.get('working_dir', None)
        
        self.process: Optional[subprocess.Popen] = None
        self.is_connected = False
        
        # Cache de recursos, ferramentas e prompts
        self._resources: List[MCPResource] = []
        self._tools: List[MCPTool] = []
        self._prompts: List[MCPPrompt] = []
        
        # Callbacks para notificações
        self._notification_handlers: Dict[str, Callable] = {}
    
    async def connect(self) -> bool:
        """
        Conecta ao servidor MCP.
        
        Returns:
            bool: True se conectado com sucesso
        """
        try:
            # Preparar ambiente
            env = os.environ.copy()
            env.update(self.env)
            
            # Iniciar processo do servidor MCP
            full_command = self.command + self.args
            
            self.process = subprocess.Popen(
                full_command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                cwd=self.working_dir,
                text=True,
                bufsize=0
            )
            
            # Inicializar conexão MCP
            init_request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "resources": {"subscribe": True},
                        "tools": {},
                        "prompts": {},
                        "logging": {}
                    },
                    "clientInfo": {
                        "name": "AIgents",
                        "version": "1.0.0"
                    }
                }
            }
            
            response = await self._send_request(init_request)
            
            if response and response.get('result'):
                self.is_connected = True
                
                # Descobrir recursos disponíveis
                await self._discover_capabilities()
                
                logger.info(f"Conectado ao servidor MCP: {self.server_name}")
                return True
            else:
                logger.error(f"Falha na inicialização do servidor MCP: {self.server_name}")
                return False
                
        except Exception as e:
            logger.error(f"Erro ao conectar ao servidor MCP {self.server_name}: {str(e)}")
            return False
    
    async def disconnect(self):
        """Desconecta do servidor MCP."""
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            finally:
                self.process = None
                self.is_connected = False
    
    async def _send_request(self, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Envia uma requisição JSON-RPC para o servidor MCP.
        
        Args:
            request (Dict): Requisição JSON-RPC
            
        Returns:
            Dict: Resposta do servidor
        """
        if not self.process or not self.process.stdin:
            return None
        
        try:
            # Enviar requisição
            request_json = json.dumps(request) + '\n'
            self.process.stdin.write(request_json)
            self.process.stdin.flush()
            
            # Ler resposta
            response_line = self.process.stdout.readline()
            if response_line:
                return json.loads(response_line.strip())
            
        except Exception as e:
            logger.error(f"Erro ao enviar requisição MCP: {str(e)}")
        
        return None
    
    async def _discover_capabilities(self):
        """Descobre recursos, ferramentas e prompts disponíveis."""
        # Descobrir recursos
        resources_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "resources/list"
        }
        
        response = await self._send_request(resources_request)
        if response and response.get('result', {}).get('resources'):
            self._resources = [
                MCPResource(**resource) 
                for resource in response['result']['resources']
            ]
        
        # Descobrir ferramentas
        tools_request = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/list"
        }
        
        response = await self._send_request(tools_request)
        if response and response.get('result', {}).get('tools'):
            self._tools = [
                MCPTool(**tool) 
                for tool in response['result']['tools']
            ]
        
        # Descobrir prompts
        prompts_request = {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "prompts/list"
        }
        
        response = await self._send_request(prompts_request)
        if response and response.get('result', {}).get('prompts'):
            self._prompts = [
                MCPPrompt(**prompt) 
                for prompt in response['result']['prompts']
            ]
    
    async def read_resource(self, uri: str) -> Optional[Dict[str, Any]]:
        """
        Lê um recurso MCP.
        
        Args:
            uri (str): URI do recurso
            
        Returns:
            Dict: Conteúdo do recurso
        """
        request = {
            "jsonrpc": "2.0",
            "id": self._get_next_id(),
            "method": "resources/read",
            "params": {
                "uri": uri
            }
        }
        
        response = await self._send_request(request)
        if response and response.get('result'):
            return response['result']
        
        return None
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Chama uma ferramenta MCP.
        
        Args:
            tool_name (str): Nome da ferramenta
            arguments (Dict): Argumentos da ferramenta
            
        Returns:
            Dict: Resultado da ferramenta
        """
        request = {
            "jsonrpc": "2.0",
            "id": self._get_next_id(),
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }
        
        response = await self._send_request(request)
        if response and response.get('result'):
            return response['result']
        
        return None
    
    async def get_prompt(self, prompt_name: str, arguments: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """
        Obtém um prompt MCP.
        
        Args:
            prompt_name (str): Nome do prompt
            arguments (Dict): Argumentos do prompt
            
        Returns:
            Dict: Conteúdo do prompt
        """
        request = {
            "jsonrpc": "2.0",
            "id": self._get_next_id(),
            "method": "prompts/get",
            "params": {
                "name": prompt_name,
                "arguments": arguments or {}
            }
        }
        
        response = await self._send_request(request)
        if response and response.get('result'):
            return response['result']
        
        return None
    
    def get_resources(self) -> List[MCPResource]:
        """Retorna lista de recursos disponíveis."""
        return self._resources.copy()
    
    def get_tools(self) -> List[MCPTool]:
        """Retorna lista de ferramentas disponíveis."""
        return self._tools.copy()
    
    def get_prompts(self) -> List[MCPPrompt]:
        """Retorna lista de prompts disponíveis."""
        return self._prompts.copy()
    
    def _get_next_id(self) -> int:
        """Gera próximo ID para requisições."""
        if not hasattr(self, '_request_id'):
            self._request_id = 5
        self._request_id += 1
        return self._request_id


class MCPManager:
    """
    Gerenciador de múltiplos clientes MCP.
    
    Permite gerenciar conexões com vários servidores MCP
    e fornecer uma interface unificada para os agentes.
    """
    
    def __init__(self, config_file: Optional[str] = None):
        """
        Inicializa o gerenciador MCP.
        
        Args:
            config_file (str): Arquivo de configuração dos servidores MCP
        """
        self.clients: Dict[str, MCPClient] = {}
        self.config_file = config_file
        
        if config_file and os.path.exists(config_file):
            self.load_config(config_file)
    
    def load_config(self, config_file: str):
        """
        Carrega configuração dos servidores MCP.
        
        Args:
            config_file (str): Arquivo de configuração
        """
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            servers = config.get('mcpServers', {})
            
            for server_name, server_config in servers.items():
                server_config['name'] = server_name
                client = MCPClient(server_config)
                self.clients[server_name] = client
                
        except Exception as e:
            logger.error(f"Erro ao carregar configuração MCP: {str(e)}")
    
    async def connect_all(self) -> Dict[str, bool]:
        """
        Conecta a todos os servidores MCP configurados.
        
        Returns:
            Dict: Status de conexão por servidor
        """
        results = {}
        
        for server_name, client in self.clients.items():
            try:
                success = await client.connect()
                results[server_name] = success
            except Exception as e:
                logger.error(f"Erro ao conectar ao servidor {server_name}: {str(e)}")
                results[server_name] = False
        
        return results
    
    async def disconnect_all(self):
        """Desconecta de todos os servidores MCP."""
        for client in self.clients.values():
            await client.disconnect()
    
    def get_client(self, server_name: str) -> Optional[MCPClient]:
        """
        Obtém cliente MCP por nome.
        
        Args:
            server_name (str): Nome do servidor
            
        Returns:
            MCPClient: Cliente MCP ou None
        """
        return self.clients.get(server_name)
    
    def get_all_resources(self) -> Dict[str, List[MCPResource]]:
        """
        Obtém todos os recursos de todos os servidores.
        
        Returns:
            Dict: Recursos por servidor
        """
        all_resources = {}
        
        for server_name, client in self.clients.items():
            if client.is_connected:
                all_resources[server_name] = client.get_resources()
        
        return all_resources
    
    def get_all_tools(self) -> Dict[str, List[MCPTool]]:
        """
        Obtém todas as ferramentas de todos os servidores.
        
        Returns:
            Dict: Ferramentas por servidor
        """
        all_tools = {}
        
        for server_name, client in self.clients.items():
            if client.is_connected:
                all_tools[server_name] = client.get_tools()
        
        return all_tools
    
    def get_all_prompts(self) -> Dict[str, List[MCPPrompt]]:
        """
        Obtém todos os prompts de todos os servidores.
        
        Returns:
            Dict: Prompts por servidor
        """
        all_prompts = {}
        
        for server_name, client in self.clients.items():
            if client.is_connected:
                all_prompts[server_name] = client.get_prompts()
        
        return all_prompts
    
    async def call_tool_by_server(
        self, 
        server_name: str, 
        tool_name: str, 
        arguments: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Chama ferramenta em servidor específico.
        
        Args:
            server_name (str): Nome do servidor
            tool_name (str): Nome da ferramenta
            arguments (Dict): Argumentos
            
        Returns:
            Dict: Resultado da ferramenta
        """
        client = self.get_client(server_name)
        if client and client.is_connected:
            return await client.call_tool(tool_name, arguments)
        return None
    
    async def read_resource_by_server(
        self, 
        server_name: str, 
        uri: str
    ) -> Optional[Dict[str, Any]]:
        """
        Lê recurso de servidor específico.
        
        Args:
            server_name (str): Nome do servidor
            uri (str): URI do recurso
            
        Returns:
            Dict: Conteúdo do recurso
        """
        client = self.get_client(server_name)
        if client and client.is_connected:
            return await client.read_resource(uri)
        return None
    
    def get_connection_status(self) -> Dict[str, bool]:
        """
        Obtém status de conexão de todos os servidores.
        
        Returns:
            Dict: Status por servidor
        """
        return {
            server_name: client.is_connected 
            for server_name, client in self.clients.items()
        }


class MCPToolWrapper:
    """
    Wrapper que permite usar ferramentas MCP como ferramentas AIgents.
    
    Esta classe adapta ferramentas MCP para serem usadas pelo sistema
    de ferramentas nativo do AIgents.
    """
    
    def __init__(self, mcp_manager: MCPManager, server_name: str, tool_name: str):
        """
        Inicializa o wrapper.
        
        Args:
            mcp_manager (MCPManager): Gerenciador MCP
            server_name (str): Nome do servidor MCP
            tool_name (str): Nome da ferramenta MCP
        """
        self.mcp_manager = mcp_manager
        self.server_name = server_name
        self.tool_name = tool_name
        
        # Obter informações da ferramenta
        client = mcp_manager.get_client(server_name)
        if client:
            tools = client.get_tools()
            self.tool_info = next((t for t in tools if t.name == tool_name), None)
        else:
            self.tool_info = None
    
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """
        Executa a ferramenta MCP.
        
        Args:
            **kwargs: Argumentos da ferramenta
            
        Returns:
            Dict: Resultado da execução
        """
        try:
            result = await self.mcp_manager.call_tool_by_server(
                self.server_name, 
                self.tool_name, 
                kwargs
            )
            
            if result:
                return {
                    'success': True,
                    'result': result,
                    'source': f'mcp:{self.server_name}:{self.tool_name}'
                }
            else:
                return {
                    'success': False,
                    'error': 'Ferramenta MCP não retornou resultado',
                    'source': f'mcp:{self.server_name}:{self.tool_name}'
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'source': f'mcp:{self.server_name}:{self.tool_name}'
            }
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        """
        Retorna schema de parâmetros da ferramenta.
        
        Returns:
            Dict: Schema dos parâmetros
        """
        if self.tool_info:
            return self.tool_info.input_schema
        return {}
    
    def get_description(self) -> str:
        """
        Retorna descrição da ferramenta.
        
        Returns:
            str: Descrição
        """
        if self.tool_info:
            return f"[MCP] {self.tool_info.description}"
        return f"Ferramenta MCP: {self.tool_name}"


# Instância global do gerenciador MCP
_mcp_manager = None

def get_mcp_manager(config_file: Optional[str] = None) -> MCPManager:
    """
    Retorna a instância global do gerenciador MCP.
    
    Args:
        config_file (str): Arquivo de configuração
        
    Returns:
        MCPManager: Instância do gerenciador
    """
    global _mcp_manager
    if _mcp_manager is None:
        _mcp_manager = MCPManager(config_file)
    return _mcp_manager


def create_mcp_config_template(output_file: str = "mcp_config.json"):
    """
    Cria um template de configuração MCP.
    
    Args:
        output_file (str): Arquivo de saída
    """
    template = {
        "mcpServers": {
            "filesystem": {
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/allowed/files"],
                "env": {}
            },
            "brave-search": {
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-brave-search"],
                "env": {
                    "BRAVE_API_KEY": "your-brave-api-key"
                }
            },
            "postgres": {
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-postgres", "postgresql://user:password@localhost/dbname"],
                "env": {}
            },
            "github": {
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-github"],
                "env": {
                    "GITHUB_PERSONAL_ACCESS_TOKEN": "your-github-token"
                }
            }
        }
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(template, f, indent=2, ensure_ascii=False)
    
    print(f"Template de configuração MCP criado em: {output_file}")
    print("Edite o arquivo para configurar seus servidores MCP.")
