"""
Ferramenta de Análise de Mercado Financeiro para AIgents.

Esta ferramenta fornece análises abrangentes do mercado financeiro,
incluindo ações, fundos, índices e indicadores econômicos.
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
import yfinance as yf
from dataclasses import dataclass

from aigents.tools.base_tool import BaseTool

logger = logging.getLogger(__name__)


@dataclass
class MarketData:
    """Estrutura para dados de mercado."""
    symbol: str
    name: str
    price: float
    change: float
    change_percent: float
    volume: int
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    dividend_yield: Optional[float] = None


class MarketAnalyzer(BaseTool):
    """
    Ferramenta para análise de mercado financeiro.
    
    Funcionalidades:
    - Análise de ações individuais
    - Comparação de ativos
    - Análise de índices (Ibovespa, S&P 500, etc.)
    - Screening de ações por critérios
    - Análise técnica básica
    - Dados de fundos imobiliários
    """
    
    def __init__(self, **config):
        super().__init__(**config)
        self.name = "market_analyzer"
        self.description = "Análise abrangente do mercado financeiro brasileiro e internacional"
        
        # APIs e configurações
        self.alpha_vantage_key = config.get('alpha_vantage_key')
        self.use_cache = config.get('use_cache', True)
        self.cache_duration = config.get('cache_duration', 300)  # 5 minutos
        
        # Cache simples
        self._cache = {}
    
    def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        """
        Executa análise de mercado.
        
        Args:
            action (str): Tipo de análise
            **kwargs: Parâmetros específicos da ação
            
        Returns:
            Dict: Resultado da análise
        """
        try:
            if action == "analyze_stock":
                return self._analyze_stock(kwargs.get('symbol'), kwargs.get('period', '1mo'))
            
            elif action == "compare_stocks":
                return self._compare_stocks(kwargs.get('symbols', []), kwargs.get('period', '1mo'))
            
            elif action == "screen_stocks":
                return self._screen_stocks(kwargs.get('criteria', {}))
            
            elif action == "analyze_index":
                return self._analyze_index(kwargs.get('index', 'BVSP'), kwargs.get('period', '1mo'))
            
            elif action == "get_market_overview":
                return self._get_market_overview()
            
            elif action == "analyze_fiis":
                return self._analyze_fiis(kwargs.get('criteria', {}))
            
            elif action == "technical_analysis":
                return self._technical_analysis(kwargs.get('symbol'), kwargs.get('period', '3mo'))
            
            elif action == "sector_analysis":
                return self._sector_analysis(kwargs.get('sector'))
            
            else:
                return {
                    'success': False,
                    'error': f'Ação não reconhecida: {action}',
                    'available_actions': [
                        'analyze_stock', 'compare_stocks', 'screen_stocks',
                        'analyze_index', 'get_market_overview', 'analyze_fiis',
                        'technical_analysis', 'sector_analysis'
                    ]
                }
                
        except Exception as e:
            logger.error(f"Erro na análise de mercado: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _analyze_stock(self, symbol: str, period: str = '1mo') -> Dict[str, Any]:
        """Analisa uma ação específica."""
        if not symbol:
            return {'success': False, 'error': 'Símbolo da ação é obrigatório'}
        
        # Adicionar sufixo .SA para ações brasileiras se necessário
        if not symbol.endswith('.SA') and len(symbol) <= 6 and symbol.isalpha():
            symbol = f"{symbol}.SA"
        
        try:
            # Obter dados da ação
            stock = yf.Ticker(symbol)
            info = stock.info
            hist = stock.history(period=period)
            
            if hist.empty:
                return {'success': False, 'error': f'Dados não encontrados para {symbol}'}
            
            # Calcular métricas
            current_price = hist['Close'].iloc[-1]
            prev_price = hist['Close'].iloc[-2] if len(hist) > 1 else current_price
            change = current_price - prev_price
            change_percent = (change / prev_price) * 100 if prev_price != 0 else 0
            
            # Análise técnica básica
            sma_20 = hist['Close'].rolling(window=20).mean().iloc[-1] if len(hist) >= 20 else None
            sma_50 = hist['Close'].rolling(window=50).mean().iloc[-1] if len(hist) >= 50 else None
            
            # Volatilidade
            volatility = hist['Close'].pct_change().std() * np.sqrt(252) * 100  # Anualizada
            
            # Volume médio
            avg_volume = hist['Volume'].mean()
            
            result = {
                'success': True,
                'symbol': symbol,
                'company_name': info.get('longName', 'N/A'),
                'sector': info.get('sector', 'N/A'),
                'industry': info.get('industry', 'N/A'),
                'current_price': round(current_price, 2),
                'change': round(change, 2),
                'change_percent': round(change_percent, 2),
                'volume': int(hist['Volume'].iloc[-1]),
                'avg_volume': int(avg_volume),
                'market_cap': info.get('marketCap'),
                'pe_ratio': info.get('trailingPE'),
                'dividend_yield': info.get('dividendYield'),
                'volatility_annual': round(volatility, 2),
                'technical_indicators': {
                    'sma_20': round(sma_20, 2) if sma_20 else None,
                    'sma_50': round(sma_50, 2) if sma_50 else None,
                    'price_vs_sma20': round((current_price / sma_20 - 1) * 100, 2) if sma_20 else None
                },
                'price_range_52w': {
                    'high': info.get('fiftyTwoWeekHigh'),
                    'low': info.get('fiftyTwoWeekLow')
                },
                'analysis_period': period,
                'last_update': datetime.now().isoformat()
            }
            
            # Adicionar recomendação simples
            result['recommendation'] = self._generate_simple_recommendation(result)
            
            return result
            
        except Exception as e:
            return {'success': False, 'error': f'Erro ao analisar {symbol}: {str(e)}'}
    
    def _compare_stocks(self, symbols: List[str], period: str = '1mo') -> Dict[str, Any]:
        """Compara múltiplas ações."""
        if not symbols or len(symbols) < 2:
            return {'success': False, 'error': 'Pelo menos 2 símbolos são necessários para comparação'}
        
        comparisons = []
        
        for symbol in symbols:
            analysis = self._analyze_stock(symbol, period)
            if analysis['success']:
                comparisons.append(analysis)
        
        if not comparisons:
            return {'success': False, 'error': 'Nenhuma ação válida encontrada'}
        
        # Criar tabela comparativa
        comparison_table = []
        for stock in comparisons:
            comparison_table.append({
                'Symbol': stock['symbol'],
                'Company': stock['company_name'],
                'Price': stock['current_price'],
                'Change %': stock['change_percent'],
                'P/E': stock['pe_ratio'],
                'Div Yield': stock['dividend_yield'],
                'Volatility': stock['volatility_annual']
            })
        
        # Encontrar melhor e pior performance
        best_performer = max(comparisons, key=lambda x: x['change_percent'])
        worst_performer = min(comparisons, key=lambda x: x['change_percent'])
        
        return {
            'success': True,
            'comparison_table': comparison_table,
            'summary': {
                'total_stocks': len(comparisons),
                'best_performer': {
                    'symbol': best_performer['symbol'],
                    'change_percent': best_performer['change_percent']
                },
                'worst_performer': {
                    'symbol': worst_performer['symbol'],
                    'change_percent': worst_performer['change_percent']
                }
            },
            'period': period,
            'last_update': datetime.now().isoformat()
        }
    
    def _screen_stocks(self, criteria: Dict[str, Any]) -> Dict[str, Any]:
        """Faz screening de ações baseado em critérios."""
        # Lista de ações brasileiras populares para screening
        brazilian_stocks = [
            'PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA',
            'WEGE3.SA', 'MGLU3.SA', 'VVAR3.SA', 'RENT3.SA', 'LREN3.SA',
            'GGBR4.SA', 'USIM5.SA', 'CSNA3.SA', 'JBSS3.SA', 'BEEF3.SA'
        ]
        
        min_pe = criteria.get('min_pe', 0)
        max_pe = criteria.get('max_pe', 100)
        min_div_yield = criteria.get('min_div_yield', 0)
        min_market_cap = criteria.get('min_market_cap', 0)
        sector = criteria.get('sector')
        
        screened_stocks = []
        
        for symbol in brazilian_stocks:
            try:
                analysis = self._analyze_stock(symbol, '1mo')
                if not analysis['success']:
                    continue
                
                # Aplicar critérios
                pe_ratio = analysis.get('pe_ratio') or 0
                div_yield = analysis.get('dividend_yield') or 0
                market_cap = analysis.get('market_cap') or 0
                stock_sector = analysis.get('sector', '')
                
                # Converter dividend yield para porcentagem
                div_yield_pct = div_yield * 100 if div_yield else 0
                
                if (min_pe <= pe_ratio <= max_pe and
                    div_yield_pct >= min_div_yield and
                    market_cap >= min_market_cap and
                    (not sector or sector.lower() in stock_sector.lower())):
                    
                    screened_stocks.append({
                        'symbol': analysis['symbol'],
                        'company': analysis['company_name'],
                        'sector': analysis['sector'],
                        'price': analysis['current_price'],
                        'change_percent': analysis['change_percent'],
                        'pe_ratio': pe_ratio,
                        'dividend_yield': div_yield_pct,
                        'market_cap': market_cap
                    })
                    
            except Exception as e:
                logger.warning(f"Erro ao analisar {symbol} no screening: {str(e)}")
                continue
        
        # Ordenar por dividend yield decrescente
        screened_stocks.sort(key=lambda x: x['dividend_yield'], reverse=True)
        
        return {
            'success': True,
            'screened_stocks': screened_stocks,
            'total_found': len(screened_stocks),
            'criteria_applied': criteria,
            'last_update': datetime.now().isoformat()
        }
    
    def _analyze_index(self, index: str, period: str = '1mo') -> Dict[str, Any]:
        """Analisa um índice de mercado."""
        # Mapeamento de índices
        index_symbols = {
            'BVSP': '^BVSP',  # Ibovespa
            'IBOVESPA': '^BVSP',
            'SPX': '^GSPC',   # S&P 500
            'SP500': '^GSPC',
            'NASDAQ': '^IXIC',
            'DOW': '^DJI',
            'IFIX': 'IFIX.SA'  # Índice de Fundos Imobiliários
        }
        
        symbol = index_symbols.get(index.upper(), index)
        
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period)
            
            if hist.empty:
                return {'success': False, 'error': f'Dados não encontrados para índice {index}'}
            
            current_value = hist['Close'].iloc[-1]
            prev_value = hist['Close'].iloc[-2] if len(hist) > 1 else current_value
            change = current_value - prev_value
            change_percent = (change / prev_value) * 100 if prev_value != 0 else 0
            
            # Máxima e mínima do período
            period_high = hist['High'].max()
            period_low = hist['Low'].min()
            
            # Volatilidade
            volatility = hist['Close'].pct_change().std() * np.sqrt(252) * 100
            
            return {
                'success': True,
                'index': index.upper(),
                'symbol': symbol,
                'current_value': round(current_value, 2),
                'change': round(change, 2),
                'change_percent': round(change_percent, 2),
                'period_high': round(period_high, 2),
                'period_low': round(period_low, 2),
                'volatility': round(volatility, 2),
                'analysis_period': period,
                'last_update': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro ao analisar índice {index}: {str(e)}'}
    
    def _get_market_overview(self) -> Dict[str, Any]:
        """Obtém visão geral do mercado."""
        indices = ['BVSP', 'SPX', 'NASDAQ']
        overview = {}
        
        for index in indices:
            analysis = self._analyze_index(index, '1d')
            if analysis['success']:
                overview[index] = {
                    'value': analysis['current_value'],
                    'change_percent': analysis['change_percent']
                }
        
        # Adicionar algumas ações importantes
        important_stocks = ['PETR4.SA', 'VALE3.SA', 'ITUB4.SA']
        stock_overview = {}
        
        for stock in important_stocks:
            analysis = self._analyze_stock(stock, '1d')
            if analysis['success']:
                stock_overview[stock] = {
                    'price': analysis['current_price'],
                    'change_percent': analysis['change_percent']
                }
        
        return {
            'success': True,
            'indices': overview,
            'key_stocks': stock_overview,
            'market_sentiment': self._assess_market_sentiment(overview),
            'last_update': datetime.now().isoformat()
        }
    
    def _analyze_fiis(self, criteria: Dict[str, Any]) -> Dict[str, Any]:
        """Analisa Fundos de Investimento Imobiliário."""
        # Lista de FIIs populares
        fiis = [
            'HGLG11.SA', 'XPML11.SA', 'KNRI11.SA', 'BCFF11.SA', 'MXRF11.SA',
            'HGRU11.SA', 'GGRC11.SA', 'VISC11.SA', 'XPLG11.SA', 'KNCR11.SA'
        ]
        
        min_div_yield = criteria.get('min_div_yield', 8.0)  # 8% mínimo
        
        fii_analysis = []
        
        for fii in fiis:
            try:
                analysis = self._analyze_stock(fii, '1mo')
                if analysis['success']:
                    div_yield = (analysis.get('dividend_yield') or 0) * 100
                    
                    if div_yield >= min_div_yield:
                        fii_analysis.append({
                            'symbol': analysis['symbol'],
                            'price': analysis['current_price'],
                            'change_percent': analysis['change_percent'],
                            'dividend_yield': div_yield,
                            'volatility': analysis['volatility_annual']
                        })
                        
            except Exception as e:
                logger.warning(f"Erro ao analisar FII {fii}: {str(e)}")
                continue
        
        # Ordenar por dividend yield
        fii_analysis.sort(key=lambda x: x['dividend_yield'], reverse=True)
        
        return {
            'success': True,
            'fiis': fii_analysis,
            'total_found': len(fii_analysis),
            'criteria': criteria,
            'last_update': datetime.now().isoformat()
        }
    
    def _technical_analysis(self, symbol: str, period: str = '3mo') -> Dict[str, Any]:
        """Realiza análise técnica básica."""
        analysis = self._analyze_stock(symbol, period)
        if not analysis['success']:
            return analysis
        
        try:
            stock = yf.Ticker(symbol)
            hist = stock.history(period=period)
            
            # Médias móveis
            sma_20 = hist['Close'].rolling(window=20).mean()
            sma_50 = hist['Close'].rolling(window=50).mean()
            
            # RSI (Relative Strength Index)
            delta = hist['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            
            # MACD
            ema_12 = hist['Close'].ewm(span=12).mean()
            ema_26 = hist['Close'].ewm(span=26).mean()
            macd = ema_12 - ema_26
            signal = macd.ewm(span=9).mean()
            
            current_price = hist['Close'].iloc[-1]
            current_rsi = rsi.iloc[-1]
            current_macd = macd.iloc[-1]
            current_signal = signal.iloc[-1]
            
            # Sinais técnicos
            signals = []
            
            if current_rsi < 30:
                signals.append("RSI indica sobrevenda - possível compra")
            elif current_rsi > 70:
                signals.append("RSI indica sobrecompra - possível venda")
            
            if current_macd > current_signal:
                signals.append("MACD acima da linha de sinal - tendência de alta")
            else:
                signals.append("MACD abaixo da linha de sinal - tendência de baixa")
            
            if not sma_20.empty and current_price > sma_20.iloc[-1]:
                signals.append("Preço acima da média móvel de 20 dias")
            
            return {
                'success': True,
                'symbol': symbol,
                'technical_indicators': {
                    'rsi': round(current_rsi, 2),
                    'macd': round(current_macd, 2),
                    'macd_signal': round(current_signal, 2),
                    'sma_20': round(sma_20.iloc[-1], 2) if not sma_20.empty else None,
                    'sma_50': round(sma_50.iloc[-1], 2) if not sma_50.empty else None
                },
                'signals': signals,
                'analysis_period': period,
                'last_update': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na análise técnica: {str(e)}'}
    
    def _sector_analysis(self, sector: str) -> Dict[str, Any]:
        """Analisa um setor específico."""
        # Mapeamento de setores para ações
        sector_stocks = {
            'banking': ['ITUB4.SA', 'BBDC4.SA', 'BBAS3.SA', 'SANB11.SA'],
            'oil': ['PETR4.SA', 'PETR3.SA'],
            'mining': ['VALE3.SA', 'GGBR4.SA', 'USIM5.SA', 'CSNA3.SA'],
            'retail': ['MGLU3.SA', 'LREN3.SA', 'VVAR3.SA', 'AMER3.SA'],
            'utilities': ['ELET3.SA', 'CMIG4.SA', 'CPFE3.SA']
        }
        
        stocks = sector_stocks.get(sector.lower(), [])
        if not stocks:
            return {'success': False, 'error': f'Setor {sector} não encontrado'}
        
        sector_data = []
        total_change = 0
        
        for stock in stocks:
            analysis = self._analyze_stock(stock, '1mo')
            if analysis['success']:
                sector_data.append({
                    'symbol': analysis['symbol'],
                    'company': analysis['company_name'],
                    'price': analysis['current_price'],
                    'change_percent': analysis['change_percent'],
                    'pe_ratio': analysis['pe_ratio']
                })
                total_change += analysis['change_percent']
        
        avg_change = total_change / len(sector_data) if sector_data else 0
        
        return {
            'success': True,
            'sector': sector.title(),
            'stocks': sector_data,
            'sector_performance': round(avg_change, 2),
            'total_stocks_analyzed': len(sector_data),
            'last_update': datetime.now().isoformat()
        }
    
    def _generate_simple_recommendation(self, analysis: Dict[str, Any]) -> str:
        """Gera recomendação simples baseada na análise."""
        change_percent = analysis.get('change_percent', 0)
        pe_ratio = analysis.get('pe_ratio')
        div_yield = analysis.get('dividend_yield', 0) * 100 if analysis.get('dividend_yield') else 0
        
        recommendations = []
        
        if change_percent > 5:
            recommendations.append("Ação em forte alta recente")
        elif change_percent < -5:
            recommendations.append("Ação em forte queda recente - possível oportunidade")
        
        if pe_ratio and pe_ratio < 10:
            recommendations.append("P/E baixo - possível subvalorização")
        elif pe_ratio and pe_ratio > 25:
            recommendations.append("P/E alto - possível sobrevalorização")
        
        if div_yield > 6:
            recommendations.append("Alto dividend yield - boa para renda")
        
        return "; ".join(recommendations) if recommendations else "Análise neutra"
    
    def _assess_market_sentiment(self, indices: Dict[str, Any]) -> str:
        """Avalia o sentimento geral do mercado."""
        positive_count = sum(1 for data in indices.values() if data['change_percent'] > 0)
        total_count = len(indices)
        
        if positive_count / total_count >= 0.7:
            return "Positivo"
        elif positive_count / total_count <= 0.3:
            return "Negativo"
        else:
            return "Neutro"
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        """Retorna o schema de parâmetros da ferramenta."""
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "analyze_stock", "compare_stocks", "screen_stocks",
                        "analyze_index", "get_market_overview", "analyze_fiis",
                        "technical_analysis", "sector_analysis"
                    ],
                    "description": "Tipo de análise a ser realizada"
                },
                "symbol": {
                    "type": "string",
                    "description": "Símbolo da ação (ex: PETR4, VALE3)"
                },
                "symbols": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Lista de símbolos para comparação"
                },
                "period": {
                    "type": "string",
                    "enum": ["1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y"],
                    "description": "Período de análise"
                },
                "criteria": {
                    "type": "object",
                    "description": "Critérios para screening de ações"
                },
                "index": {
                    "type": "string",
                    "description": "Índice a ser analisado (BVSP, SPX, NASDAQ)"
                },
                "sector": {
                    "type": "string",
                    "description": "Setor para análise (banking, oil, mining, retail, utilities)"
                }
            },
            "required": ["action"]
        }
