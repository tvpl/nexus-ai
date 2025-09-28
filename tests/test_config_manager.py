"""
Testes para o ConfigManager do Nexus AI Engine.
"""

import pytest
import tempfile
import os
import yaml
from pathlib import Path

# Importar o módulo a ser testado
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nexus.config import ConfigManager


class TestConfigManager:
    """Testes para a classe ConfigManager."""
    
    def test_load_valid_config(self):
        """Testa o carregamento de uma configuração válida."""
        # Criar um arquivo de configuração temporário
        config_data = {
            'version': '1.0',
            'connectors': {
                'openai': {
                    'type': 'openai',
                    'api_key': 'test-key',
                    'default_model': 'gpt-4o'
                }
            },
            'agents': [
                {
                    'name': 'test_agent',
                    'description': 'Agente de teste',
                    'prompt': 'Você é um agente de teste.',
                    'connector': 'openai',
                    'tools': []
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            config_file = f.name
        
        try:
            # Testar carregamento
            config_manager = ConfigManager()
            config_manager.load_config(config_file)
            
            # Verificar se a configuração foi carregada corretamente
            assert config_manager.config['version'] == '1.0'
            assert 'openai' in config_manager.config['connectors']
            assert len(config_manager.config['agents']) == 1
            assert config_manager.config['agents'][0]['name'] == 'test_agent'
            
        finally:
            # Limpar arquivo temporário
            os.unlink(config_file)
    
    def test_validate_config_success(self):
        """Testa a validação de uma configuração válida."""
        config_manager = ConfigManager()
        config_manager.config = {
            'version': '1.0',
            'connectors': {
                'openai': {
                    'type': 'openai',
                    'api_key': 'test-key'
                }
            },
            'agents': [
                {
                    'name': 'test_agent',
                    'description': 'Agente de teste',
                    'prompt': 'Teste',
                    'connector': 'openai',
                    'tools': []
                }
            ]
        }
        
        # Não deve lançar exceção
        config_manager.validate_config()
    
    def test_validate_config_missing_version(self):
        """Testa a validação com versão ausente."""
        config_manager = ConfigManager()
        config_manager.config = {
            'connectors': {},
            'agents': []
        }
        
        with pytest.raises(ValueError, match="Campo obrigatório 'version' não encontrado"):
            config_manager.validate_config()
    
    def test_validate_config_missing_connectors(self):
        """Testa a validação com conectores ausentes."""
        config_manager = ConfigManager()
        config_manager.config = {
            'version': '1.0',
            'agents': []
        }
        
        with pytest.raises(ValueError, match="Campo obrigatório 'connectors' não encontrado"):
            config_manager.validate_config()
    
    def test_validate_config_missing_agents(self):
        """Testa a validação com agentes ausentes."""
        config_manager = ConfigManager()
        config_manager.config = {
            'version': '1.0',
            'connectors': {}
        }
        
        with pytest.raises(ValueError, match="Campo obrigatório 'agents' não encontrado"):
            config_manager.validate_config()
    
    def test_validate_agent_missing_fields(self):
        """Testa a validação de agente com campos obrigatórios ausentes."""
        config_manager = ConfigManager()
        config_manager.config = {
            'version': '1.0',
            'connectors': {
                'openai': {'type': 'openai', 'api_key': 'test'}
            },
            'agents': [
                {
                    'name': 'test_agent',
                    # Faltando 'description', 'prompt', 'connector'
                    'tools': []
                }
            ]
        }
        
        with pytest.raises(ValueError, match="Agente 'test_agent' está faltando campos obrigatórios"):
            config_manager.validate_config()
    
    def test_validate_agent_invalid_connector(self):
        """Testa a validação de agente com conector inválido."""
        config_manager = ConfigManager()
        config_manager.config = {
            'version': '1.0',
            'connectors': {
                'openai': {'type': 'openai', 'api_key': 'test'}
            },
            'agents': [
                {
                    'name': 'test_agent',
                    'description': 'Teste',
                    'prompt': 'Teste',
                    'connector': 'invalid_connector',
                    'tools': []
                }
            ]
        }
        
        with pytest.raises(ValueError, match="Agente 'test_agent' referencia conector inexistente"):
            config_manager.validate_config()
    
    def test_get_agent_config(self):
        """Testa a obtenção de configuração de um agente específico."""
        config_manager = ConfigManager()
        config_manager.config = {
            'version': '1.0',
            'connectors': {
                'openai': {'type': 'openai', 'api_key': 'test'}
            },
            'agents': [
                {
                    'name': 'agent1',
                    'description': 'Primeiro agente',
                    'prompt': 'Prompt 1',
                    'connector': 'openai',
                    'tools': []
                },
                {
                    'name': 'agent2',
                    'description': 'Segundo agente',
                    'prompt': 'Prompt 2',
                    'connector': 'openai',
                    'tools': []
                }
            ]
        }
        
        # Testar obtenção de agente existente
        agent_config = config_manager.get_agent_config('agent1')
        assert agent_config is not None
        assert agent_config['name'] == 'agent1'
        assert agent_config['description'] == 'Primeiro agente'
        
        # Testar obtenção de agente inexistente
        agent_config = config_manager.get_agent_config('agent_inexistente')
        assert agent_config is None
    
    def test_get_connector_config(self):
        """Testa a obtenção de configuração de um conector específico."""
        config_manager = ConfigManager()
        config_manager.config = {
            'version': '1.0',
            'connectors': {
                'openai': {
                    'type': 'openai',
                    'api_key': 'test-key',
                    'default_model': 'gpt-4o'
                },
                'ollama': {
                    'type': 'ollama',
                    'base_url': 'http://localhost:11434'
                }
            },
            'agents': []
        }
        
        # Testar obtenção de conector existente
        connector_config = config_manager.get_connector_config('openai')
        assert connector_config is not None
        assert connector_config['type'] == 'openai'
        assert connector_config['api_key'] == 'test-key'
        
        # Testar obtenção de conector inexistente
        connector_config = config_manager.get_connector_config('conector_inexistente')
        assert connector_config is None


if __name__ == '__main__':
    pytest.main([__file__])
