# Market Analyzer Tool

Ferramenta especializada em análise de mercado financeiro para o sistema AIgents. Fornece análises abrangentes de ações, índices, fundos imobiliários e indicadores técnicos.

## Funcionalidades

### 1. Análise de Ações Individuais (`analyze_stock`)
Analisa uma ação específica fornecendo:
- Preço atual e variação
- Indicadores fundamentais (P/E, dividend yield)
- Análise técnica básica (médias móveis)
- Volatilidade e volume
- Recomendação simples

**Exemplo de uso:**
```python
result = market_analyzer.execute(
    action="analyze_stock",
    symbol="PETR4",
    period="1mo"
)
```

### 2. Comparação de Ações (`compare_stocks`)
Compara múltiplas ações lado a lado:
- Tabela comparativa de métricas
- Identificação de melhor e pior performance
- Análise relativa de indicadores

**Exemplo de uso:**
```python
result = market_analyzer.execute(
    action="compare_stocks",
    symbols=["PETR4", "VALE3", "ITUB4"],
    period="1mo"
)
```

### 3. Screening de Ações (`screen_stocks`)
Filtra ações baseado em critérios específicos:
- P/E ratio (mínimo e máximo)
- Dividend yield mínimo
- Market cap mínimo
- Setor específico

**Exemplo de uso:**
```python
result = market_analyzer.execute(
    action="screen_stocks",
    criteria={
        "min_div_yield": 6.0,
        "max_pe": 15,
        "min_market_cap": 1000000000
    }
)
```

### 4. Análise de Índices (`analyze_index`)
Analisa índices de mercado:
- Ibovespa (BVSP)
- S&P 500 (SPX)
- NASDAQ
- Dow Jones (DOW)
- IFIX (Fundos Imobiliários)

**Exemplo de uso:**
```python
result = market_analyzer.execute(
    action="analyze_index",
    index="BVSP",
    period="1mo"
)
```

### 5. Visão Geral do Mercado (`get_market_overview`)
Fornece snapshot do mercado:
- Status dos principais índices
- Performance de ações importantes
- Sentimento geral do mercado

**Exemplo de uso:**
```python
result = market_analyzer.execute(action="get_market_overview")
```

### 6. Análise de FIIs (`analyze_fiis`)
Especializada em Fundos de Investimento Imobiliário:
- Screening por dividend yield
- Análise de volatilidade
- Comparação de performance

**Exemplo de uso:**
```python
result = market_analyzer.execute(
    action="analyze_fiis",
    criteria={"min_div_yield": 8.0}
)
```

### 7. Análise Técnica (`technical_analysis`)
Indicadores técnicos avançados:
- RSI (Relative Strength Index)
- MACD (Moving Average Convergence Divergence)
- Médias móveis (20 e 50 períodos)
- Sinais de compra/venda

**Exemplo de uso:**
```python
result = market_analyzer.execute(
    action="technical_analysis",
    symbol="PETR4",
    period="3mo"
)
```

### 8. Análise Setorial (`sector_analysis`)
Analisa performance de setores específicos:
- Banking (bancos)
- Oil (petróleo)
- Mining (mineração)
- Retail (varejo)
- Utilities (utilities)

**Exemplo de uso:**
```python
result = market_analyzer.execute(
    action="sector_analysis",
    sector="banking"
)
```

## Configuração

### Dependências Necessárias
```bash
pip install yfinance pandas numpy requests
```

### Configuração Opcional
A ferramenta pode ser configurada com:
- `alpha_vantage_key`: Chave da API Alpha Vantage (para dados adicionais)
- `use_cache`: Habilitar cache de dados (padrão: True)
- `cache_duration`: Duração do cache em segundos (padrão: 300)

### Exemplo de Configuração no config.yaml
```yaml
tools_config:
  market_analyzer:
    alpha_vantage_key: "${ALPHA_VANTAGE_KEY}"
    use_cache: true
    cache_duration: 300
```

## Formatos de Resposta

### Análise de Ação Individual
```json
{
  "success": true,
  "symbol": "PETR4.SA",
  "company_name": "Petróleo Brasileiro S.A. - Petrobras",
  "sector": "Energy",
  "current_price": 32.45,
  "change": 0.87,
  "change_percent": 2.75,
  "volume": 15420000,
  "market_cap": 422000000000,
  "pe_ratio": 4.2,
  "dividend_yield": 0.085,
  "volatility_annual": 35.2,
  "technical_indicators": {
    "sma_20": 31.20,
    "sma_50": 30.15,
    "price_vs_sma20": 4.01
  },
  "recommendation": "P/E baixo - possível subvalorização; Alto dividend yield - boa para renda"
}
```

### Screening de Ações
```json
{
  "success": true,
  "screened_stocks": [
    {
      "symbol": "ITUB4.SA",
      "company": "Itaú Unibanco Holding S.A.",
      "sector": "Financial Services",
      "price": 25.30,
      "change_percent": 1.2,
      "pe_ratio": 8.5,
      "dividend_yield": 7.2,
      "market_cap": 248000000000
    }
  ],
  "total_found": 5,
  "criteria_applied": {
    "min_div_yield": 6.0,
    "max_pe": 15
  }
}
```

## Limitações e Considerações

1. **Dados em Tempo Real**: Os dados podem ter atraso de até 15 minutos
2. **Ações Brasileiras**: Automaticamente adiciona sufixo .SA para ações brasileiras
3. **Cache**: Dados são cacheados por 5 minutos por padrão para melhor performance
4. **Rate Limiting**: Respeita limites da API do Yahoo Finance
5. **Análise Técnica**: Indicadores são calculados com base nos dados históricos disponíveis

## Casos de Uso Típicos

### Para Analistas de Investimento
- Screening diário de oportunidades
- Análise comparativa de setores
- Monitoramento de carteiras

### Para Assessores Financeiros
- Análise de ações para clientes
- Comparação de opções de investimento
- Relatórios de performance

### Para Traders
- Análise técnica para timing de entrada/saída
- Monitoramento de volatilidade
- Identificação de tendências

## Integração com Agentes

A ferramenta é projetada para ser usada por agentes especializados:

```yaml
agents:
  - name: "market_analyst"
    description: "Analista de mercado especializado"
    prompt: |
      Você é um analista de mercado experiente. Use a ferramenta market_analyzer
      para fornecer análises detalhadas e recomendações fundamentadas.
    tools:
      - market_analyzer
```

## Troubleshooting

### Erro: "Dados não encontrados"
- Verifique se o símbolo está correto
- Para ações brasileiras, use o formato correto (ex: PETR4, não PETR4.SA)

### Erro: "Rate limit exceeded"
- Aguarde alguns minutos antes de fazer nova requisição
- Use cache para reduzir número de chamadas

### Dados inconsistentes
- Verifique a conectividade com a internet
- Alguns dados podem não estar disponíveis para todas as ações
