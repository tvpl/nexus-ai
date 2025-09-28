# Guia Completo: Integração com Model Context Protocol (MCP) no AIgents

**Autor**: Manus AI  
**Data**: 24 de setembro de 2025

## Sumário

1. [Introdução ao Model Context Protocol](#introdução-ao-model-context-protocol)
2. [Arquitetura MCP no AIgents](#arquitetura-mcp-no-aigents)
3. [Configuração Passo a Passo](#configuração-passo-a-passo)
4. [Criando Servidores MCP Personalizados](#criando-servidores-mcp-personalizados)
5. [Casos de Uso Financeiros](#casos-de-uso-financeiros)
6. [Boas Práticas e Segurança](#boas-práticas-e-segurança)
7. [Troubleshooting](#troubleshooting)

## Introdução ao Model Context Protocol

O **Model Context Protocol (MCP)** é um protocolo padronizado que permite que modelos de linguagem acessem contexto externo de forma segura e estruturada. No contexto do AIgents, o MCP é fundamental para conectar nossos agentes de IA a bases de conhecimento especializadas, dados em tempo real e sistemas externos.

### Por que usar MCP?

- **Conhecimento Atualizado**: Acesso a informações que não estavam no treinamento do modelo
- **Especialização**: Bases de conhecimento específicas do domínio financeiro
- **Segurança**: Controle granular sobre o que cada agente pode acessar
- **Padronização**: Interface consistente para diferentes fontes de dados

## Arquitetura MCP no AIgents

O AIgents implementa o MCP através de três componentes principais:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│     Agente      │    │  MCP Manager    │    │  MCP Server     │
│                 │◄──►│                 │◄──►│                 │
│ - Faz consultas │    │ - Roteamento    │    │ - Dados         │
│ - Processa resp │    │ - Autenticação  │    │ - Processamento │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Componentes

1. **MCP Manager**: Gerencia conexões e roteamento
2. **MCP Client**: Interface para comunicação com servidores
3. **MCP Server**: Fornece dados e funcionalidades específicas

## Configuração Passo a Passo

### 1. Configuração Básica

No arquivo `config.yaml`, defina os servidores MCP:

```yaml
mcp_servers:
  - name: "financial_data"
    url: "https://api.financialdata.com/mcp/v1"
    auth_type: "api_key"
    auth_config:
      api_key: "${FINANCIAL_DATA_API_KEY}"
    description: "Dados financeiros em tempo real"
    
  - name: "market_reports"
    url: "https://reports.investment.com/mcp"
    auth_type: "oauth2"
    auth_config:
      client_id: "${MARKET_REPORTS_CLIENT_ID}"
      client_secret: "${MARKET_REPORTS_SECRET}"
    description: "Relatórios de análise de mercado"
```

### 2. Configuração de Agentes

Especifique quais servidores MCP cada agente pode acessar:

```yaml
agents:
  - name: "Analista de Mercado"
    persona_prompt: "..."
    llm_connector: "openai_gpt4_turbo"
    tools: ["market_analyzer"]
    mcp_access: ["financial_data", "market_reports"]
    mcp_permissions:
      financial_data: ["read_market_data", "read_indicators"]
      market_reports: ["read_reports", "search_analysis"]
```

### 3. Uso nos Prompts

Os agentes podem referenciar MCPs em seus prompts:

```python
persona_prompt = """
Você é um analista de mercado sênior. Quando precisar de dados atuais:
1. Use o MCP 'financial_data' para cotações e indicadores
2. Consulte o MCP 'market_reports' para análises recentes
3. Sempre cite as fontes dos dados utilizados

Exemplo de consulta MCP:
@mcp:financial_data:get_stock_price("PETR4")
@mcp:market_reports:search("análise petróleo")
"""
```

## Criando Servidores MCP Personalizados

### Estrutura Básica

```python
# tools/custom_mcp_server/server.py
from aigents.mcp_integration import MCPServer, MCPResource

class FinancialDataServer(MCPServer):
    def __init__(self):
        super().__init__(name="financial_data_server")
        self.register_resource("stock_prices", self.get_stock_prices)
        self.register_resource("market_indicators", self.get_indicators)
    
    async def get_stock_prices(self, symbol: str) -> MCPResource:
        # Implementar lógica de busca de preços
        price_data = await self.fetch_stock_data(symbol)
        
        return MCPResource(
            type="stock_price",
            content=price_data,
            metadata={
                "symbol": symbol,
                "timestamp": datetime.now().isoformat(),
                "source": "B3"
            }
        )
    
    async def get_indicators(self, indicator: str) -> MCPResource:
        # Implementar busca de indicadores
        indicator_data = await self.fetch_indicator(indicator)
        
        return MCPResource(
            type="market_indicator",
            content=indicator_data,
            metadata={
                "indicator": indicator,
                "period": "daily",
                "source": "BACEN"
            }
        )
```

### Registro do Servidor

```python
# Registrar o servidor personalizado
from tools.custom_mcp_server.server import FinancialDataServer

# No arquivo de inicialização
mcp_manager.register_server(FinancialDataServer())
```

## Casos de Uso Financeiros

### 1. Análise de Mercado em Tempo Real

```yaml
# Configuração para análise de mercado
mcp_servers:
  - name: "b3_data"
    url: "https://api.b3.com.br/mcp/v1"
    description: "Dados da B3 em tempo real"
    
  - name: "economic_indicators"
    url: "https://api.bcb.gov.br/mcp/v1"
    description: "Indicadores econômicos do Banco Central"
```

**Uso pelo agente:**
```
@mcp:b3_data:get_index("IBOV")
@mcp:economic_indicators:get_selic_rate()
```

### 2. Relatórios de Análise

```yaml
mcp_servers:
  - name: "research_reports"
    url: "https://research.xpinvestimentos.com/mcp"
    description: "Relatórios de research da XP"
    
  - name: "consensus_data"
    url: "https://consensus.refinitiv.com/mcp"
    description: "Dados de consenso de mercado"
```

### 3. Dados Regulatórios

```yaml
mcp_servers:
  - name: "cvm_data"
    url: "https://dados.cvm.gov.br/mcp/v1"
    description: "Dados da CVM"
    
  - name: "anbima_indices"
    url: "https://api.anbima.com.br/mcp/v1"
    description: "Índices ANBIMA"
```

## Boas Práticas e Segurança

### 1. Autenticação Segura

```yaml
# Use variáveis de ambiente para credenciais
auth_config:
  api_key: "${MCP_API_KEY}"  # Nunca hardcode
  
# Rotação de chaves
key_rotation:
  enabled: true
  interval: "30d"
```

### 2. Rate Limiting

```yaml
mcp_servers:
  - name: "financial_data"
    rate_limit:
      requests_per_minute: 100
      burst_limit: 10
    timeout: 30s
```

### 3. Cache Inteligente

```python
# Configuração de cache
cache_config:
  enabled: true
  ttl: 300  # 5 minutos para dados de mercado
  max_size: 1000
  
# Cache diferenciado por tipo de dado
cache_policies:
  stock_prices: 60s    # Dados voláteis
  company_info: 3600s  # Dados estáveis
  reports: 1800s       # Relatórios
```

### 4. Monitoramento

```python
# Métricas de MCP
mcp_metrics:
  - requests_total
  - response_time
  - error_rate
  - cache_hit_ratio
  
# Alertas
alerts:
  - condition: "error_rate > 5%"
    action: "notify_admin"
  - condition: "response_time > 10s"
    action: "switch_to_backup"
```

## Troubleshooting

### Problemas Comuns

#### 1. Timeout de Conexão
```python
# Solução: Aumentar timeout
mcp_config:
  connection_timeout: 30s
  read_timeout: 60s
```

#### 2. Rate Limit Excedido
```python
# Solução: Implementar backoff exponencial
retry_config:
  max_retries: 3
  backoff_factor: 2
  max_backoff: 60s
```

#### 3. Dados Inconsistentes
```python
# Solução: Validação de dados
data_validation:
  enabled: true
  schema_validation: true
  range_checks: true
```

### Logs e Debugging

```python
# Configuração de logs para MCP
logging:
  level: DEBUG
  mcp_requests: true
  response_caching: true
  
# Exemplo de log
[2025-09-24 10:30:15] MCP_REQUEST: financial_data.get_stock_price(PETR4)
[2025-09-24 10:30:16] MCP_RESPONSE: {"price": 32.45, "change": 0.85}
[2025-09-24 10:30:16] MCP_CACHE: Stored response for 60s
```

### Ferramentas de Teste

```bash
# Testar conectividade MCP
python -m aigents.mcp test-connection --server financial_data

# Validar configuração
python -m aigents.mcp validate-config

# Monitorar performance
python -m aigents.mcp monitor --server all
```

## Exemplo Prático Completo

### Cenário: Análise de Ação

```python
# 1. Configuração do agente
agent_config = {
    "name": "Analista de Ações",
    "mcp_access": ["b3_data", "fundamentus", "research_reports"],
    "persona_prompt": """
    Você é um analista de ações. Para analisar uma ação:
    1. Busque dados atuais: @mcp:b3_data:get_stock_data("{symbol}")
    2. Obtenha fundamentos: @mcp:fundamentus:get_fundamentals("{symbol}")
    3. Consulte relatórios: @mcp:research_reports:search("{symbol}")
    """
}

# 2. Execução da análise
task_input = {
    "symbol": "PETR4",
    "analysis_type": "complete"
}

# 3. O agente executará automaticamente:
# - @mcp:b3_data:get_stock_data("PETR4")
# - @mcp:fundamentus:get_fundamentals("PETR4")  
# - @mcp:research_reports:search("PETR4")

# 4. Resultado consolidado com dados de múltiplas fontes
```

Este guia fornece uma base sólida para implementar e utilizar MCPs no AIgents, permitindo que seus agentes tenham acesso a dados atualizados e especializados para análises financeiras de alta qualidade.
