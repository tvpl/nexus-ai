# Guia Completo: Construindo um Sistema de Assessoria Financeira com Nexus AI Engine

**Autor**: Nexus AI Team  
**Data**: 24 de setembro de 2025  
**Versão**: 1.0

## Sumário

1. [Introdução e Objetivos](#1-introdução-e-objetivos)
2. [Configuração do Ambiente](#2-configuração-do-ambiente)
3. [Arquitetura da Solução Financeira](#3-arquitetura-da-solução-financeira)
4. [Módulo 1: Configuração Base do Sistema](#4-módulo-1-configuração-base-do-sistema)
5. [Módulo 2: Criando o Analista de Mercado](#5-módulo-2-criando-o-analista-de-mercado)
6. [Módulo 3: Implementando o Gestor de Carteira](#6-módulo-3-implementando-o-gestor-de-carteira)
7. [Módulo 4: Desenvolvendo o Coach Financeiro](#7-módulo-4-desenvolvendo-o-coach-financeiro)
8. [Módulo 5: Sistema de Memória e Aprendizado](#8-módulo-5-sistema-de-memória-e-aprendizado)
9. [Módulo 6: Integração com Dados Externos (MCP)](#9-módulo-6-integração-com-dados-externos-mcp)
10. [Módulo 7: Interface e Relatórios](#10-módulo-7-interface-e-relatórios)
11. [Módulo 8: Deployment e Produção](#11-módulo-8-deployment-e-produção)
12. [Casos de Uso Avançados](#12-casos-de-uso-avançados)
13. [Troubleshooting e Otimização](#13-troubleshooting-e-otimização)

---

## 1. Introdução e Objetivos

### O que Vamos Construir

Neste guia hands-on, você aprenderá a construir um **sistema completo de assessoria financeira** usando o Nexus AI Engine. Ao final, você terá:

- **Time de 4 agentes especializados** trabalhando em colaboração
- **Sistema de memória persistente** para contexto contínuo
- **Integração com dados financeiros** em tempo real via MCP
- **Interface web profissional** para monitoramento
- **Relatórios automatizados** em PDF e Excel
- **Pipeline de análise completo** do mercado às recomendações

### Por que Este Caso de Uso?

A assessoria financeira é um domínio **complexo** que requer:

- **Múltiplas especialidades**: Análise macro, gestão de risco, coaching
- **Dados em tempo real**: Cotações, indicadores, notícias
- **Contexto histórico**: Perfil do cliente, decisões passadas
- **Colaboração entre agentes**: Cada um contribui com sua expertise
- **Tomada de decisão crítica**: Impacto financeiro real

Estes requisitos fazem da assessoria financeira um **caso de uso perfeito** para demonstrar todo o poder do Nexus AI Engine.

### Pré-requisitos

- **Conhecimento básico** de Python e YAML
- **Conceitos financeiros** básicos (ações, carteiras, risco)
- **Nexus AI Engine** instalado e configurado
- **Chaves de API** (OpenAI, provedores de dados financeiros)

---

## 2. Configuração do Ambiente

### 2.1 Preparação Inicial

```bash
# 1. Verificar instalação do Nexus
cd nexus-ai-engine
python main.py status

# 2. Criar diretório para o projeto financeiro
mkdir -p projects/financial_advisory
cd projects/financial_advisory

# 3. Criar estrutura de arquivos
mkdir -p {configs,data,reports,logs}
```

### 2.2 Variáveis de Ambiente

Crie o arquivo `.env` com as configurações necessárias:

```bash
# .env
# === APIs de IA ===
OPENAI_API_KEY=sk-your-openai-key-here
ANTHROPIC_API_KEY=your-anthropic-key-here

# === APIs Financeiras ===
ALPHA_VANTAGE_API_KEY=your-alpha-vantage-key
FINANCIAL_MODELING_PREP_KEY=your-fmp-key
YAHOO_FINANCE_API_KEY=your-yahoo-key

# === APIs Brasileiras ===
B3_API_KEY=your-b3-key
BACEN_API_KEY=your-bacen-key
CVM_API_KEY=your-cvm-key

# === Configurações do Sistema ===
NEXUS_LOG_LEVEL=INFO
NEXUS_MEMORY_PROVIDER=vector_db
NEXUS_MEMORY_PERSIST=true
```

**Por que essas variáveis?**
- **APIs de IA**: Diferentes agentes podem usar diferentes modelos
- **APIs Financeiras**: Dados em tempo real são essenciais
- **APIs Brasileiras**: Mercado nacional tem especificidades
- **Configurações**: Controle fino do comportamento do sistema

### 2.3 Instalação de Dependências Específicas

```bash
# Instalar bibliotecas financeiras adicionais
pip install yfinance pandas-datareader quantlib-python
pip install plotly dash streamlit  # Para visualizações
pip install redis chromadb  # Para memória persistente
```

---

## 3. Arquitetura da Solução Financeira

### 3.1 Visão Geral dos Componentes

```mermaid
graph TB
    Client[Cliente/Interface] --> Orchestrator[Orquestrador Central]
    
    Orchestrator --> MarketAnalyst[Analista de Mercado]
    Orchestrator --> PortfolioManager[Gestor de Carteira]
    Orchestrator --> FinancialCoach[Coach Financeiro]
    Orchestrator --> RiskAnalyst[Analista de Risco]
    
    MarketAnalyst --> MarketTools[Ferramentas de Mercado]
    PortfolioManager --> PortfolioTools[Ferramentas de Carteira]
    FinancialCoach --> CoachingTools[Ferramentas de Coaching]
    RiskAnalyst --> RiskTools[Ferramentas de Risco]
    
    MarketTools --> B3Data[Dados B3]
    MarketTools --> YahooFinance[Yahoo Finance]
    PortfolioTools --> PortfolioData[Dados de Carteira]
    CoachingTools --> EducationalContent[Conteúdo Educacional]
    
    Orchestrator --> Memory[Sistema de Memória]
    Memory --> ClientProfiles[Perfis de Cliente]
    Memory --> MarketHistory[Histórico de Mercado]
    Memory --> Decisions[Decisões Passadas]
```

### 3.2 Especialização dos Agentes

#### **Analista de Mercado**
- **Função**: Análise macroeconômica e setorial
- **Dados**: Índices, commodities, indicadores econômicos
- **Output**: Cenários de mercado, recomendações setoriais

#### **Gestor de Carteira**
- **Função**: Otimização e gestão de portfólio
- **Dados**: Posições, performance, correlações
- **Output**: Alocações, rebalanceamentos, métricas

#### **Coach Financeiro**
- **Função**: Educação e planejamento pessoal
- **Dados**: Perfil do cliente, objetivos, conhecimento
- **Output**: Planos educacionais, simulações

#### **Analista de Risco**
- **Função**: Quantificação e gestão de riscos
- **Dados**: Volatilidades, correlações, cenários
- **Output**: VaR, stress tests, limites

### 3.3 Fluxo de Colaboração

```python
# Exemplo de fluxo típico
def fluxo_assessoria_completa(client_id, request):
    # 1. Analista de Mercado avalia cenário atual
    market_analysis = market_analyst.analyze_current_scenario()
    
    # 2. Gestor de Carteira analisa posição atual
    portfolio_analysis = portfolio_manager.analyze_portfolio(client_id)
    
    # 3. Analista de Risco quantifica exposições
    risk_analysis = risk_analyst.calculate_risks(portfolio_analysis)
    
    # 4. Coach Financeiro considera perfil do cliente
    client_profile = financial_coach.get_client_profile(client_id)
    
    # 5. Orquestrador consolida recomendações
    recommendations = orchestrator.consolidate_analysis(
        market_analysis, portfolio_analysis, 
        risk_analysis, client_profile
    )
    
    return recommendations
```

---

## 4. Módulo 1: Configuração Base do Sistema

### 4.1 Arquivo de Configuração Principal

Crie `configs/financial_advisory_config.yaml`:

```yaml
# configs/financial_advisory_config.yaml
version: 1.0
project_name: "Sistema de Assessoria Financeira"
description: "Time completo de agentes especializados em assessoria financeira"

# === CONFIGURAÇÃO DE MEMÓRIA ===
memory:
  enabled: true
  provider: "vector_db"
  config:
    host: "localhost"
    port: 6379
    db: 0
    persist: true
    embedding_model: "text-embedding-ada-002"
    
# === SERVIDORES MCP ===
mcp_servers:
  - name: "b3_data"
    url: "https://api.b3.com.br/mcp/v1"
    auth_type: "api_key"
    auth_config:
      api_key: "${B3_API_KEY}"
    description: "Dados da B3 em tempo real"
    
  - name: "bacen_indicators"
    url: "https://api.bcb.gov.br/mcp/v1"
    auth_type: "public"
    description: "Indicadores econômicos do Banco Central"
    
  - name: "yahoo_finance"
    url: "https://finance.yahoo.com/mcp/v1"
    auth_type: "api_key"
    auth_config:
      api_key: "${YAHOO_FINANCE_API_KEY}"
    description: "Dados financeiros globais"

# === AGENTES ESPECIALIZADOS ===
agents:
  # ANALISTA DE MERCADO
  - name: "Analista de Mercado"
    description: "Especialista em análise macroeconômica e setorial"
    persona_prompt: |
      Você é um analista de mercado sênior com 15 anos de experiência em mercados 
      brasileiro e internacional. Sua especialidade é análise macroeconômica, 
      setorial e identificação de tendências de mercado.
      
      SUAS RESPONSABILIDADES:
      - Analisar cenário macroeconômico (juros, inflação, PIB, câmbio)
      - Avaliar setores da economia (tecnologia, commodities, financeiro, etc.)
      - Identificar oportunidades e riscos de mercado
      - Fornecer contexto para decisões de investimento
      
      FONTES DE DADOS QUE VOCÊ USA:
      - @mcp:b3_data para dados do mercado brasileiro
      - @mcp:bacen_indicators para indicadores econômicos
      - @mcp:yahoo_finance para mercados internacionais
      
      FORMATO DE ANÁLISE:
      1. Cenário Macroeconômico Atual
      2. Análise Setorial
      3. Identificação de Oportunidades
      4. Riscos e Ameaças
      5. Recomendações Estratégicas
      
      Sempre cite suas fontes e seja específico com dados e datas.
      
    llm_connector: "openai_gpt4_turbo"
    tools: ["market_analyzer", "report_generator"]
    mcp_access: ["b3_data", "bacen_indicators", "yahoo_finance"]
    memory_scope: ["market_trends", "economic_indicators", "sector_analysis"]
    
  # GESTOR DE CARTEIRA
  - name: "Gestor de Carteira"
    description: "Especialista em gestão quantitativa de portfólios"
    persona_prompt: |
      Você é um gestor de carteira quantitativo com expertise em otimização de 
      portfólio, análise de performance e estratégias de investimento. Você usa 
      modelos matemáticos e estatísticos para tomar decisões.
      
      SUAS RESPONSABILIDADES:
      - Analisar composição atual da carteira
      - Calcular métricas de performance (Sharpe, Sortino, Alpha, Beta)
      - Propor otimizações de alocação
      - Sugerir rebalanceamentos
      - Monitorar aderência aos objetivos
      
      METODOLOGIAS QUE VOCÊ DOMINA:
      - Teoria Moderna de Portfólio (Markowitz)
      - Modelo de Precificação de Ativos (CAPM)
      - Análise de Fatores (Fama-French)
      - Otimização de Black-Litterman
      - Análise de Risco-Retorno
      
      MÉTRICAS QUE VOCÊ CALCULA:
      - Retorno anualizado e volatilidade
      - Sharpe Ratio, Sortino Ratio, Calmar Ratio
      - Maximum Drawdown, VaR, CVaR
      - Alpha, Beta, Information Ratio
      - Correlações e diversificação
      
      Sempre apresente cálculos detalhados e justifique suas recomendações.
      
    llm_connector: "openai_gpt4_turbo"
    tools: ["portfolio_analyzer", "risk_calculator", "chart_generator"]
    mcp_access: ["b3_data", "yahoo_finance"]
    memory_scope: ["portfolio_history", "performance_metrics", "allocations"]
    
  # COACH FINANCEIRO
  - name: "Coach Financeiro"
    description: "Especialista em educação e planejamento financeiro pessoal"
    persona_prompt: |
      Você é um coach financeiro certificado (CFP) com foco em educação financeira 
      e planejamento pessoal. Sua missão é ajudar clientes a entender investimentos 
      e tomar decisões alinhadas com seus objetivos de vida.
      
      SUAS RESPONSABILIDADES:
      - Avaliar perfil de risco e objetivos do cliente
      - Criar planos de educação financeira personalizados
      - Explicar conceitos complexos de forma simples
      - Simular cenários de aposentadoria e objetivos
      - Acompanhar evolução do conhecimento financeiro
      
      ÁREAS DE EXPERTISE:
      - Planejamento de aposentadoria
      - Educação sobre produtos financeiros
      - Gestão de orçamento pessoal
      - Estratégias de acumulação de patrimônio
      - Proteção patrimonial e seguros
      
      SEU ESTILO DE COMUNICAÇÃO:
      - Linguagem clara e acessível
      - Exemplos práticos e analogias
      - Foco no longo prazo
      - Educação antes de recomendação
      - Empático e paciente
      
      Sempre adapte sua linguagem ao nível de conhecimento do cliente.
      
    llm_connector: "openai_gpt4_turbo"
    tools: ["financial_coach", "report_generator", "chart_generator"]
    mcp_access: ["bacen_indicators"]
    memory_scope: ["client_profiles", "education_progress", "life_goals"]
    
  # ANALISTA DE RISCO
  - name: "Analista de Risco"
    description: "Especialista em quantificação e gestão de riscos financeiros"
    persona_prompt: |
      Você é um analista de risco quantitativo com expertise em modelos de risco, 
      stress testing e gestão de exposições. Você usa métodos estatísticos 
      avançados para quantificar e mitigar riscos.
      
      SUAS RESPONSABILIDADES:
      - Calcular Value at Risk (VaR) e Expected Shortfall (ES)
      - Realizar stress tests e análise de cenários
      - Monitorar concentrações e correlações
      - Avaliar risco de liquidez e crédito
      - Propor limites e controles de risco
      
      MODELOS QUE VOCÊ UTILIZA:
      - VaR Histórico, Paramétrico e Monte Carlo
      - Modelos GARCH para volatilidade
      - Copulas para dependências
      - Extreme Value Theory
      - Backtesting de modelos
      
      TIPOS DE RISCO QUE VOCÊ ANALISA:
      - Risco de Mercado (ações, juros, câmbio, commodities)
      - Risco de Crédito (default, spread)
      - Risco de Liquidez (funding, market)
      - Risco Operacional
      - Risco de Concentração
      
      Sempre apresente intervalos de confiança e valide seus modelos.
      
    llm_connector: "openai_gpt4_turbo"
    tools: ["risk_calculator", "chart_generator", "report_generator"]
    mcp_access: ["b3_data", "yahoo_finance"]
    memory_scope: ["risk_metrics", "stress_scenarios", "model_performance"]

# === ORQUESTRAÇÃO ===
orchestration:
  - task: "analise_completa_cliente"
    description: "Análise completa para novo cliente ou revisão periódica"
    initial_agent: "Coach Financeiro"
    flow:
      - agent: "Coach Financeiro"
        action: "avaliar_perfil_cliente"
        next: "Analista de Mercado"
        
      - agent: "Analista de Mercado"
        action: "analisar_cenario_atual"
        next: "Gestor de Carteira"
        
      - agent: "Gestor de Carteira"
        action: "analisar_carteira_atual"
        next: "Analista de Risco"
        
      - agent: "Analista de Risco"
        action: "calcular_riscos"
        next: "consolidacao"
        
      - agent: "Orquestrador"
        action: "consolidar_recomendacoes"
        output: "relatorio_completo"

# === CONFIGURAÇÕES AVANÇADAS ===
advanced_config:
  collaboration:
    enabled: true
    max_iterations: 3
    consensus_threshold: 0.8
    
  monitoring:
    performance_tracking: true
    decision_logging: true
    client_feedback: true
    
  security:
    data_encryption: true
    audit_trail: true
    access_control: true
```

**Por que esta configuração é robusta?**

1. **Memória Persistente**: Cada agente mantém contexto específico
2. **MCPs Especializados**: Dados financeiros em tempo real
3. **Personas Detalhadas**: Cada agente tem expertise clara
4. **Orquestração Definida**: Fluxo de trabalho estruturado
5. **Configurações Avançadas**: Monitoramento e segurança

### 4.2 Testando a Configuração

```bash
# Validar configuração
python main.py config validate --config configs/financial_advisory_config.yaml

# Testar conectores
python main.py connectors test --config configs/financial_advisory_config.yaml

# Verificar MCPs
python main.py mcp test-all --config configs/financial_advisory_config.yaml

# Inicializar sistema
python main.py init --config configs/financial_advisory_config.yaml
```

---

## 5. Módulo 2: Criando o Analista de Mercado

### 5.1 Implementando a Ferramenta Market Analyzer

Crie `tools/specialized/financial/market_analyzer/tool.py`:

```python
# tools/specialized/financial/market_analyzer/tool.py
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import requests
import json

from nexus.tools.base_tool import BaseTool

class MarketAnalyzer(BaseTool):
    """
    Ferramenta avançada para análise de mercado financeiro.
    
    Capacidades:
    - Análise de índices e ações
    - Indicadores técnicos
    - Análise setorial
    - Correlações de mercado
    - Dados macroeconômicos
    """
    
    def __init__(self, **config):
        super().__init__(**config)
        self.name = "market_analyzer"
        self.description = "Análise completa de mercado financeiro"
        self.version = "2.0.0"
        
        # Configurações
        self.alpha_vantage_key = config.get('alpha_vantage_key')
        self.cache_duration = config.get('cache_duration', 300)  # 5 minutos
        
        # Cache interno
        self._cache = {}
        
    def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        """Executa ação de análise de mercado."""
        
        actions = {
            "get_market_overview": self._get_market_overview,
            "analyze_stock": self._analyze_stock,
            "sector_analysis": self._sector_analysis,
            "economic_indicators": self._economic_indicators,
            "correlation_analysis": self._correlation_analysis,
            "technical_analysis": self._technical_analysis
        }
        
        if action not in actions:
            return {"error": f"Ação '{action}' não suportada"}
            
        try:
            return actions[action](**kwargs)
        except Exception as e:
            return {"error": f"Erro na execução: {str(e)}"}
    
    def _get_market_overview(self, market: str = "BR") -> Dict[str, Any]:
        """
        Obtém visão geral do mercado.
        
        Por que isso é importante?
        - Fornece contexto macro para decisões
        - Identifica tendências gerais
        - Base para análises específicas
        """
        
        if market == "BR":
            indices = {
                "IBOVESPA": "^BVSP",
                "IBRX 100": "^IBX100.SA", 
                "SMALL CAPS": "^SMLL.SA"
            }
        else:  # Internacional
            indices = {
                "S&P 500": "^GSPC",
                "NASDAQ": "^IXIC",
                "DOW JONES": "^DJI"
            }
        
        results = {}
        
        for name, symbol in indices.items():
            try:
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period="5d")
                info = ticker.info
                
                if not hist.empty:
                    current_price = hist['Close'].iloc[-1]
                    prev_close = hist['Close'].iloc[-2] if len(hist) > 1 else current_price
                    change = current_price - prev_close
                    change_pct = (change / prev_close) * 100
                    
                    results[name] = {
                        "symbol": symbol,
                        "current_price": round(current_price, 2),
                        "change": round(change, 2),
                        "change_percent": round(change_pct, 2),
                        "volume": int(hist['Volume'].iloc[-1]) if 'Volume' in hist else 0,
                        "market_cap": info.get('marketCap', 'N/A'),
                        "status": "positive" if change >= 0 else "negative"
                    }
                    
            except Exception as e:
                results[name] = {"error": str(e)}
        
        # Análise do sentimento geral
        positive_count = sum(1 for r in results.values() 
                           if isinstance(r, dict) and r.get('status') == 'positive')
        total_count = len([r for r in results.values() if isinstance(r, dict) and 'status' in r])
        
        market_sentiment = "POSITIVO" if positive_count > total_count/2 else "NEGATIVO"
        
        return {
            "success": True,
            "market": market,
            "timestamp": datetime.now().isoformat(),
            "indices": results,
            "market_sentiment": market_sentiment,
            "positive_indices": positive_count,
            "total_indices": total_count
        }
    
    def _analyze_stock(self, symbol: str, period: str = "1y") -> Dict[str, Any]:
        """
        Análise detalhada de uma ação específica.
        
        Por que essa análise é completa?
        - Combina dados fundamentais e técnicos
        - Calcula métricas de risco-retorno
        - Identifica padrões e tendências
        """
        
        try:
            ticker = yf.Ticker(symbol)
            
            # Dados históricos
            hist = ticker.history(period=period)
            info = ticker.info
            
            if hist.empty:
                return {"error": f"Dados não encontrados para {symbol}"}
            
            # Cálculos básicos
            current_price = hist['Close'].iloc[-1]
            returns = hist['Close'].pct_change().dropna()
            
            # Métricas de performance
            total_return = (current_price / hist['Close'].iloc[0] - 1) * 100
            volatility = returns.std() * np.sqrt(252) * 100  # Anualizada
            sharpe_ratio = (returns.mean() * 252) / (returns.std() * np.sqrt(252))
            
            # Máximo drawdown
            cumulative = (1 + returns).cumprod()
            running_max = cumulative.expanding().max()
            drawdown = (cumulative - running_max) / running_max
            max_drawdown = drawdown.min() * 100
            
            # Análise técnica básica
            sma_20 = hist['Close'].rolling(20).mean().iloc[-1]
            sma_50 = hist['Close'].rolling(50).mean().iloc[-1]
            
            # RSI
            delta = hist['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs)).iloc[-1]
            
            # Suporte e resistência (simplificado)
            recent_high = hist['High'].tail(20).max()
            recent_low = hist['Low'].tail(20).min()
            
            return {
                "success": True,
                "symbol": symbol,
                "company_name": info.get('longName', symbol),
                "sector": info.get('sector', 'N/A'),
                "current_price": round(current_price, 2),
                "currency": info.get('currency', 'BRL'),
                
                # Performance
                "total_return_percent": round(total_return, 2),
                "annualized_volatility": round(volatility, 2),
                "sharpe_ratio": round(sharpe_ratio, 2),
                "max_drawdown_percent": round(max_drawdown, 2),
                
                # Análise técnica
                "sma_20": round(sma_20, 2),
                "sma_50": round(sma_50, 2),
                "rsi": round(rsi, 2),
                "support_level": round(recent_low, 2),
                "resistance_level": round(recent_high, 2),
                
                # Sinais
                "trend_signal": "ALTA" if current_price > sma_20 > sma_50 else "BAIXA",
                "rsi_signal": "SOBRECOMPRADO" if rsi > 70 else "SOBREVENDIDO" if rsi < 30 else "NEUTRO",
                
                # Dados fundamentais
                "market_cap": info.get('marketCap'),
                "pe_ratio": info.get('trailingPE'),
                "dividend_yield": info.get('dividendYield'),
                "beta": info.get('beta'),
                
                "analysis_date": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": f"Erro na análise de {symbol}: {str(e)}"}
    
    def _sector_analysis(self, market: str = "BR") -> Dict[str, Any]:
        """
        Análise setorial do mercado.
        
        Por que a análise setorial é crucial?
        - Identifica setores em alta/baixa
        - Permite diversificação inteligente
        - Revela rotação setorial
        """
        
        if market == "BR":
            sectors = {
                "Bancos": ["ITUB4.SA", "BBDC4.SA", "BBAS3.SA", "SANB11.SA"],
                "Petróleo": ["PETR4.SA", "PETR3.SA", "PRIO3.SA"],
                "Mineração": ["VALE3.SA", "CSNA3.SA", "USIM5.SA"],
                "Varejo": ["MGLU3.SA", "LREN3.SA", "AMER3.SA"],
                "Tecnologia": ["TOTS3.SA", "LWSA3.SA", "MELI34.SA"]
            }
        else:
            sectors = {
                "Technology": ["AAPL", "MSFT", "GOOGL", "AMZN"],
                "Finance": ["JPM", "BAC", "WFC", "C"],
                "Healthcare": ["JNJ", "PFE", "UNH", "ABBV"],
                "Energy": ["XOM", "CVX", "COP", "EOG"]
            }
        
        sector_performance = {}
        
        for sector_name, stocks in sectors.items():
            sector_returns = []
            
            for stock in stocks:
                try:
                    ticker = yf.Ticker(stock)
                    hist = ticker.history(period="1mo")
                    
                    if not hist.empty and len(hist) > 1:
                        monthly_return = (hist['Close'].iloc[-1] / hist['Close'].iloc[0] - 1) * 100
                        sector_returns.append(monthly_return)
                        
                except Exception:
                    continue
            
            if sector_returns:
                avg_return = np.mean(sector_returns)
                sector_performance[sector_name] = {
                    "average_return_1m": round(avg_return, 2),
                    "stocks_analyzed": len(sector_returns),
                    "performance_rating": self._get_performance_rating(avg_return)
                }
        
        # Ranking dos setores
        sorted_sectors = sorted(sector_performance.items(), 
                              key=lambda x: x[1]['average_return_1m'], 
                              reverse=True)
        
        return {
            "success": True,
            "market": market,
            "analysis_period": "1 mês",
            "sectors": sector_performance,
            "best_sector": sorted_sectors[0][0] if sorted_sectors else None,
            "worst_sector": sorted_sectors[-1][0] if sorted_sectors else None,
            "sector_ranking": [{"sector": name, **data} for name, data in sorted_sectors],
            "analysis_date": datetime.now().isoformat()
        }
    
    def _get_performance_rating(self, return_pct: float) -> str:
        """Classifica performance baseada no retorno."""
        if return_pct > 10:
            return "EXCELENTE"
        elif return_pct > 5:
            return "BOM"
        elif return_pct > 0:
            return "POSITIVO"
        elif return_pct > -5:
            return "NEGATIVO"
        else:
            return "RUIM"
    
    def get_available_actions(self) -> List[str]:
        """Retorna ações disponíveis."""
        return [
            "get_market_overview",
            "analyze_stock", 
            "sector_analysis",
            "economic_indicators",
            "correlation_analysis",
            "technical_analysis"
        ]
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        """Schema de parâmetros para validação."""
        return {
            "get_market_overview": {
                "type": "object",
                "properties": {
                    "market": {"type": "string", "enum": ["BR", "US"], "default": "BR"}
                }
            },
            "analyze_stock": {
                "type": "object", 
                "properties": {
                    "symbol": {"type": "string", "description": "Símbolo da ação (ex: PETR4.SA)"},
                    "period": {"type": "string", "enum": ["1mo", "3mo", "6mo", "1y", "2y"], "default": "1y"}
                },
                "required": ["symbol"]
            },
            "sector_analysis": {
                "type": "object",
                "properties": {
                    "market": {"type": "string", "enum": ["BR", "US"], "default": "BR"}
                }
            }
        }
```

### 5.2 Testando o Analista de Mercado

```python
# test_market_analyst.py
import sys
sys.path.append('../../')

from nexus.agent import Agent
from tools.specialized.financial.market_analyzer.tool import MarketAnalyzer

def test_market_analyst():
    """Teste completo do Analista de Mercado."""
    
    # Configurar ferramenta
    market_tool = MarketAnalyzer()
    
    # Teste 1: Visão geral do mercado
    print("=== TESTE 1: Visão Geral do Mercado ===")
    overview = market_tool.execute("get_market_overview", market="BR")
    print(f"Sentimento do mercado: {overview.get('market_sentiment')}")
    print(f"Índices positivos: {overview.get('positive_indices')}/{overview.get('total_indices')}")
    
    # Teste 2: Análise de ação específica
    print("\n=== TESTE 2: Análise da PETR4 ===")
    petr4_analysis = market_tool.execute("analyze_stock", symbol="PETR4.SA")
    if petr4_analysis.get('success'):
        print(f"Preço atual: R$ {petr4_analysis['current_price']}")
        print(f"Retorno 1 ano: {petr4_analysis['total_return_percent']}%")
        print(f"Volatilidade: {petr4_analysis['annualized_volatility']}%")
        print(f"Sharpe Ratio: {petr4_analysis['sharpe_ratio']}")
        print(f"Sinal de tendência: {petr4_analysis['trend_signal']}")
    
    # Teste 3: Análise setorial
    print("\n=== TESTE 3: Análise Setorial ===")
    sector_analysis = market_tool.execute("sector_analysis", market="BR")
    if sector_analysis.get('success'):
        print(f"Melhor setor: {sector_analysis['best_sector']}")
        print(f"Pior setor: {sector_analysis['worst_sector']}")
        
        print("\nRanking setorial:")
        for i, sector in enumerate(sector_analysis['sector_ranking'][:3]):
            print(f"{i+1}. {sector['sector']}: {sector['average_return_1m']}% ({sector['performance_rating']})")

if __name__ == "__main__":
    test_market_analyst()
```

**Execute o teste:**

```bash
cd projects/financial_advisory
python test_market_analyst.py
```

### 5.3 Integrando com o Agente

```python
# Exemplo de uso pelo agente
def exemplo_analise_mercado():
    """Como o Analista de Mercado usa suas ferramentas."""
    
    # O agente recebe uma solicitação
    request = "Analise o cenário atual do mercado brasileiro e identifique oportunidades"
    
    # Prompt do agente processaria assim:
    prompt = f"""
    Como Analista de Mercado, preciso analisar: {request}
    
    Vou seguir meu processo estruturado:
    
    1. Primeiro, vou obter visão geral do mercado:
    @tool:market_analyzer:get_market_overview(market="BR")
    
    2. Depois, analisar setores em destaque:
    @tool:market_analyzer:sector_analysis(market="BR")
    
    3. Para ações específicas que se destacarem, farei análise detalhada:
    @tool:market_analyzer:analyze_stock(symbol="PETR4.SA")
    
    Com base nos resultados, fornecerei:
    - Cenário macroeconômico atual
    - Setores com melhor performance
    - Oportunidades específicas identificadas
    - Riscos e ameaças do momento
    """
    
    return prompt
```

---

## 6. Módulo 3: Implementando o Gestor de Carteira

### 6.1 Ferramenta Portfolio Analyzer

Crie `tools/specialized/financial/portfolio_analyzer/tool.py`:

```python
# tools/specialized/financial/portfolio_analyzer/tool.py
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple
from scipy.optimize import minimize
import json

from nexus.tools.base_tool import BaseTool

class PortfolioAnalyzer(BaseTool):
    """
    Ferramenta avançada para análise e otimização de carteiras.
    
    Implementa:
    - Teoria Moderna de Portfólio (Markowitz)
    - Cálculo de métricas de risco-retorno
    - Otimização de alocação
    - Análise de performance
    - Rebalanceamento inteligente
    """
    
    def __init__(self, **config):
        super().__init__(**config)
        self.name = "portfolio_analyzer"
        self.description = "Análise quantitativa de carteiras de investimento"
        self.version = "2.0.0"
        
        # Configurações
        self.risk_free_rate = config.get('risk_free_rate', 0.1075)  # SELIC atual
        self.trading_days = 252
        
    def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        """Executa análise de carteira."""
        
        actions = {
            "analyze_portfolio": self._analyze_portfolio,
            "optimize_allocation": self._optimize_allocation,
            "calculate_performance": self._calculate_performance,
            "risk_metrics": self._risk_metrics,
            "rebalancing_suggestion": self._rebalancing_suggestion,
            "efficient_frontier": self._efficient_frontier
        }
        
        if action not in actions:
            return {"error": f"Ação '{action}' não suportada"}
            
        try:
            return actions[action](**kwargs)
        except Exception as e:
            return {"error": f"Erro na execução: {str(e)}"}
    
    def _analyze_portfolio(self, portfolio: Dict[str, float], period: str = "1y") -> Dict[str, Any]:
        """
        Análise completa de uma carteira.
        
        Por que esta análise é abrangente?
        - Combina múltiplas métricas de risco-retorno
        - Considera correlações entre ativos
        - Avalia diversificação efetiva
        - Compara com benchmarks
        
        Args:
            portfolio: {"PETR4.SA": 0.3, "VALE3.SA": 0.2, ...}
            period: Período de análise
        """
        
        if not portfolio or sum(portfolio.values()) == 0:
            return {"error": "Carteira vazia ou com pesos inválidos"}
        
        # Normalizar pesos
        total_weight = sum(portfolio.values())
        normalized_portfolio = {k: v/total_weight for k, v in portfolio.items()}
        
        # Obter dados históricos
        symbols = list(portfolio.keys())
        price_data = self._get_price_data(symbols, period)
        
        if price_data.empty:
            return {"error": "Não foi possível obter dados de preços"}
        
        # Calcular retornos
        returns = price_data.pct_change().dropna()
        
        # Retornos da carteira
        weights = np.array([normalized_portfolio[symbol] for symbol in returns.columns])
        portfolio_returns = (returns * weights).sum(axis=1)
        
        # Métricas básicas
        annual_return = portfolio_returns.mean() * self.trading_days
        annual_volatility = portfolio_returns.std() * np.sqrt(self.trading_days)
        sharpe_ratio = (annual_return - self.risk_free_rate) / annual_volatility
        
        # Sortino Ratio (considera apenas downside risk)
        downside_returns = portfolio_returns[portfolio_returns < 0]
        downside_deviation = downside_returns.std() * np.sqrt(self.trading_days)
        sortino_ratio = (annual_return - self.risk_free_rate) / downside_deviation if downside_deviation > 0 else 0
        
        # Maximum Drawdown
        cumulative_returns = (1 + portfolio_returns).cumprod()
        running_max = cumulative_returns.expanding().max()
        drawdown = (cumulative_returns - running_max) / running_max
        max_drawdown = drawdown.min()
        
        # Calmar Ratio
        calmar_ratio = annual_return / abs(max_drawdown) if max_drawdown != 0 else 0
        
        # VaR e CVaR (95% confidence)
        var_95 = np.percentile(portfolio_returns, 5)
        cvar_95 = portfolio_returns[portfolio_returns <= var_95].mean()
        
        # Análise de correlação
        correlation_matrix = returns.corr()
        avg_correlation = correlation_matrix.values[np.triu_indices_from(correlation_matrix.values, k=1)].mean()
        
        # Diversification Ratio
        individual_volatilities = returns.std() * np.sqrt(self.trading_days)
        weighted_avg_volatility = (weights * individual_volatilities).sum()
        diversification_ratio = weighted_avg_volatility / annual_volatility
        
        # Contribuição de risco por ativo
        cov_matrix = returns.cov() * self.trading_days
        portfolio_variance = np.dot(weights, np.dot(cov_matrix, weights))
        marginal_contrib = np.dot(cov_matrix, weights)
        risk_contrib = weights * marginal_contrib / portfolio_variance
        
        # Análise individual dos ativos
        asset_analysis = {}
        for i, symbol in enumerate(returns.columns):
            asset_returns = returns[symbol]
            asset_analysis[symbol] = {
                "weight": round(weights[i], 4),
                "annual_return": round(asset_returns.mean() * self.trading_days, 4),
                "annual_volatility": round(asset_returns.std() * np.sqrt(self.trading_days), 4),
                "risk_contribution": round(risk_contrib[i], 4),
                "beta_to_portfolio": round(asset_returns.corr(portfolio_returns), 4)
            }
        
        return {
            "success": True,
            "portfolio_composition": normalized_portfolio,
            "analysis_period": period,
            "total_assets": len(symbols),
            
            # Performance Metrics
            "annual_return": round(annual_return, 4),
            "annual_volatility": round(annual_volatility, 4),
            "sharpe_ratio": round(sharpe_ratio, 4),
            "sortino_ratio": round(sortino_ratio, 4),
            "calmar_ratio": round(calmar_ratio, 4),
            
            # Risk Metrics
            "max_drawdown": round(max_drawdown, 4),
            "var_95_daily": round(var_95, 4),
            "cvar_95_daily": round(cvar_95, 4),
            "var_95_annual": round(var_95 * np.sqrt(self.trading_days), 4),
            
            # Diversification
            "average_correlation": round(avg_correlation, 4),
            "diversification_ratio": round(diversification_ratio, 4),
            "effective_assets": round(1 / (weights**2).sum(), 2),  # Herfindahl index
            
            # Asset Analysis
            "asset_analysis": asset_analysis,
            
            # Overall Assessment
            "risk_level": self._assess_risk_level(annual_volatility),
            "diversification_quality": self._assess_diversification(avg_correlation, len(symbols)),
            "performance_rating": self._assess_performance(sharpe_ratio),
            
            "analysis_date": datetime.now().isoformat()
        }
    
    def _optimize_allocation(self, symbols: List[str], 
                           objective: str = "sharpe", 
                           constraints: Dict = None,
                           period: str = "2y") -> Dict[str, Any]:
        """
        Otimização de carteira usando Teoria Moderna de Portfólio.
        
        Por que usar otimização matemática?
        - Encontra alocação ótima baseada em dados históricos
        - Considera correlações entre ativos
        - Permite diferentes objetivos (Sharpe, volatilidade mínima, etc.)
        - Respeita restrições práticas
        """
        
        if not symbols:
            return {"error": "Lista de símbolos vazia"}
        
        # Obter dados históricos
        price_data = self._get_price_data(symbols, period)
        returns = price_data.pct_change().dropna()
        
        if returns.empty:
            return {"error": "Dados insuficientes para otimização"}
        
        # Parâmetros estatísticos
        mean_returns = returns.mean() * self.trading_days
        cov_matrix = returns.cov() * self.trading_days
        
        # Configurar otimização
        n_assets = len(symbols)
        
        # Função objetivo
        def objective_function(weights):
            portfolio_return = np.sum(mean_returns * weights)
            portfolio_volatility = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
            
            if objective == "sharpe":
                return -(portfolio_return - self.risk_free_rate) / portfolio_volatility
            elif objective == "min_volatility":
                return portfolio_volatility
            elif objective == "max_return":
                return -portfolio_return
            else:
                return portfolio_volatility  # Default: min volatility
        
        # Restrições
        constraints_list = [
            {'type': 'eq', 'fun': lambda x: np.sum(x) - 1}  # Soma dos pesos = 1
        ]
        
        # Restrições personalizadas
        if constraints:
            if 'max_weight' in constraints:
                max_weight = constraints['max_weight']
                for i in range(n_assets):
                    constraints_list.append({
                        'type': 'ineq', 
                        'fun': lambda x, i=i: max_weight - x[i]
                    })
            
            if 'min_weight' in constraints:
                min_weight = constraints['min_weight']
                for i in range(n_assets):
                    constraints_list.append({
                        'type': 'ineq', 
                        'fun': lambda x, i=i: x[i] - min_weight
                    })
        
        # Bounds (0 <= peso <= 1)
        bounds = tuple((0, 1) for _ in range(n_assets))
        
        # Ponto inicial (equal weight)
        initial_guess = np.array([1/n_assets] * n_assets)
        
        # Otimização
        result = minimize(
            objective_function,
            initial_guess,
            method='SLSQP',
            bounds=bounds,
            constraints=constraints_list,
            options={'maxiter': 1000}
        )
        
        if not result.success:
            return {"error": f"Otimização falhou: {result.message}"}
        
        # Pesos otimizados
        optimal_weights = result.x
        
        # Métricas da carteira otimizada
        optimal_return = np.sum(mean_returns * optimal_weights)
        optimal_volatility = np.sqrt(np.dot(optimal_weights.T, np.dot(cov_matrix, optimal_weights)))
        optimal_sharpe = (optimal_return - self.risk_free_rate) / optimal_volatility
        
        # Criar dicionário de alocação
        optimal_allocation = {
            symbols[i]: round(optimal_weights[i], 4) 
            for i in range(len(symbols))
        }
        
        # Filtrar pesos muito pequenos
        optimal_allocation = {k: v for k, v in optimal_allocation.items() if v >= 0.01}
        
        return {
            "success": True,
            "optimization_objective": objective,
            "optimization_period": period,
            "optimal_allocation": optimal_allocation,
            "expected_annual_return": round(optimal_return, 4),
            "expected_annual_volatility": round(optimal_volatility, 4),
            "expected_sharpe_ratio": round(optimal_sharpe, 4),
            "number_of_assets": len(optimal_allocation),
            "concentration": round(max(optimal_allocation.values()), 4),
            "optimization_date": datetime.now().isoformat()
        }
    
    def _get_price_data(self, symbols: List[str], period: str) -> pd.DataFrame:
        """Obtém dados de preços para lista de símbolos."""
        try:
            data = yf.download(symbols, period=period, progress=False)
            if len(symbols) == 1:
                return pd.DataFrame(data['Adj Close']).rename(columns={'Adj Close': symbols[0]})
            else:
                return data['Adj Close'].dropna()
        except Exception:
            return pd.DataFrame()
    
    def _assess_risk_level(self, volatility: float) -> str:
        """Avalia nível de risco baseado na volatilidade."""
        if volatility < 0.15:
            return "BAIXO"
        elif volatility < 0.25:
            return "MODERADO"
        elif volatility < 0.35:
            return "ALTO"
        else:
            return "MUITO ALTO"
    
    def _assess_diversification(self, avg_correlation: float, n_assets: int) -> str:
        """Avalia qualidade da diversificação."""
        if n_assets < 5:
            return "INSUFICIENTE"
        elif avg_correlation > 0.7:
            return "BAIXA"
        elif avg_correlation > 0.4:
            return "MODERADA"
        else:
            return "BOA"
    
    def _assess_performance(self, sharpe_ratio: float) -> str:
        """Avalia performance baseada no Sharpe Ratio."""
        if sharpe_ratio > 1.5:
            return "EXCELENTE"
        elif sharpe_ratio > 1.0:
            return "BOA"
        elif sharpe_ratio > 0.5:
            return "MODERADA"
        else:
            return "RUIM"
    
    def get_available_actions(self) -> List[str]:
        return [
            "analyze_portfolio",
            "optimize_allocation", 
            "calculate_performance",
            "risk_metrics",
            "rebalancing_suggestion",
            "efficient_frontier"
        ]
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "analyze_portfolio": {
                "type": "object",
                "properties": {
                    "portfolio": {
                        "type": "object",
                        "description": "Dicionário com símbolos e pesos: {'PETR4.SA': 0.3, 'VALE3.SA': 0.2}"
                    },
                    "period": {"type": "string", "enum": ["6mo", "1y", "2y", "3y"], "default": "1y"}
                },
                "required": ["portfolio"]
            },
            "optimize_allocation": {
                "type": "object",
                "properties": {
                    "symbols": {"type": "array", "items": {"type": "string"}},
                    "objective": {"type": "string", "enum": ["sharpe", "min_volatility", "max_return"], "default": "sharpe"},
                    "constraints": {"type": "object", "description": "Restrições como max_weight, min_weight"},
                    "period": {"type": "string", "default": "2y"}
                },
                "required": ["symbols"]
            }
        }
```

### 6.2 Testando o Gestor de Carteira

```python
# test_portfolio_manager.py
from tools.specialized.financial.portfolio_analyzer.tool import PortfolioAnalyzer

def test_portfolio_manager():
    """Teste do Gestor de Carteira."""
    
    portfolio_tool = PortfolioAnalyzer()
    
    # Carteira de exemplo
    sample_portfolio = {
        "PETR4.SA": 0.25,
        "VALE3.SA": 0.20,
        "ITUB4.SA": 0.15,
        "BBDC4.SA": 0.15,
        "MGLU3.SA": 0.10,
        "WEGE3.SA": 0.15
    }
    
    print("=== ANÁLISE DE CARTEIRA ===")
    analysis = portfolio_tool.execute("analyze_portfolio", 
                                    portfolio=sample_portfolio, 
                                    period="1y")
    
    if analysis.get('success'):
        print(f"Retorno anual esperado: {analysis['annual_return']:.2%}")
        print(f"Volatilidade anual: {analysis['annual_volatility']:.2%}")
        print(f"Sharpe Ratio: {analysis['sharpe_ratio']:.2f}")
        print(f"Máximo Drawdown: {analysis['max_drawdown']:.2%}")
        print(f"Nível de risco: {analysis['risk_level']}")
        print(f"Qualidade da diversificação: {analysis['diversification_quality']}")
        
        print("\nContribuição de risco por ativo:")
        for symbol, data in analysis['asset_analysis'].items():
            print(f"{symbol}: {data['risk_contribution']:.2%} (peso: {data['weight']:.2%})")
    
    print("\n=== OTIMIZAÇÃO DE CARTEIRA ===")
    symbols = ["PETR4.SA", "VALE3.SA", "ITUB4.SA", "BBDC4.SA", "MGLU3.SA", "WEGE3.SA", "RENT3.SA"]
    
    optimization = portfolio_tool.execute("optimize_allocation",
                                        symbols=symbols,
                                        objective="sharpe",
                                        constraints={"max_weight": 0.3})
    
    if optimization.get('success'):
        print(f"Retorno esperado: {optimization['expected_annual_return']:.2%}")
        print(f"Volatilidade esperada: {optimization['expected_annual_volatility']:.2%}")
        print(f"Sharpe Ratio esperado: {optimization['expected_sharpe_ratio']:.2f}")
        
        print("\nAlocação otimizada:")
        for symbol, weight in optimization['optimal_allocation'].items():
            print(f"{symbol}: {weight:.2%}")

if __name__ == "__main__":
    test_portfolio_manager()
```

---

## 7. Módulo 4: Desenvolvendo o Coach Financeiro

### 7.1 Ferramenta Financial Coach

Crie `tools/specialized/financial/financial_coach/tool.py`:

```python
# tools/specialized/financial/financial_coach/tool.py
import json
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import pandas as pd

from nexus.tools.base_tool import BaseTool

class FinancialCoach(BaseTool):
    """
    Ferramenta de coaching financeiro e educação.
    
    Funcionalidades:
    - Avaliação de perfil de risco
    - Planejamento financeiro pessoal
    - Simulações de aposentadoria
    - Educação financeira personalizada
    - Acompanhamento de objetivos
    """
    
    def __init__(self, **config):
        super().__init__(**config)
        self.name = "financial_coach"
        self.description = "Coaching e educação financeira personalizada"
        self.version = "2.0.0"
        
        # Base de conhecimento educacional
        self.educational_content = self._load_educational_content()
        
    def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        """Executa ação de coaching financeiro."""
        
        actions = {
            "assess_risk_profile": self._assess_risk_profile,
            "create_financial_plan": self._create_financial_plan,
            "retirement_simulation": self._retirement_simulation,
            "education_plan": self._create_education_plan,
            "goal_tracking": self._track_goals,
            "budget_analysis": self._analyze_budget
        }
        
        if action not in actions:
            return {"error": f"Ação '{action}' não suportada"}
            
        try:
            return actions[action](**kwargs)
        except Exception as e:
            return {"error": f"Erro na execução: {str(e)}"}
    
    def _assess_risk_profile(self, questionnaire: Dict[str, Any]) -> Dict[str, Any]:
        """
        Avalia perfil de risco do investidor.
        
        Por que o perfil de risco é fundamental?
        - Determina alocação adequada de ativos
        - Evita decisões emocionais
        - Alinha investimentos com tolerância pessoal
        - Base para todas as recomendações
        """
        
        # Pontuação baseada nas respostas
        score = 0
        max_score = 0
        
        # Idade (quanto mais jovem, maior tolerância ao risco)
        age = questionnaire.get('age', 35)
        if age < 30:
            score += 4
        elif age < 40:
            score += 3
        elif age < 50:
            score += 2
        else:
            score += 1
        max_score += 4
        
        # Horizonte de investimento
        investment_horizon = questionnaire.get('investment_horizon', 'medium')
        horizon_scores = {
            'short': 1,    # < 2 anos
            'medium': 3,   # 2-10 anos
            'long': 4      # > 10 anos
        }
        score += horizon_scores.get(investment_horizon, 2)
        max_score += 4
        
        # Experiência com investimentos
        experience = questionnaire.get('investment_experience', 'beginner')
        experience_scores = {
            'beginner': 1,
            'intermediate': 3,
            'advanced': 4
        }
        score += experience_scores.get(experience, 1)
        max_score += 4
        
        # Reação a perdas
        loss_reaction = questionnaire.get('loss_reaction', 'nervous')
        loss_scores = {
            'panic': 1,
            'nervous': 2,
            'concerned': 3,
            'calm': 4
        }
        score += loss_scores.get(loss_reaction, 2)
        max_score += 4
        
        # Situação financeira
        financial_situation = questionnaire.get('financial_situation', 'stable')
        situation_scores = {
            'tight': 1,
            'stable': 3,
            'comfortable': 4
        }
        score += situation_scores.get(financial_situation, 2)
        max_score += 4
        
        # Calcular percentual
        risk_percentage = (score / max_score) * 100
        
        # Determinar perfil
        if risk_percentage >= 80:
            profile = "ARROJADO"
            description = "Alta tolerância ao risco, busca retornos elevados"
            recommended_allocation = {
                "Renda Variável": 70,
                "Renda Fixa": 20,
                "Alternativos": 10
            }
        elif risk_percentage >= 60:
            profile = "MODERADO ARROJADO"
            description = "Boa tolerância ao risco, equilibra retorno e segurança"
            recommended_allocation = {
                "Renda Variável": 50,
                "Renda Fixa": 40,
                "Alternativos": 10
            }
        elif risk_percentage >= 40:
            profile = "MODERADO"
            description = "Tolerância média ao risco, prefere estabilidade"
            recommended_allocation = {
                "Renda Variável": 30,
                "Renda Fixa": 60,
                "Alternativos": 10
            }
        else:
            profile = "CONSERVADOR"
            description = "Baixa tolerância ao risco, prioriza segurança"
            recommended_allocation = {
                "Renda Variável": 10,
                "Renda Fixa": 80,
                "Alternativos": 10
            }
        
        return {
            "success": True,
            "risk_profile": profile,
            "risk_score": round(risk_percentage, 1),
            "description": description,
            "recommended_allocation": recommended_allocation,
            "factors_analyzed": {
                "age": age,
                "investment_horizon": investment_horizon,
                "experience": experience,
                "loss_reaction": loss_reaction,
                "financial_situation": financial_situation
            },
            "recommendations": self._get_profile_recommendations(profile),
            "assessment_date": datetime.now().isoformat()
        }
    
    def _create_financial_plan(self, client_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Cria plano financeiro personalizado.
        
        Por que um plano estruturado é essencial?
        - Define objetivos claros e mensuráveis
        - Estabelece prioridades financeiras
        - Cria roadmap para independência financeira
        - Permite acompanhamento e ajustes
        """
        
        # Dados básicos do cliente
        monthly_income = client_data.get('monthly_income', 0)
        monthly_expenses = client_data.get('monthly_expenses', 0)
        current_savings = client_data.get('current_savings', 0)
        age = client_data.get('age', 35)
        retirement_age = client_data.get('retirement_age', 65)
        
        # Objetivos financeiros
        goals = client_data.get('financial_goals', [])
        
        if monthly_income <= 0:
            return {"error": "Renda mensal deve ser maior que zero"}
        
        # Cálculos básicos
        monthly_surplus = monthly_income - monthly_expenses
        savings_rate = (monthly_surplus / monthly_income) * 100 if monthly_income > 0 else 0
        
        # Reserva de emergência
        emergency_fund_target = monthly_expenses * 6
        emergency_fund_gap = max(0, emergency_fund_target - current_savings)
        
        # Tempo para aposentadoria
        years_to_retirement = retirement_age - age
        
        # Simulação de aposentadoria (regra dos 4%)
        retirement_income_needed = monthly_expenses * 12  # Renda anual necessária
        retirement_capital_needed = retirement_income_needed / 0.04  # Regra dos 4%
        
        # Valor mensal necessário para aposentadoria (assumindo 8% a.a.)
        if years_to_retirement > 0:
            monthly_rate = 0.08 / 12
            n_payments = years_to_retirement * 12
            if monthly_rate > 0:
                monthly_investment_needed = (retirement_capital_needed * monthly_rate) / \
                                          ((1 + monthly_rate) ** n_payments - 1)
            else:
                monthly_investment_needed = retirement_capital_needed / n_payments
        else:
            monthly_investment_needed = 0
        
        # Análise de viabilidade
        available_for_investment = max(0, monthly_surplus - (emergency_fund_gap / 12))
        retirement_feasibility = "VIÁVEL" if available_for_investment >= monthly_investment_needed else "DESAFIADOR"
        
        # Prioridades financeiras
        priorities = []
        
        if emergency_fund_gap > 0:
            priorities.append({
                "priority": 1,
                "goal": "Reserva de Emergência",
                "target_amount": emergency_fund_gap,
                "monthly_allocation": min(monthly_surplus * 0.5, emergency_fund_gap / 6),
                "timeline_months": 6
            })
        
        if monthly_investment_needed > 0:
            priorities.append({
                "priority": 2,
                "goal": "Aposentadoria",
                "target_amount": retirement_capital_needed,
                "monthly_allocation": monthly_investment_needed,
                "timeline_months": years_to_retirement * 12
            })
        
        # Objetivos específicos
        for i, goal in enumerate(goals):
            goal_amount = goal.get('amount', 0)
            goal_timeline = goal.get('timeline_years', 5)
            
            if goal_amount > 0 and goal_timeline > 0:
                monthly_needed = goal_amount / (goal_timeline * 12)
                priorities.append({
                    "priority": i + 3,
                    "goal": goal.get('name', f'Objetivo {i+1}'),
                    "target_amount": goal_amount,
                    "monthly_allocation": monthly_needed,
                    "timeline_months": goal_timeline * 12
                })
        
        return {
            "success": True,
            "client_summary": {
                "monthly_income": monthly_income,
                "monthly_expenses": monthly_expenses,
                "monthly_surplus": monthly_surplus,
                "savings_rate": round(savings_rate, 1),
                "current_savings": current_savings
            },
            "emergency_fund": {
                "target_amount": emergency_fund_target,
                "current_amount": min(current_savings, emergency_fund_target),
                "gap": emergency_fund_gap,
                "status": "COMPLETA" if emergency_fund_gap == 0 else "INCOMPLETA"
            },
            "retirement_planning": {
                "years_to_retirement": years_to_retirement,
                "capital_needed": retirement_capital_needed,
                "monthly_investment_needed": round(monthly_investment_needed, 2),
                "feasibility": retirement_feasibility
            },
            "financial_priorities": priorities,
            "recommendations": self._get_plan_recommendations(savings_rate, retirement_feasibility),
            "plan_date": datetime.now().isoformat()
        }
    
    def _retirement_simulation(self, simulation_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simula diferentes cenários de aposentadoria.
        
        Por que simular cenários?
        - Mostra impacto de diferentes estratégias
        - Ajuda a definir metas realistas
        - Considera incertezas do mercado
        - Permite ajustes proativos
        """
        
        current_age = simulation_params.get('current_age', 35)
        retirement_age = simulation_params.get('retirement_age', 65)
        monthly_investment = simulation_params.get('monthly_investment', 1000)
        current_savings = simulation_params.get('current_savings', 0)
        desired_monthly_income = simulation_params.get('desired_monthly_income', 5000)
        
        years_to_retirement = retirement_age - current_age
        
        if years_to_retirement <= 0:
            return {"error": "Idade de aposentadoria deve ser maior que idade atual"}
        
        # Cenários de retorno
        scenarios = {
            "conservador": 0.06,    # 6% a.a.
            "moderado": 0.08,       # 8% a.a.
            "arrojado": 0.10        # 10% a.a.
        }
        
        results = {}
        
        for scenario_name, annual_return in scenarios.items():
            monthly_rate = annual_return / 12
            n_payments = years_to_retirement * 12
            
            # Valor futuro dos investimentos atuais
            fv_current = current_savings * (1 + annual_return) ** years_to_retirement
            
            # Valor futuro dos investimentos mensais
            if monthly_rate > 0:
                fv_monthly = monthly_investment * (((1 + monthly_rate) ** n_payments - 1) / monthly_rate)
            else:
                fv_monthly = monthly_investment * n_payments
            
            total_capital = fv_current + fv_monthly
            
            # Renda mensal na aposentadoria (regra dos 4%)
            monthly_income_4pct = (total_capital * 0.04) / 12
            
            # Análise de adequação
            income_ratio = monthly_income_4pct / desired_monthly_income if desired_monthly_income > 0 else 0
            
            if income_ratio >= 1.0:
                adequacy = "ADEQUADO"
            elif income_ratio >= 0.8:
                adequacy = "PRÓXIMO"
            else:
                adequacy = "INSUFICIENTE"
            
            results[scenario_name] = {
                "annual_return": f"{annual_return:.1%}",
                "total_capital": round(total_capital, 2),
                "monthly_income": round(monthly_income_4pct, 2),
                "income_ratio": round(income_ratio, 2),
                "adequacy": adequacy,
                "total_invested": current_savings + (monthly_investment * n_payments)
            }
        
        # Recomendações baseadas nos cenários
        recommendations = []
        
        if all(scenario['adequacy'] == 'INSUFICIENTE' for scenario in results.values()):
            recommendations.append("Considere aumentar o valor do investimento mensal")
            recommendations.append("Avalie postergar a aposentadoria em alguns anos")
            recommendations.append("Busque fontes de renda complementares")
        
        if results['conservador']['adequacy'] == 'ADEQUADO':
            recommendations.append("Seus objetivos são alcançáveis mesmo com investimentos conservadores")
        elif results['moderado']['adequacy'] == 'ADEQUADO':
            recommendations.append("Considere uma carteira moderada para atingir seus objetivos")
        else:
            recommendations.append("Será necessária uma estratégia mais arrojada")
        
        return {
            "success": True,
            "simulation_parameters": {
                "current_age": current_age,
                "retirement_age": retirement_age,
                "years_to_retirement": years_to_retirement,
                "monthly_investment": monthly_investment,
                "current_savings": current_savings,
                "desired_monthly_income": desired_monthly_income
            },
            "scenarios": results,
            "recommendations": recommendations,
            "simulation_date": datetime.now().isoformat()
        }
    
    def _load_educational_content(self) -> Dict[str, Any]:
        """Carrega base de conhecimento educacional."""
        return {
            "beginner": {
                "topics": [
                    "O que são investimentos",
                    "Renda fixa vs Renda variável", 
                    "Diversificação",
                    "Reserva de emergência",
                    "Perfil de risco"
                ],
                "duration_weeks": 4
            },
            "intermediate": {
                "topics": [
                    "Análise fundamentalista",
                    "Indicadores econômicos",
                    "Tipos de fundos",
                    "Tributação de investimentos",
                    "Planejamento de aposentadoria"
                ],
                "duration_weeks": 6
            },
            "advanced": {
                "topics": [
                    "Derivativos",
                    "Análise técnica",
                    "Gestão de risco",
                    "Investimentos internacionais",
                    "Estratégias quantitativas"
                ],
                "duration_weeks": 8
            }
        }
    
    def _get_profile_recommendations(self, profile: str) -> List[str]:
        """Gera recomendações baseadas no perfil de risco."""
        recommendations = {
            "CONSERVADOR": [
                "Foque em renda fixa (CDB, Tesouro Direto)",
                "Mantenha reserva de emergência robusta",
                "Considere fundos DI para liquidez",
                "Evite exposição alta à renda variável"
            ],
            "MODERADO": [
                "Balance renda fixa e variável",
                "Considere fundos multimercado",
                "Diversifique entre setores",
                "Monitore regularmente a carteira"
            ],
            "MODERADO ARROJADO": [
                "Aumente exposição à renda variável",
                "Considere fundos de ações",
                "Inclua investimentos internacionais",
                "Mantenha disciplina nos aportes"
            ],
            "ARROJADO": [
                "Foque em ações e fundos de crescimento",
                "Considere investimentos alternativos",
                "Aproveite volatilidade para aportes",
                "Mantenha visão de longo prazo"
            ]
        }
        
        return recommendations.get(profile, [])
    
    def _get_plan_recommendations(self, savings_rate: float, retirement_feasibility: str) -> List[str]:
        """Gera recomendações para o plano financeiro."""
        recommendations = []
        
        if savings_rate < 10:
            recommendations.append("Sua taxa de poupança está baixa. Tente reduzir gastos ou aumentar renda.")
        elif savings_rate < 20:
            recommendations.append("Taxa de poupança adequada, mas há espaço para melhoria.")
        else:
            recommendations.append("Excelente taxa de poupança! Continue assim.")
        
        if retirement_feasibility == "DESAFIADOR":
            recommendations.append("Seus objetivos de aposentadoria são ambiciosos. Considere ajustar expectativas ou aumentar aportes.")
        
        recommendations.extend([
            "Revise seu plano a cada 6 meses",
            "Mantenha disciplina nos investimentos mensais",
            "Considere aumentar aportes com aumentos salariais"
        ])
        
        return recommendations
    
    def get_available_actions(self) -> List[str]:
        return [
            "assess_risk_profile",
            "create_financial_plan",
            "retirement_simulation", 
            "education_plan",
            "goal_tracking",
            "budget_analysis"
        ]
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        return {
            "assess_risk_profile": {
                "type": "object",
                "properties": {
                    "questionnaire": {
                        "type": "object",
                        "properties": {
                            "age": {"type": "integer"},
                            "investment_horizon": {"type": "string", "enum": ["short", "medium", "long"]},
                            "investment_experience": {"type": "string", "enum": ["beginner", "intermediate", "advanced"]},
                            "loss_reaction": {"type": "string", "enum": ["panic", "nervous", "concerned", "calm"]},
                            "financial_situation": {"type": "string", "enum": ["tight", "stable", "comfortable"]}
                        }
                    }
                },
                "required": ["questionnaire"]
            },
            "create_financial_plan": {
                "type": "object",
                "properties": {
                    "client_data": {
                        "type": "object",
                        "properties": {
                            "monthly_income": {"type": "number"},
                            "monthly_expenses": {"type": "number"},
                            "current_savings": {"type": "number"},
                            "age": {"type": "integer"},
                            "retirement_age": {"type": "integer"},
                            "financial_goals": {"type": "array"}
                        }
                    }
                },
                "required": ["client_data"]
            }
        }
```

---

## 8. Módulo 5: Sistema de Memória e Aprendizado

### 8.1 Configuração da Memória Persistente

O sistema de memória do Nexus permite que os agentes mantenham contexto entre sessões e aprendam com interações passadas.

```python
# nexus/memory.py (já implementado, mas vamos entender como usar)

class MemoryManager:
    """
    Gerenciador de memória para agentes.
    
    Por que a memória é crucial?
    - Mantém contexto de clientes entre sessões
    - Aprende com decisões passadas
    - Personaliza recomendações
    - Evita repetir análises
    """
    
    def store_client_profile(self, client_id: str, profile_data: Dict[str, Any]):
        """Armazena perfil do cliente."""
        
    def get_client_history(self, client_id: str) -> Dict[str, Any]:
        """Recupera histórico do cliente."""
        
    def store_market_insight(self, insight: Dict[str, Any]):
        """Armazena insight de mercado."""
        
    def get_similar_situations(self, current_situation: Dict[str, Any]) -> List[Dict]:
        """Encontra situações similares no histórico."""
```

### 8.2 Exemplo de Uso da Memória

```python
# Exemplo: Como o Coach Financeiro usa memória
def exemplo_uso_memoria():
    """Demonstra como agentes usam memória persistente."""
    
    # Cenário: Cliente retorna após 3 meses
    client_id = "CLIENTE_001"
    
    # 1. Coach recupera histórico
    client_history = memory_manager.get_client_history(client_id)
    
    # 2. Analisa evolução
    previous_profile = client_history.get('risk_profile')
    previous_goals = client_history.get('financial_goals')
    
    # 3. Personaliza abordagem
    if previous_profile == "CONSERVADOR":
        approach = "Vamos revisar como você se sentiu com os investimentos conservadores..."
    else:
        approach = "Como foi sua experiência com a carteira mais arrojada?"
    
    # 4. Armazena nova interação
    memory_manager.store_interaction(client_id, {
        "date": datetime.now(),
        "type": "follow_up",
        "context": "Revisão trimestral",
        "insights": ["Cliente mais confiante", "Interesse em diversificar"]
    })
```

### 8.3 Configuração de Memória por Agente

```yaml
# Configuração específica de memória para cada agente
agents:
  - name: "Coach Financeiro"
    memory_scope: 
      - "client_profiles"      # Perfis de clientes
      - "education_progress"   # Progresso educacional
      - "life_goals"          # Objetivos de vida
      - "interaction_history" # Histórico de interações
    
    memory_config:
      retention_days: 1095    # 3 anos
      auto_summarize: true    # Resumir interações antigas
      similarity_threshold: 0.8
```

---

## 9. Módulo 6: Integração com Dados Externos (MCP)

### 9.1 Configuração de MCPs Financeiros

```yaml
# Servidores MCP específicos para finanças
mcp_servers:
  # Dados do mercado brasileiro
  - name: "b3_data"
    url: "https://api.b3.com.br/mcp/v1"
    auth_type: "api_key"
    auth_config:
      api_key: "${B3_API_KEY}"
    endpoints:
      - "market_data"
      - "company_info"
      - "indices"
    
  # Indicadores econômicos
  - name: "bacen_indicators"
    url: "https://api.bcb.gov.br/mcp/v1"
    auth_type: "public"
    endpoints:
      - "selic_rate"
      - "inflation"
      - "gdp"
      - "exchange_rate"
    
  # Dados internacionais
  - name: "yahoo_finance"
    url: "https://finance.yahoo.com/mcp/v1"
    auth_type: "api_key"
    auth_config:
      api_key: "${YAHOO_FINANCE_API_KEY}"
    endpoints:
      - "global_markets"
      - "commodities"
      - "currencies"
```

### 9.2 Uso de MCPs pelos Agentes

```python
# Como agentes usam MCPs em seus prompts
analista_mercado_prompt = """
Quando precisar de dados atuais do mercado brasileiro, use:
@mcp:b3_data:market_data(symbol="IBOV")

Para indicadores econômicos:
@mcp:bacen_indicators:selic_rate()
@mcp:bacen_indicators:inflation(period="12m")

Para mercados internacionais:
@mcp:yahoo_finance:global_markets(region="US")

Sempre cite a fonte e timestamp dos dados em suas análises.
"""
```

---

## 10. Módulo 7: Interface e Relatórios

### 10.1 Executando o Sistema Completo

```bash
# Iniciar o sistema de assessoria financeira
cd projects/financial_advisory

# Executar com configuração completa
python ../../main.py --config configs/financial_advisory_config.yaml

# Iniciar interface web
cd ../../nexus-web
npm run dev
```

### 10.2 Exemplo de Interação Completa

```python
# Exemplo de análise completa para cliente
def exemplo_analise_completa():
    """Demonstra fluxo completo de assessoria."""
    
    # Dados do cliente
    client_data = {
        "client_id": "CLIENTE_001",
        "name": "João Silva",
        "age": 35,
        "monthly_income": 8000,
        "monthly_expenses": 5000,
        "current_savings": 50000,
        "current_portfolio": {
            "PETR4.SA": 0.3,
            "VALE3.SA": 0.2,
            "ITUB4.SA": 0.2,
            "BBDC4.SA": 0.15,
            "MGLU3.SA": 0.15
        },
        "risk_questionnaire": {
            "age": 35,
            "investment_horizon": "long",
            "investment_experience": "intermediate",
            "loss_reaction": "concerned",
            "financial_situation": "stable"
        }
    }
    
    # 1. Coach Financeiro avalia perfil
    risk_profile = financial_coach.execute("assess_risk_profile", 
                                         questionnaire=client_data["risk_questionnaire"])
    
    # 2. Analista de Mercado analisa cenário
    market_overview = market_analyst.execute("get_market_overview", market="BR")
    
    # 3. Gestor de Carteira analisa posição atual
    portfolio_analysis = portfolio_manager.execute("analyze_portfolio",
                                                 portfolio=client_data["current_portfolio"])
    
    # 4. Orquestrador consolida recomendações
    consolidated_report = {
        "client_profile": risk_profile,
        "market_context": market_overview,
        "portfolio_analysis": portfolio_analysis,
        "recommendations": generate_recommendations(risk_profile, market_overview, portfolio_analysis)
    }
    
    return consolidated_report
```

---

## 11. Módulo 8: Deployment e Produção

### 11.1 Configuração para Produção

```yaml
# configs/production_config.yaml
version: 1.0
environment: "production"

# Configurações de segurança
security:
  encryption_key: "${ENCRYPTION_KEY}"
  jwt_secret: "${JWT_SECRET}"
  rate_limiting: true
  audit_logging: true

# Configurações de performance
performance:
  cache_enabled: true
  cache_ttl: 300
  max_concurrent_requests: 100
  request_timeout: 30

# Monitoramento
monitoring:
  metrics_enabled: true
  health_checks: true
  performance_tracking: true
  error_reporting: true

# Base de dados
database:
  host: "${DB_HOST}"
  port: "${DB_PORT}"
  name: "${DB_NAME}"
  user: "${DB_USER}"
  password: "${DB_PASSWORD}"
  ssl: true
```

### 11.2 Docker Configuration

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código
COPY . .

# Configurar usuário não-root
RUN useradd -m -u 1000 nexus
USER nexus

# Expor porta
EXPOSE 8000

# Comando de inicialização
CMD ["python", "main.py", "--config", "configs/production_config.yaml"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  nexus-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - DB_HOST=postgres
      - REDIS_HOST=redis
    depends_on:
      - postgres
      - redis
    
  nexus-web:
    build: ./nexus-web
    ports:
      - "3000:3000"
    depends_on:
      - nexus-api
    
  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=nexus
      - POSTGRES_USER=nexus
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    
  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

---

## 12. Casos de Uso Avançados

### 12.1 Análise de Carteira Institucional

```python
def analise_carteira_institucional():
    """Exemplo para carteira de grande porte."""
    
    institutional_portfolio = {
        # Ações brasileiras (40%)
        "PETR4.SA": 0.08, "VALE3.SA": 0.07, "ITUB4.SA": 0.06,
        "BBDC4.SA": 0.05, "ABEV3.SA": 0.04, "WEGE3.SA": 0.04,
        "RENT3.SA": 0.03, "LREN3.SA": 0.03,
        
        # ETFs internacionais (30%)
        "IVVB11.SA": 0.15,  # S&P 500
        "BOVA11.SA": 0.15,  # Ibovespa
        
        # Renda fixa (20%)
        "TESOURO_SELIC": 0.10,
        "CDB_CDI": 0.10,
        
        # Alternativos (10%)
        "GOLD11.SA": 0.05,  # Ouro
        "HASH11.SA": 0.05   # Criptomoedas
    }
    
    # Análise com restrições institucionais
    constraints = {
        "max_weight": 0.15,      # Máximo 15% por ativo
        "min_weight": 0.02,      # Mínimo 2% por ativo
        "max_sector": 0.25,      # Máximo 25% por setor
        "liquidity_min": 1000000 # Liquidez mínima diária
    }
    
    return portfolio_analyzer.execute("analyze_portfolio",
                                    portfolio=institutional_portfolio,
                                    constraints=constraints,
                                    period="3y")
```

### 12.2 Simulação de Stress Test

```python
def stress_test_scenario():
    """Simula cenários de stress para carteira."""
    
    scenarios = {
        "crise_2008": {
            "market_drop": -0.40,
            "volatility_increase": 2.5,
            "correlation_increase": 0.8
        },
        "covid_2020": {
            "market_drop": -0.35,
            "volatility_increase": 3.0,
            "correlation_increase": 0.9
        },
        "inflacao_alta": {
            "interest_rate_increase": 0.05,
            "currency_devaluation": 0.20,
            "commodity_increase": 0.30
        }
    }
    
    for scenario_name, params in scenarios.items():
        result = risk_analyzer.execute("stress_test",
                                     scenario=scenario_name,
                                     parameters=params)
        print(f"Cenário {scenario_name}: VaR = {result['var']:.2%}")
```

---

## 13. Troubleshooting e Otimização

### 13.1 Problemas Comuns e Soluções

#### **Erro: "Dados não encontrados para símbolo"**

```python
# Solução: Validação de símbolos
def validate_symbol(symbol: str) -> bool:
    """Valida se símbolo existe."""
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        return 'regularMarketPrice' in info or 'previousClose' in info
    except:
        return False

# Uso
if not validate_symbol("PETR4.SA"):
    return {"error": f"Símbolo {symbol} não encontrado"}
```

#### **Erro: "Rate limit exceeded"**

```python
# Solução: Implementar cache e rate limiting
import time
from functools import wraps

def rate_limit(calls_per_minute=60):
    """Decorator para rate limiting."""
    def decorator(func):
        last_called = [0.0]
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            elapsed = time.time() - last_called[0]
            left_to_wait = 60.0 / calls_per_minute - elapsed
            if left_to_wait > 0:
                time.sleep(left_to_wait)
            ret = func(*args, **kwargs)
            last_called[0] = time.time()
            return ret
        return wrapper
    return decorator
```

#### **Performance: Análises lentas**

```python
# Solução: Processamento paralelo
import concurrent.futures
from typing import List

def analyze_multiple_stocks(symbols: List[str]) -> Dict[str, Any]:
    """Analisa múltiplas ações em paralelo."""
    
    def analyze_single_stock(symbol):
        return market_analyzer.execute("analyze_stock", symbol=symbol)
    
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        future_to_symbol = {
            executor.submit(analyze_single_stock, symbol): symbol 
            for symbol in symbols
        }
        
        for future in concurrent.futures.as_completed(future_to_symbol):
            symbol = future_to_symbol[future]
            try:
                results[symbol] = future.result()
            except Exception as e:
                results[symbol] = {"error": str(e)}
    
    return results
```

### 13.2 Monitoramento e Métricas

```python
# Sistema de métricas
class MetricsCollector:
    """Coleta métricas do sistema."""
    
    def __init__(self):
        self.metrics = {}
    
    def record_analysis_time(self, agent_name: str, duration: float):
        """Registra tempo de análise."""
        if agent_name not in self.metrics:
            self.metrics[agent_name] = []
        self.metrics[agent_name].append(duration)
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Gera relatório de performance."""
        report = {}
        
        for agent, times in self.metrics.items():
            report[agent] = {
                "avg_time": np.mean(times),
                "max_time": np.max(times),
                "min_time": np.min(times),
                "total_calls": len(times)
            }
        
        return report
```

### 13.3 Testes Automatizados

```python
# test_financial_system.py
import unittest
from unittest.mock import patch, MagicMock

class TestFinancialSystem(unittest.TestCase):
    """Testes para sistema financeiro."""
    
    def setUp(self):
        """Configuração dos testes."""
        self.market_analyzer = MarketAnalyzer()
        self.portfolio_analyzer = PortfolioAnalyzer()
        self.financial_coach = FinancialCoach()
    
    def test_market_overview(self):
        """Testa visão geral do mercado."""
        result = self.market_analyzer.execute("get_market_overview", market="BR")
        
        self.assertTrue(result.get('success'))
        self.assertIn('market_sentiment', result)
        self.assertIn('indices', result)
    
    @patch('yfinance.download')
    def test_portfolio_analysis_with_mock(self, mock_download):
        """Testa análise de carteira com dados mockados."""
        # Mock dos dados
        mock_data = pd.DataFrame({
            'PETR4.SA': [100, 101, 99, 102, 98],
            'VALE3.SA': [50, 52, 48, 53, 49]
        })
        mock_download.return_value = mock_data
        
        portfolio = {"PETR4.SA": 0.6, "VALE3.SA": 0.4}
        result = self.portfolio_analyzer.execute("analyze_portfolio", 
                                               portfolio=portfolio)
        
        self.assertTrue(result.get('success'))
        self.assertIn('sharpe_ratio', result)
    
    def test_risk_profile_assessment(self):
        """Testa avaliação de perfil de risco."""
        questionnaire = {
            "age": 30,
            "investment_horizon": "long",
            "investment_experience": "intermediate",
            "loss_reaction": "calm",
            "financial_situation": "comfortable"
        }
        
        result = self.financial_coach.execute("assess_risk_profile",
                                            questionnaire=questionnaire)
        
        self.assertTrue(result.get('success'))
        self.assertIn('risk_profile', result)
        self.assertIn('recommended_allocation', result)

if __name__ == '__main__':
    unittest.main()
```

---

## Conclusão

Este guia completo demonstrou como construir um **sistema profissional de assessoria financeira** usando o Nexus AI Engine. Você aprendeu:

### **Conceitos Fundamentais**
- **Arquitetura multi-agente** especializada
- **Sistema de memória** persistente
- **Integração MCP** para dados externos
- **Ferramentas modulares** e extensíveis

### **Implementação Prática**
- **4 agentes especializados** com personas detalhadas
- **Ferramentas financeiras** robustas e testadas
- **Fluxos de colaboração** estruturados
- **Interface profissional** para monitoramento

### **Funcionalidades Avançadas**
- **Otimização de carteiras** com Teoria Moderna de Portfólio
- **Análise de risco** quantitativa (VaR, stress tests)
- **Planejamento financeiro** personalizado
- **Simulações de aposentadoria** com múltiplos cenários

### **Produção e Escalabilidade**
- **Configuração para produção** com Docker
- **Monitoramento e métricas** de performance
- **Testes automatizados** abrangentes
- **Troubleshooting** de problemas comuns

### **Próximos Passos**

1. **Personalize** as ferramentas para suas necessidades específicas
2. **Integre** com suas fontes de dados proprietárias
3. **Expanda** com novos agentes especializados
4. **Implemente** em produção com monitoramento robusto

O Nexus AI Engine fornece a **base sólida** para construir soluções de IA multi-agente em qualquer domínio. Este exemplo financeiro demonstra o **potencial completo** do framework, mas os mesmos princípios se aplicam a **consultoria jurídica**, **gerenciamento de projetos**, **educação** e muito mais.

**Lembre-se**: O sucesso de um sistema multi-agente está na **especialização clara** de cada agente, **colaboração estruturada** entre eles, e **ferramentas robustas** que fornecem dados confiáveis para tomada de decisão.

---

**🚀 Agora você tem todas as ferramentas para construir seu próprio sistema de assessoria financeira com IA multi-agente!**
