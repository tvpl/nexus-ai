"""
Conector para Ollama (modelos locais).

Este módulo implementa o conector para Ollama, permitindo o uso de
modelos de linguagem executados localmente.
"""

import os
import requests
import json
from typing import Dict, Any, List, Optional
import logging

from .base_connector import BaseLLMConnector, LLMResponse

logger = logging.getLogger(__name__)


class OllamaConnector(BaseLLMConnector):
    """
    Conector para Ollama (modelos locais).
    
    Este conector permite comunicação com modelos executados localmente
    através do Ollama, oferecendo uma alternativa aos serviços cloud.
    
    Attributes:
        base_url (str): URL base do servidor Ollama
        default_model (str): Modelo padrão a ser usado
        timeout (int): Timeout para requisições HTTP
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Inicializa o conector Ollama.
        
        Args:
            config (Dict): Configuração do conector
                - base_url: URL do servidor Ollama (padrão: http://localhost:11434)
                - default_model: Modelo padrão (padrão: llama3)
                - timeout: Timeout em segundos (padrão: 60)
        """
        super().__init__("ollama", config)
        
        # Configurações
        self.base_url = self.config.get('base_url', 'http://localhost:11434')
        self.default_model = self.config.get('default_model', 'llama3')
        self.timeout = self.config.get('timeout', 60)
        
        # Remover barra final da URL se presente
        self.base_url = self.base_url.rstrip('/')
        
        logger.info(f"Conector Ollama configurado para {self.base_url}")
    
    def _validate_config(self):
        """
        Valida a configuração específica do Ollama.
        
        Raises:
            ValueError: Se a configuração for inválida
        """
        # Verificar se a URL base é válida
        base_url = self.config.get('base_url', os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434'))
        
        if not base_url:
            raise ValueError("URL base do Ollama não configurada")
        
        # Validar formato da URL
        if not base_url.startswith(('http://', 'https://')):
            raise ValueError("URL base deve começar com http:// ou https://")
        
        self.config['base_url'] = base_url
    
    def invoke(self, prompt: str, model: str = None, **kwargs) -> str:
        """
        Invoca um modelo Ollama com o prompt fornecido.
        
        Args:
            prompt (str): Prompt para o modelo
            model (str): Nome do modelo (opcional)
            **kwargs: Parâmetros adicionais
                - temperature: Controle de aleatoriedade
                - top_p: Controle de diversidade
                - top_k: Número de tokens considerados
                - num_predict: Número máximo de tokens a gerar
                - stream: Se deve fazer streaming da resposta
                
        Returns:
            str: Resposta do modelo
            
        Raises:
            Exception: Se houver erro na comunicação
        """
        model = model or self.default_model
        
        logger.info(f"Invocando modelo Ollama '{model}' com prompt de {len(prompt)} caracteres")
        
        try:
            # Preparar payload para a API
            payload = {
                'model': model,
                'prompt': prompt,
                'stream': False,  # Por padrão, não usar streaming
                'options': {}
            }
            
            # Adicionar parâmetros opcionais
            if 'temperature' in kwargs:
                payload['options']['temperature'] = kwargs['temperature']
            if 'top_p' in kwargs:
                payload['options']['top_p'] = kwargs['top_p']
            if 'top_k' in kwargs:
                payload['options']['top_k'] = kwargs['top_k']
            if 'num_predict' in kwargs:
                payload['options']['num_predict'] = kwargs['num_predict']
            if 'stream' in kwargs:
                payload['stream'] = kwargs['stream']
            
            # Fazer requisição para a API
            url = f"{self.base_url}/api/generate"
            
            response = requests.post(
                url,
                json=payload,
                timeout=self.timeout,
                headers={'Content-Type': 'application/json'}
            )
            
            response.raise_for_status()
            
            # Processar resposta
            result = response.json()
            
            if 'response' not in result:
                raise Exception("Resposta inválida do Ollama: campo 'response' não encontrado")
            
            content = result['response']
            
            # Log de informações de uso se disponível
            if 'eval_count' in result:
                logger.info(f"Tokens gerados: {result.get('eval_count', 'N/A')}")
            
            return content
            
        except requests.exceptions.ConnectionError:
            logger.error(f"Não foi possível conectar ao Ollama em {self.base_url}")
            raise Exception(f"Não foi possível conectar ao Ollama. Verifique se o servidor está rodando em {self.base_url}")
        
        except requests.exceptions.Timeout:
            logger.error(f"Timeout na requisição para Ollama (>{self.timeout}s)")
            raise Exception(f"Timeout na requisição para Ollama")
        
        except requests.exceptions.HTTPError as e:
            logger.error(f"Erro HTTP do Ollama: {e.response.status_code}")
            try:
                error_detail = e.response.json().get('error', str(e))
            except:
                error_detail = str(e)
            raise Exception(f"Erro HTTP do Ollama: {error_detail}")
        
        except Exception as e:
            logger.error(f"Erro inesperado na chamada Ollama: {str(e)}")
            raise Exception(f"Erro na comunicação com Ollama: {str(e)}")
    
    def invoke_with_metadata(self, prompt: str, model: str = None, **kwargs) -> LLMResponse:
        """
        Invoca o modelo e retorna resposta com metadados.
        
        Args:
            prompt (str): Prompt para o modelo
            model (str): Nome do modelo
            **kwargs: Parâmetros adicionais
            
        Returns:
            LLMResponse: Resposta com metadados
        """
        model = model or self.default_model
        
        try:
            # Preparar payload
            payload = {
                'model': model,
                'prompt': prompt,
                'stream': False,
                'options': {}
            }
            
            # Adicionar parâmetros
            for param in ['temperature', 'top_p', 'top_k', 'num_predict']:
                if param in kwargs:
                    payload['options'][param] = kwargs[param]
            
            # Fazer requisição
            url = f"{self.base_url}/api/generate"
            response = requests.post(url, json=payload, timeout=self.timeout)
            response.raise_for_status()
            
            result = response.json()
            content = result['response']
            
            # Extrair metadados
            usage = {}
            if 'eval_count' in result:
                usage['completion_tokens'] = result['eval_count']
            if 'prompt_eval_count' in result:
                usage['prompt_tokens'] = result['prompt_eval_count']
            if 'eval_count' in result and 'prompt_eval_count' in result:
                usage['total_tokens'] = result['eval_count'] + result['prompt_eval_count']
            
            metadata = {
                'eval_duration': result.get('eval_duration'),
                'load_duration': result.get('load_duration'),
                'prompt_eval_duration': result.get('prompt_eval_duration'),
                'total_duration': result.get('total_duration'),
                'done': result.get('done', True)
            }
            
            return LLMResponse(
                content=content,
                model=model,
                usage=usage,
                metadata=metadata
            )
            
        except Exception as e:
            logger.error(f"Erro na chamada com metadados: {str(e)}")
            raise
    
    def get_available_models(self) -> List[str]:
        """
        Retorna lista de modelos disponíveis no Ollama.
        
        Returns:
            List[str]: Lista de modelos instalados
        """
        try:
            url = f"{self.base_url}/api/tags"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            result = response.json()
            
            if 'models' in result:
                return [model['name'] for model in result['models']]
            else:
                logger.warning("Resposta inesperada da API de modelos do Ollama")
                return []
                
        except Exception as e:
            logger.error(f"Erro ao obter modelos disponíveis: {str(e)}")
            # Retornar lista padrão em caso de erro
            return ['llama3', 'llama2', 'mistral', 'codellama']
    
    def test_connection(self) -> bool:
        """
        Testa a conexão com o servidor Ollama.
        
        Returns:
            bool: True se a conexão estiver funcionando
        """
        try:
            # Primeiro, testar se o servidor está respondendo
            url = f"{self.base_url}/api/tags"
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            
            # Depois, testar uma geração simples
            test_response = self.invoke("Hello", model=self.default_model, num_predict=5)
            return bool(test_response and len(test_response.strip()) > 0)
            
        except Exception as e:
            logger.error(f"Teste de conexão Ollama falhou: {str(e)}")
            return False
    
    def pull_model(self, model_name: str) -> bool:
        """
        Baixa um modelo no Ollama.
        
        Args:
            model_name (str): Nome do modelo a ser baixado
            
        Returns:
            bool: True se o download foi bem-sucedido
        """
        try:
            logger.info(f"Iniciando download do modelo '{model_name}'...")
            
            url = f"{self.base_url}/api/pull"
            payload = {'name': model_name}
            
            response = requests.post(
                url,
                json=payload,
                timeout=300,  # Timeout maior para downloads
                stream=True
            )
            response.raise_for_status()
            
            # Processar resposta de streaming
            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        if 'status' in data:
                            logger.info(f"Download status: {data['status']}")
                        if data.get('status') == 'success':
                            logger.info(f"Modelo '{model_name}' baixado com sucesso")
                            return True
                    except json.JSONDecodeError:
                        continue
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao baixar modelo '{model_name}': {str(e)}")
            return False
    
    def delete_model(self, model_name: str) -> bool:
        """
        Remove um modelo do Ollama.
        
        Args:
            model_name (str): Nome do modelo a ser removido
            
        Returns:
            bool: True se a remoção foi bem-sucedida
        """
        try:
            url = f"{self.base_url}/api/delete"
            payload = {'name': model_name}
            
            response = requests.delete(url, json=payload, timeout=30)
            response.raise_for_status()
            
            logger.info(f"Modelo '{model_name}' removido com sucesso")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao remover modelo '{model_name}': {str(e)}")
            return False
    
    def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """
        Obtém informações sobre um modelo específico.
        
        Args:
            model_name (str): Nome do modelo
            
        Returns:
            Optional[Dict]: Informações do modelo ou None se não encontrado
        """
        try:
            url = f"{self.base_url}/api/show"
            payload = {'name': model_name}
            
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            logger.error(f"Erro ao obter informações do modelo '{model_name}': {str(e)}")
            return None
