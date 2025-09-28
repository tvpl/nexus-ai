"""
Interface web simples para o Nexus AI Engine.

Este módulo fornece uma interface web básica usando Flask para
interagir com o sistema multi-agente através do navegador.
"""

import os
import json
import yaml
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging

try:
    from flask import Flask, render_template_string, request, jsonify, send_from_directory
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False
    logging.warning("Flask não encontrado. Instale com: pip install flask")

from .orchestrator import Orchestrator
from .config import ConfigManager

logger = logging.getLogger(__name__)


class NexusWebUI:
    """
    Interface web para o Nexus AI Engine.
    
    Fornece uma interface simples para interagir com agentes,
    visualizar configurações e monitorar o sistema.
    """
    
    def __init__(self, config_file: str = 'config.yaml'):
        """
        Inicializa a interface web.
        
        Args:
            config_file (str): Arquivo de configuração
        """
        if not FLASK_AVAILABLE:
            raise ImportError("Flask é necessário para a interface web. Instale com: pip install flask")
        
        self.app = Flask(__name__)
        self.app.secret_key = os.urandom(24)
        
        # Configurar Nexus
        self.config_manager = ConfigManager()
        if os.path.exists(config_file):
            self.config_manager.load_config(config_file)
        
        self.orchestrator = Orchestrator(self.config_manager.config)
        
        # Configurar rotas
        self._setup_routes()
        
        # Histórico de conversas
        self.conversation_history = []
    
    def _setup_routes(self):
        """Configura as rotas da aplicação web."""
        
        @self.app.route('/')
        def index():
            """Página principal."""
            return render_template_string(self._get_index_template())
        
        @self.app.route('/api/agents')
        def api_agents():
            """API para listar agentes."""
            try:
                agents = self.orchestrator.get_available_agents()
                agents_info = []
                
                for agent_name in agents:
                    info = self.orchestrator.get_agent_info(agent_name)
                    agents_info.append({
                        'name': agent_name,
                        'description': info.get('description', 'Sem descrição'),
                        'tools': info.get('tools', []),
                        'connector': info.get('connector', 'N/A'),
                        'model': info.get('model', 'N/A')
                    })
                
                return jsonify({'success': True, 'agents': agents_info})
                
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/chat', methods=['POST'])
        def api_chat():
            """API para chat com agentes."""
            try:
                data = request.get_json()
                message = data.get('message', '')
                agent_name = data.get('agent', None)
                
                if not message:
                    return jsonify({'success': False, 'error': 'Mensagem vazia'})
                
                # Processar mensagem
                response = self.orchestrator.process_task(
                    message,
                    preferred_agent=agent_name
                )
                
                # Adicionar ao histórico
                conversation_entry = {
                    'timestamp': datetime.now().isoformat(),
                    'user_message': message,
                    'agent_response': response,
                    'agent_name': agent_name or 'auto'
                }
                
                self.conversation_history.append(conversation_entry)
                
                # Manter apenas últimas 50 conversas
                if len(self.conversation_history) > 50:
                    self.conversation_history = self.conversation_history[-50:]
                
                return jsonify({
                    'success': True,
                    'response': response,
                    'agent_used': agent_name or 'auto'
                })
                
            except Exception as e:
                logger.error(f"Erro no chat: {str(e)}")
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/history')
        def api_history():
            """API para obter histórico de conversas."""
            return jsonify({
                'success': True,
                'history': self.conversation_history[-10:]  # Últimas 10
            })
        
        @self.app.route('/api/status')
        def api_status():
            """API para status do sistema."""
            try:
                # Status dos conectores
                from .connectors.registry import get_connector_registry
                connector_registry = get_connector_registry()
                configs = self.config_manager.config.get('connectors', {})
                connector_results = connector_registry.test_all_connectors(configs)
                
                # Status das tools
                from .tools.registry import get_tool_registry
                tools_dir = self.config_manager.config.get('tools_directory', './tools')
                tool_registry = get_tool_registry(tools_dir)
                tool_results = tool_registry.test_all_tools()
                
                # Compilar status
                status = {
                    'connectors': {
                        'total': len(connector_results),
                        'working': sum(1 for r in connector_results.values() if r.get('status') == 'success'),
                        'details': connector_results
                    },
                    'tools': {
                        'total': len(tool_results),
                        'working': sum(1 for r in tool_results.values() if r.success),
                        'details': {name: {'success': r.success, 'message': r.message} 
                                  for name, r in tool_results.items()}
                    },
                    'agents': {
                        'total': len(self.orchestrator.get_available_agents()),
                        'list': self.orchestrator.get_available_agents()
                    }
                }
                
                return jsonify({'success': True, 'status': status})
                
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/config')
        def api_config():
            """API para visualizar configuração."""
            try:
                # Remover informações sensíveis
                safe_config = self._sanitize_config(self.config_manager.config)
                return jsonify({'success': True, 'config': safe_config})
                
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
    
    def _sanitize_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Remove informações sensíveis da configuração.
        
        Args:
            config (Dict): Configuração original
            
        Returns:
            Dict: Configuração sanitizada
        """
        import copy
        safe_config = copy.deepcopy(config)
        
        # Remover chaves sensíveis
        sensitive_keys = ['api_key', 'token', 'password', 'secret']
        
        def sanitize_dict(d):
            if isinstance(d, dict):
                for key, value in d.items():
                    if any(sensitive in key.lower() for sensitive in sensitive_keys):
                        d[key] = '***HIDDEN***'
                    else:
                        sanitize_dict(value)
            elif isinstance(d, list):
                for item in d:
                    sanitize_dict(item)
        
        sanitize_dict(safe_config)
        return safe_config
    
    def _get_index_template(self) -> str:
        """
        Retorna o template HTML da página principal.
        
        Returns:
            str: Template HTML
        """
        return """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Nexus AI Engine - Interface Web</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: #333;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .header p {
            font-size: 1.2em;
            opacity: 0.9;
        }
        
        .main-content {
            display: grid;
            grid-template-columns: 1fr 300px;
            gap: 20px;
            margin-bottom: 20px;
        }
        
        .chat-section {
            background: white;
            border-radius: 15px;
            padding: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        
        .sidebar {
            display: flex;
            flex-direction: column;
            gap: 20px;
        }
        
        .card {
            background: white;
            border-radius: 15px;
            padding: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        
        .card h3 {
            margin-bottom: 15px;
            color: #667eea;
        }
        
        .chat-messages {
            height: 400px;
            overflow-y: auto;
            border: 1px solid #eee;
            border-radius: 10px;
            padding: 15px;
            margin-bottom: 20px;
            background: #f9f9f9;
        }
        
        .message {
            margin-bottom: 15px;
            padding: 10px;
            border-radius: 10px;
        }
        
        .message.user {
            background: #667eea;
            color: white;
            margin-left: 20%;
        }
        
        .message.agent {
            background: #e8f2ff;
            color: #333;
            margin-right: 20%;
        }
        
        .message-meta {
            font-size: 0.8em;
            opacity: 0.7;
            margin-bottom: 5px;
        }
        
        .chat-input {
            display: flex;
            gap: 10px;
        }
        
        .chat-input input {
            flex: 1;
            padding: 12px;
            border: 1px solid #ddd;
            border-radius: 25px;
            font-size: 16px;
        }
        
        .chat-input button {
            padding: 12px 20px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-size: 16px;
        }
        
        .chat-input button:hover {
            background: #5a6fd8;
        }
        
        .agent-select {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 10px;
            margin-bottom: 15px;
        }
        
        .status-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 8px 0;
            border-bottom: 1px solid #eee;
        }
        
        .status-item:last-child {
            border-bottom: none;
        }
        
        .status-badge {
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 0.8em;
            font-weight: bold;
        }
        
        .status-badge.success {
            background: #d4edda;
            color: #155724;
        }
        
        .status-badge.error {
            background: #f8d7da;
            color: #721c24;
        }
        
        .loading {
            opacity: 0.6;
            pointer-events: none;
        }
        
        @media (max-width: 768px) {
            .main-content {
                grid-template-columns: 1fr;
            }
            
            .header h1 {
                font-size: 2em;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 Nexus AI Engine</h1>
            <p>Sistema Multi-Agente de IA</p>
        </div>
        
        <div class="main-content">
            <div class="chat-section">
                <h2>💬 Chat com Agentes</h2>
                
                <select id="agentSelect" class="agent-select">
                    <option value="">Seleção automática</option>
                </select>
                
                <div id="chatMessages" class="chat-messages">
                    <div class="message agent">
                        <div class="message-meta">Sistema</div>
                        <div>Olá! Sou o Nexus AI Engine. Como posso ajudá-lo hoje?</div>
                    </div>
                </div>
                
                <div class="chat-input">
                    <input type="text" id="messageInput" placeholder="Digite sua mensagem..." />
                    <button onclick="sendMessage()">Enviar</button>
                </div>
            </div>
            
            <div class="sidebar">
                <div class="card">
                    <h3>🤖 Agentes</h3>
                    <div id="agentsList">
                        <div>Carregando...</div>
                    </div>
                </div>
                
                <div class="card">
                    <h3>📊 Status do Sistema</h3>
                    <div id="systemStatus">
                        <div>Carregando...</div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let agents = [];
        
        // Carregar dados iniciais
        document.addEventListener('DOMContentLoaded', function() {
            loadAgents();
            loadSystemStatus();
            loadHistory();
            
            // Enter para enviar mensagem
            document.getElementById('messageInput').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    sendMessage();
                }
            });
        });
        
        async function loadAgents() {
            try {
                const response = await fetch('/api/agents');
                const data = await response.json();
                
                if (data.success) {
                    agents = data.agents;
                    updateAgentsList();
                    updateAgentSelect();
                }
            } catch (error) {
                console.error('Erro ao carregar agentes:', error);
            }
        }
        
        function updateAgentsList() {
            const container = document.getElementById('agentsList');
            
            if (agents.length === 0) {
                container.innerHTML = '<div>Nenhum agente configurado</div>';
                return;
            }
            
            container.innerHTML = agents.map(agent => `
                <div class="status-item">
                    <div>
                        <strong>${agent.name}</strong><br>
                        <small>${agent.description}</small>
                    </div>
                </div>
            `).join('');
        }
        
        function updateAgentSelect() {
            const select = document.getElementById('agentSelect');
            select.innerHTML = '<option value="">Seleção automática</option>';
            
            agents.forEach(agent => {
                const option = document.createElement('option');
                option.value = agent.name;
                option.textContent = `${agent.name} - ${agent.description}`;
                select.appendChild(option);
            });
        }
        
        async function loadSystemStatus() {
            try {
                const response = await fetch('/api/status');
                const data = await response.json();
                
                if (data.success) {
                    updateSystemStatus(data.status);
                }
            } catch (error) {
                console.error('Erro ao carregar status:', error);
            }
        }
        
        function updateSystemStatus(status) {
            const container = document.getElementById('systemStatus');
            
            const connectorsStatus = status.connectors.working === status.connectors.total ? 'success' : 'error';
            const toolsStatus = status.tools.working === status.tools.total ? 'success' : 'error';
            
            container.innerHTML = `
                <div class="status-item">
                    <span>Conectores</span>
                    <span class="status-badge ${connectorsStatus}">
                        ${status.connectors.working}/${status.connectors.total}
                    </span>
                </div>
                <div class="status-item">
                    <span>Ferramentas</span>
                    <span class="status-badge ${toolsStatus}">
                        ${status.tools.working}/${status.tools.total}
                    </span>
                </div>
                <div class="status-item">
                    <span>Agentes</span>
                    <span class="status-badge success">${status.agents.total}</span>
                </div>
            `;
        }
        
        async function loadHistory() {
            try {
                const response = await fetch('/api/history');
                const data = await response.json();
                
                if (data.success && data.history.length > 0) {
                    const messagesContainer = document.getElementById('chatMessages');
                    messagesContainer.innerHTML = '';
                    
                    data.history.forEach(entry => {
                        addMessage('user', entry.user_message, entry.timestamp);
                        addMessage('agent', entry.agent_response, entry.timestamp, entry.agent_name);
                    });
                }
            } catch (error) {
                console.error('Erro ao carregar histórico:', error);
            }
        }
        
        async function sendMessage() {
            const input = document.getElementById('messageInput');
            const message = input.value.trim();
            
            if (!message) return;
            
            const agentSelect = document.getElementById('agentSelect');
            const selectedAgent = agentSelect.value || null;
            
            // Adicionar mensagem do usuário
            addMessage('user', message);
            input.value = '';
            
            // Mostrar loading
            const loadingMsg = addMessage('agent', 'Processando...', null, 'Sistema');
            
            try {
                const response = await fetch('/api/chat', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        message: message,
                        agent: selectedAgent
                    })
                });
                
                const data = await response.json();
                
                // Remover loading
                loadingMsg.remove();
                
                if (data.success) {
                    addMessage('agent', data.response, null, data.agent_used);
                } else {
                    addMessage('agent', `Erro: ${data.error}`, null, 'Sistema');
                }
                
            } catch (error) {
                loadingMsg.remove();
                addMessage('agent', `Erro de conexão: ${error.message}`, null, 'Sistema');
            }
        }
        
        function addMessage(type, content, timestamp = null, agentName = null) {
            const messagesContainer = document.getElementById('chatMessages');
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${type}`;
            
            const time = timestamp ? new Date(timestamp).toLocaleTimeString() : new Date().toLocaleTimeString();
            const meta = type === 'user' ? 'Você' : (agentName || 'Agente');
            
            messageDiv.innerHTML = `
                <div class="message-meta">${meta} - ${time}</div>
                <div>${content}</div>
            `;
            
            messagesContainer.appendChild(messageDiv);
            messagesContainer.scrollTop = messagesContainer.scrollHeight;
            
            return messageDiv;
        }
    </script>
</body>
</html>
        """
    
    def run(self, host: str = '127.0.0.1', port: int = 5000, debug: bool = False):
        """
        Executa o servidor web.
        
        Args:
            host (str): Host para bind
            port (int): Porta para bind
            debug (bool): Modo debug
        """
        print(f"🌐 Iniciando interface web do Nexus...")
        print(f"📍 Acesse: http://{host}:{port}")
        print(f"🔧 Debug: {'Ativado' if debug else 'Desativado'}")
        print()
        
        self.app.run(host=host, port=port, debug=debug)


def create_app(config_file: str = 'config.yaml') -> Flask:
    """
    Factory function para criar a aplicação Flask.
    
    Args:
        config_file (str): Arquivo de configuração
        
    Returns:
        Flask: Aplicação configurada
    """
    web_ui = NexusWebUI(config_file)
    return web_ui.app


def main():
    """Função principal para executar a interface web standalone."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Interface Web do Nexus AI Engine')
    parser.add_argument('--host', default='127.0.0.1', help='Host para bind')
    parser.add_argument('--port', type=int, default=5000, help='Porta para bind')
    parser.add_argument('--debug', action='store_true', help='Modo debug')
    parser.add_argument('--config', default='config.yaml', help='Arquivo de configuração')
    
    args = parser.parse_args()
    
    try:
        web_ui = NexusWebUI(args.config)
        web_ui.run(host=args.host, port=args.port, debug=args.debug)
    except ImportError as e:
        print(f"❌ Erro: {str(e)}")
        print("💡 Instale as dependências: pip install flask")
        return 1
    except Exception as e:
        print(f"❌ Erro ao iniciar interface web: {str(e)}")
        return 1
    
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())
