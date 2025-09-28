"""
Ferramenta para leitura de dados do Jira.

Esta ferramenta permite aos agentes consultar informações de projetos,
issues, sprints e outros dados do Jira.
"""

import os
import requests
from typing import Dict, Any, List, Optional
import logging

from nexus.tools.base_tool import BaseTool, ToolResult, ToolError

logger = logging.getLogger(__name__)


class JiraReaderTool(BaseTool):
    """
    Ferramenta para consulta de dados do Jira.
    
    Esta ferramenta permite consultar issues, projetos, sprints e outras
    informações do Jira através da API REST.
    
    Configuração necessária:
    - jira_url: URL da instância Jira
    - username: Nome de usuário ou email
    - api_token: Token de API do Jira
    """
    
    description = "Consulta informações de projetos, issues e sprints do Jira"
    version = "1.0.0"
    category = "project_management"
    
    def __init__(self, name: str, description: str, version: str = "1.0.0", 
                 config: Dict[str, Any] = None):
        """
        Inicializa a ferramenta Jira.
        
        Args:
            name (str): Nome da ferramenta
            description (str): Descrição da ferramenta
            version (str): Versão da ferramenta
            config (Dict): Configuração da ferramenta
        """
        super().__init__(name, description, version, config)
        
        # Configurar cliente Jira
        self.jira_url = self.config.get('jira_url', '').rstrip('/')
        self.username = self.config.get('username', '')
        self.api_token = self.config.get('api_token', '')
        
        # Configurar autenticação
        self.auth = (self.username, self.api_token) if self.username and self.api_token else None
        
        # Headers padrão
        self.headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
    
    def _validate_config(self):
        """
        Valida a configuração da ferramenta Jira.
        
        Raises:
            ToolError: Se a configuração for inválida
        """
        # Verificar URL do Jira
        jira_url = self.config.get('jira_url') or os.getenv('JIRA_URL')
        if not jira_url:
            raise ToolError(
                "URL do Jira não configurada. Configure via 'jira_url' ou variável JIRA_URL",
                tool_name=self.name,
                error_code="MISSING_JIRA_URL"
            )
        
        # Verificar credenciais
        username = self.config.get('username') or os.getenv('JIRA_USERNAME')
        api_token = self.config.get('api_token') or os.getenv('JIRA_API_TOKEN')
        
        if not username or not api_token:
            raise ToolError(
                "Credenciais do Jira não configuradas. Configure username/api_token ou variáveis JIRA_USERNAME/JIRA_API_TOKEN",
                tool_name=self.name,
                error_code="MISSING_CREDENTIALS"
            )
        
        self.config.update({
            'jira_url': jira_url,
            'username': username,
            'api_token': api_token
        })
    
    def execute(self, **kwargs) -> ToolResult:
        """
        Executa consulta no Jira.
        
        Args:
            action (str): Ação a ser executada ('get_issues', 'get_project', 'get_sprint', etc.)
            project_key (str): Chave do projeto (opcional)
            jql (str): Query JQL personalizada (opcional)
            issue_key (str): Chave da issue específica (opcional)
            sprint_id (int): ID do sprint (opcional)
            max_results (int): Número máximo de resultados (padrão: 50)
            
        Returns:
            ToolResult: Resultado da consulta
        """
        action = kwargs.get('action', 'get_issues')
        
        try:
            if action == 'get_issues':
                return self._get_issues(**kwargs)
            elif action == 'get_project':
                return self._get_project(**kwargs)
            elif action == 'get_sprint':
                return self._get_sprint(**kwargs)
            elif action == 'get_issue':
                return self._get_issue(**kwargs)
            elif action == 'search_jql':
                return self._search_jql(**kwargs)
            else:
                raise ToolError(
                    f"Ação '{action}' não suportada",
                    tool_name=self.name,
                    error_code="UNSUPPORTED_ACTION"
                )
                
        except ToolError:
            raise
        except Exception as e:
            raise ToolError(
                f"Erro na execução: {str(e)}",
                tool_name=self.name,
                error_code="EXECUTION_ERROR"
            )
    
    def _get_issues(self, **kwargs) -> ToolResult:
        """
        Obtém lista de issues.
        
        Returns:
            ToolResult: Lista de issues
        """
        project_key = kwargs.get('project_key')
        max_results = kwargs.get('max_results', 50)
        
        # Construir JQL
        jql_parts = []
        if project_key:
            jql_parts.append(f"project = {project_key}")
        
        jql = " AND ".join(jql_parts) if jql_parts else "order by created DESC"
        
        # Fazer requisição
        url = f"{self.jira_url}/rest/api/3/search"
        params = {
            'jql': jql,
            'maxResults': max_results,
            'fields': 'summary,status,assignee,created,updated,priority,issuetype'
        }
        
        response = self._make_request('GET', url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            issues = []
            
            for issue in data.get('issues', []):
                issue_data = {
                    'key': issue['key'],
                    'summary': issue['fields']['summary'],
                    'status': issue['fields']['status']['name'],
                    'assignee': issue['fields']['assignee']['displayName'] if issue['fields']['assignee'] else 'Não atribuído',
                    'created': issue['fields']['created'],
                    'updated': issue['fields']['updated'],
                    'priority': issue['fields']['priority']['name'] if issue['fields']['priority'] else 'Sem prioridade',
                    'issue_type': issue['fields']['issuetype']['name']
                }
                issues.append(issue_data)
            
            return ToolResult(
                success=True,
                data=issues,
                message=f"Encontradas {len(issues)} issues",
                metadata={
                    'total': data.get('total', len(issues)),
                    'max_results': max_results,
                    'jql': jql
                }
            )
        else:
            raise ToolError(
                f"Erro na API Jira: {response.status_code} - {response.text}",
                tool_name=self.name,
                error_code="API_ERROR"
            )
    
    def _get_project(self, **kwargs) -> ToolResult:
        """
        Obtém informações de um projeto.
        
        Returns:
            ToolResult: Informações do projeto
        """
        project_key = kwargs.get('project_key')
        
        if not project_key:
            raise ToolError(
                "project_key é obrigatório para get_project",
                tool_name=self.name,
                error_code="MISSING_PARAMETER"
            )
        
        url = f"{self.jira_url}/rest/api/3/project/{project_key}"
        response = self._make_request('GET', url)
        
        if response.status_code == 200:
            project = response.json()
            
            project_data = {
                'key': project['key'],
                'name': project['name'],
                'description': project.get('description', ''),
                'lead': project['lead']['displayName'] if project.get('lead') else 'Não definido',
                'project_type': project.get('projectTypeKey', ''),
                'url': project.get('self', '')
            }
            
            return ToolResult(
                success=True,
                data=project_data,
                message=f"Projeto '{project_key}' encontrado"
            )
        else:
            raise ToolError(
                f"Projeto '{project_key}' não encontrado: {response.status_code}",
                tool_name=self.name,
                error_code="PROJECT_NOT_FOUND"
            )
    
    def _get_issue(self, **kwargs) -> ToolResult:
        """
        Obtém detalhes de uma issue específica.
        
        Returns:
            ToolResult: Detalhes da issue
        """
        issue_key = kwargs.get('issue_key')
        
        if not issue_key:
            raise ToolError(
                "issue_key é obrigatório para get_issue",
                tool_name=self.name,
                error_code="MISSING_PARAMETER"
            )
        
        url = f"{self.jira_url}/rest/api/3/issue/{issue_key}"
        response = self._make_request('GET', url)
        
        if response.status_code == 200:
            issue = response.json()
            fields = issue['fields']
            
            issue_data = {
                'key': issue['key'],
                'summary': fields['summary'],
                'description': fields.get('description', ''),
                'status': fields['status']['name'],
                'assignee': fields['assignee']['displayName'] if fields['assignee'] else 'Não atribuído',
                'reporter': fields['reporter']['displayName'] if fields['reporter'] else 'Não definido',
                'created': fields['created'],
                'updated': fields['updated'],
                'priority': fields['priority']['name'] if fields['priority'] else 'Sem prioridade',
                'issue_type': fields['issuetype']['name'],
                'project': fields['project']['key']
            }
            
            return ToolResult(
                success=True,
                data=issue_data,
                message=f"Issue '{issue_key}' encontrada"
            )
        else:
            raise ToolError(
                f"Issue '{issue_key}' não encontrada: {response.status_code}",
                tool_name=self.name,
                error_code="ISSUE_NOT_FOUND"
            )
    
    def _search_jql(self, **kwargs) -> ToolResult:
        """
        Executa uma busca JQL personalizada.
        
        Returns:
            ToolResult: Resultados da busca
        """
        jql = kwargs.get('jql')
        max_results = kwargs.get('max_results', 50)
        
        if not jql:
            raise ToolError(
                "jql é obrigatório para search_jql",
                tool_name=self.name,
                error_code="MISSING_PARAMETER"
            )
        
        url = f"{self.jira_url}/rest/api/3/search"
        params = {
            'jql': jql,
            'maxResults': max_results
        }
        
        response = self._make_request('GET', url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            
            return ToolResult(
                success=True,
                data=data,
                message=f"Busca JQL executada: {data.get('total', 0)} resultados",
                metadata={'jql': jql, 'max_results': max_results}
            )
        else:
            raise ToolError(
                f"Erro na busca JQL: {response.status_code} - {response.text}",
                tool_name=self.name,
                error_code="JQL_ERROR"
            )
    
    def _make_request(self, method: str, url: str, **kwargs) -> requests.Response:
        """
        Faz uma requisição HTTP para a API do Jira.
        
        Args:
            method (str): Método HTTP
            url (str): URL da requisição
            **kwargs: Parâmetros adicionais para requests
            
        Returns:
            requests.Response: Resposta da requisição
        """
        try:
            response = requests.request(
                method=method,
                url=url,
                auth=self.auth,
                headers=self.headers,
                timeout=30,
                **kwargs
            )
            return response
            
        except requests.exceptions.RequestException as e:
            raise ToolError(
                f"Erro de conexão com Jira: {str(e)}",
                tool_name=self.name,
                error_code="CONNECTION_ERROR"
            )
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        """
        Retorna o schema dos parâmetros da ferramenta.
        
        Returns:
            Dict: Schema dos parâmetros
        """
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": "Ação a ser executada",
                    "enum": ["get_issues", "get_project", "get_issue", "get_sprint", "search_jql"]
                },
                "project_key": {
                    "type": "string",
                    "description": "Chave do projeto Jira (ex: PROJ)"
                },
                "issue_key": {
                    "type": "string",
                    "description": "Chave da issue (ex: PROJ-123)"
                },
                "jql": {
                    "type": "string",
                    "description": "Query JQL personalizada"
                },
                "max_results": {
                    "type": "integer",
                    "description": "Número máximo de resultados",
                    "default": 50,
                    "minimum": 1,
                    "maximum": 1000
                }
            },
            "required": ["action"]
        }
    
    def test(self) -> ToolResult:
        """
        Testa a conexão com o Jira.
        
        Returns:
            ToolResult: Resultado do teste
        """
        try:
            # Testar conexão básica
            url = f"{self.jira_url}/rest/api/3/myself"
            response = self._make_request('GET', url)
            
            if response.status_code == 200:
                user_data = response.json()
                return ToolResult(
                    success=True,
                    message=f"Conexão com Jira OK - Usuário: {user_data.get('displayName', 'N/A')}",
                    data={'user': user_data.get('displayName'), 'jira_url': self.jira_url}
                )
            else:
                return ToolResult(
                    success=False,
                    message=f"Falha na autenticação Jira: {response.status_code}",
                    data={'status_code': response.status_code}
                )
                
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Erro no teste de conexão Jira: {str(e)}",
                data={'error': str(e)}
            )
