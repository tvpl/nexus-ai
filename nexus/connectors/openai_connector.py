"""
Conector para API da OpenAI.

Este módulo implementa o conector específico para a API da OpenAI,
incluindo suporte para modelos GPT-4, GPT-3.5 e outros.
"""

import os
from typing import Dict, Any, List, Optional
import logging

from .base_connector import BaseLLMConnector, LLMResponse

logger = logging.getLogger(__name__)

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("Biblioteca openai não encontrada. Instale com: pip install openai")


class OpenAIConnector(BaseLLMConnector):
    """
    Conector para API da OpenAI.
    
    Este conector implementa a interface BaseLLMConnector para comunicação
    com os modelos da OpenAI (GPT-4, GPT-3.5-turbo, etc.).
    
    Attributes:
        client: Cliente da API OpenAI
        default_model (str): Modelo padrão a ser usado
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Inicializa o conector OpenAI.
        
        Args:
            config (Dict): Configuração do conector
                - api_key: Chave da API OpenAI
                - base_url: URL base da API (opcional)
                - default_model: Modelo padrão (opcional)
                - organization: ID da organização (opcional)
        """
        super().__init__("openai", config)
        
        if not OPENAI_AVAILABLE:
            raise ImportError("Biblioteca openai não está disponível. Instale com: pip install openai")
        
        # Configurar cliente OpenAI
        self._setup_client()
        
        # Modelo padrão
        self.default_model = self.config.get('default_model', 'gpt-4o')
    
    def _validate_config(self):
        """
        Valida a configuração específica da OpenAI.
        
        Raises:
            ValueError: Se a configuração for inválida
        """
        # Verificar chave de API
        api_key = self.config.get('api_key') or os.getenv('OPENAI_API_KEY')
        
        if not api_key:
            raise ValueError(
                "Chave de API da OpenAI não encontrada. "
                "Configure via parâmetro 'api_key' ou variável de ambiente 'OPENAI_API_KEY'"
            )
        
        self.config['api_key'] = api_key
    
    def _setup_client(self):
        """
        Configura o cliente da API OpenAI.
        """
        client_config = {
            'api_key': self.config['api_key']
        }
        
        # URL base personalizada (para proxies ou endpoints alternativos)
        if 'base_url' in self.config:
            client_config['base_url'] = self.config['base_url']
        
        # ID da organização
        if 'organization' in self.config:
            client_config['organization'] = self.config['organization']
        
        self.client = openai.OpenAI(**client_config)
        
        logger.info("Cliente OpenAI configurado com sucesso")
    
    def invoke(self, prompt: str, model: str = None, **kwargs) -> str:
        """
        Invoca um modelo da OpenAI com o prompt fornecido.
        
        Args:
            prompt (str): Prompt para o modelo
            model (str): Nome do modelo (opcional, usa default_model se não especificado)
            **kwargs: Parâmetros adicionais para a API
                - temperature: Controle de aleatoriedade (0.0 a 2.0)
                - max_tokens: Número máximo de tokens na resposta
                - top_p: Controle de diversidade
                - frequency_penalty: Penalidade por frequência
                - presence_penalty: Penalidade por presença
                - stop: Sequências de parada
                
        Returns:
            str: Resposta do modelo
            
        Raises:
            Exception: Se houver erro na comunicação com a API
        """
        model = model or self.default_model
        
        logger.info(f"Invocando modelo OpenAI '{model}' com prompt de {len(prompt)} caracteres")
        
        try:
            # Preparar parâmetros da chamada
            call_params = {
                'model': model,
                'messages': [
                    {'role': 'user', 'content': prompt}
                ],
                'temperature': kwargs.get('temperature', 0.7),
                'max_tokens': kwargs.get('max_tokens', 1000),
            }
            
            # Adicionar parâmetros opcionais se fornecidos
            optional_params = ['top_p', 'frequency_penalty', 'presence_penalty', 'stop']
            for param in optional_params:
                if param in kwargs:
                    call_params[param] = kwargs[param]
            
            # Fazer chamada para a API
            response = self.client.chat.completions.create(**call_params)
            
            # Extrair conteúdo da resposta
            content = response.choices[0].message.content
            
            # Log de uso
            if hasattr(response, 'usage'):
                logger.info(f"Tokens usados: {response.usage.total_tokens} "
                           f"(prompt: {response.usage.prompt_tokens}, "
                           f"completion: {response.usage.completion_tokens})")
            
            return content
            
        except openai.APIError as e:
            logger.error(f"Erro da API OpenAI: {str(e)}")
            raise Exception(f"Erro da API OpenAI: {str(e)}")
        except openai.RateLimitError as e:
            logger.error(f"Limite de taxa excedido: {str(e)}")
            raise Exception(f"Limite de taxa excedido: {str(e)}")
        except openai.AuthenticationError as e:
            logger.error(f"Erro de autenticação: {str(e)}")
            raise Exception(f"Erro de autenticação OpenAI: {str(e)}")
        except Exception as e:
            logger.error(f"Erro inesperado na chamada OpenAI: {str(e)}")
            raise Exception(f"Erro na comunicação com OpenAI: {str(e)}")
    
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
            # Preparar parâmetros
            call_params = {
                'model': model,
                'messages': [{'role': 'user', 'content': prompt}],
                'temperature': kwargs.get('temperature', 0.7),
                'max_tokens': kwargs.get('max_tokens', 1000),
            }
            
            # Fazer chamada
            response = self.client.chat.completions.create(**call_params)
            
            # Extrair informações
            content = response.choices[0].message.content
            usage = response.usage.to_dict() if hasattr(response, 'usage') else {}
            
            metadata = {
                'finish_reason': response.choices[0].finish_reason,
                'created': response.created,
                'response_id': response.id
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
        Retorna lista de modelos disponíveis da OpenAI.
        
        Returns:
            List[str]: Lista de modelos disponíveis
        """
        try:
            models_response = self.client.models.list()
            
            # Filtrar apenas modelos de chat/completion
            chat_models = []
            for model in models_response.data:
                model_id = model.id
                # Incluir modelos GPT e outros modelos de chat
                if any(prefix in model_id for prefix in ['gpt-', 'text-', 'davinci', 'curie', 'babbage', 'ada']):
                    chat_models.append(model_id)
            
            return sorted(chat_models)
            
        except Exception as e:
            logger.error(f"Erro ao obter modelos disponíveis: {str(e)}")
            # Retornar lista padrão em caso de erro
            return [
                'gpt-4o',
                'gpt-4o-mini', 
                'gpt-4-turbo',
                'gpt-4',
                'gpt-3.5-turbo',
                'gpt-3.5-turbo-16k'
            ]
    
    def test_connection(self) -> bool:
        """
        Testa a conexão com a API da OpenAI.
        
        Returns:
            bool: True se a conexão estiver funcionando
        """
        try:
            # Teste simples com modelo padrão
            response = self.invoke("Hello", max_tokens=5)
            return bool(response and len(response.strip()) > 0)
            
        except Exception as e:
            logger.error(f"Teste de conexão OpenAI falhou: {str(e)}")
            return False
    
    def estimate_cost(self, prompt: str, model: str = None, **kwargs) -> Dict[str, Any]:
        """
        Estima o custo de uma chamada para a API.
        
        Args:
            prompt (str): Prompt a ser enviado
            model (str): Modelo a ser usado
            **kwargs: Parâmetros adicionais
            
        Returns:
            Dict: Estimativa de custo e tokens
        """
        model = model or self.default_model
        
        # Estimativa simples baseada no comprimento do prompt
        # Em uma implementação real, você usaria tiktoken para contagem precisa
        estimated_prompt_tokens = len(prompt.split()) * 1.3  # Aproximação
        estimated_completion_tokens = kwargs.get('max_tokens', 1000)
        
        # Preços aproximados (podem estar desatualizados)
        pricing = {
            'gpt-4o': {'input': 0.005, 'output': 0.015},  # por 1K tokens
            'gpt-4-turbo': {'input': 0.01, 'output': 0.03},
            'gpt-4': {'input': 0.03, 'output': 0.06},
            'gpt-3.5-turbo': {'input': 0.001, 'output': 0.002}
        }
        
        model_pricing = pricing.get(model, pricing['gpt-3.5-turbo'])
        
        estimated_cost = (
            (estimated_prompt_tokens / 1000) * model_pricing['input'] +
            (estimated_completion_tokens / 1000) * model_pricing['output']
        )
        
        return {
            'estimated_prompt_tokens': int(estimated_prompt_tokens),
            'estimated_completion_tokens': estimated_completion_tokens,
            'estimated_total_tokens': int(estimated_prompt_tokens + estimated_completion_tokens),
            'estimated_cost_usd': round(estimated_cost, 4),
            'model': model,
            'note': 'Estimativa aproximada - custos reais podem variar'
        }
