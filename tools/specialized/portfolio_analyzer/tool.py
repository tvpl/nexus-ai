"""
Ferramenta de Análise de Carteira de Investimentos para AIgents.

Esta ferramenta fornece análises abrangentes de carteiras de investimento,
incluindo diversificação, risco, performance e recomendações de rebalanceamento.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import logging
import yfinance as yf
from dataclasses import dataclass
import json

from aigents.tools.base_tool import BaseTool

logger = logging.getLogger(__name__)


@dataclass
class PortfolioPosition:
    """Representa uma posição na carteira."""
    symbol: str
    quantity: float
    avg_cost: float
    current_price: float
    sector: str = "Unknown"
    
    @property
    def market_value(self) -> float:
        return self.quantity * self.current_price
    
    @property
    def total_cost(self) -> float:
        return self.quantity * self.avg_cost
    
    @property
    def unrealized_gain_loss(self) -> float:
        return self.market_value - self.total_cost
    
    @property
    def return_percent(self) -> float:
        if self.total_cost == 0:
            return 0
        return (self.unrealized_gain_loss / self.total_cost) * 100


class PortfolioAnalyzer(BaseTool):
    """
    Ferramenta para análise de carteira de investimentos.
    
    Funcionalidades:
    - Análise de performance da carteira
    - Análise de diversificação
    - Cálculo de risco (volatilidade, VaR)
    - Recomendações de rebalanceamento
    - Análise de correlação entre ativos
    - Comparação com benchmarks
    """
    
    def __init__(self, **config):
        super().__init__(**config)
        self.name = "portfolio_analyzer"
        self.description = "Análise abrangente de carteiras de investimento"
        
        # Configurações
        self.risk_free_rate = config.get('risk_free_rate', 0.1075)  # Taxa Selic atual
        self.benchmark_symbol = config.get('benchmark_symbol', '^BVSP')  # Ibovespa
        
    def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        """
        Executa análise de carteira.
        
        Args:
            action (str): Tipo de análise
            **kwargs: Parâmetros específicos da ação
            
        Returns:
            Dict: Resultado da análise
        """
        try:
            if action == "analyze_portfolio":
                return self._analyze_portfolio(kwargs.get('positions', []), kwargs.get('period', '1y'))
            
            elif action == "calculate_risk":
                return self._calculate_risk(kwargs.get('positions', []), kwargs.get('period', '1y'))
            
            elif action == "suggest_rebalancing":
                return self._suggest_rebalancing(
                    kwargs.get('positions', []),
                    kwargs.get('target_allocation', {}),
                    kwargs.get('tolerance', 0.05)
                )
            
            elif action == "analyze_diversification":
                return self._analyze_diversification(kwargs.get('positions', []))
            
            elif action == "compare_benchmark":
                return self._compare_benchmark(kwargs.get('positions', []), kwargs.get('period', '1y'))
            
            elif action == "correlation_analysis":
                return self._correlation_analysis(kwargs.get('positions', []), kwargs.get('period', '1y'))
            
            elif action == "performance_attribution":
                return self._performance_attribution(kwargs.get('positions', []), kwargs.get('period', '1y'))
            
            elif action == "optimize_portfolio":
                return self._optimize_portfolio(kwargs.get('symbols', []), kwargs.get('risk_tolerance', 'moderate'))
            
            else:
                return {
                    'success': False,
                    'error': f'Ação não reconhecida: {action}',
                    'available_actions': [
                        'analyze_portfolio', 'calculate_risk', 'suggest_rebalancing',
                        'analyze_diversification', 'compare_benchmark', 'correlation_analysis',
                        'performance_attribution', 'optimize_portfolio'
                    ]
                }
                
        except Exception as e:
            logger.error(f"Erro na análise de carteira: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _analyze_portfolio(self, positions: List[Dict], period: str = '1y') -> Dict[str, Any]:
        """Análise completa da carteira."""
        if not positions:
            return {'success': False, 'error': 'Posições da carteira são obrigatórias'}
        
        try:
            # Converter para objetos PortfolioPosition
            portfolio_positions = []
            total_market_value = 0
            total_cost = 0
            
            for pos in positions:
                # Obter preço atual
                symbol = pos['symbol']
                if not symbol.endswith('.SA') and len(symbol) <= 6 and symbol.isalpha():
                    symbol = f"{symbol}.SA"
                
                ticker = yf.Ticker(symbol)
                info = ticker.info
                hist = ticker.history(period='1d')
                
                if hist.empty:
                    logger.warning(f"Dados não encontrados para {symbol}")
                    continue
                
                current_price = hist['Close'].iloc[-1]
                sector = info.get('sector', 'Unknown')
                
                position = PortfolioPosition(
                    symbol=symbol,
                    quantity=pos['quantity'],
                    avg_cost=pos['avg_cost'],
                    current_price=current_price,
                    sector=sector
                )
                
                portfolio_positions.append(position)
                total_market_value += position.market_value
                total_cost += position.total_cost
            
            if not portfolio_positions:
                return {'success': False, 'error': 'Nenhuma posição válida encontrada'}
            
            # Calcular métricas da carteira
            total_gain_loss = total_market_value - total_cost
            total_return_percent = (total_gain_loss / total_cost) * 100 if total_cost > 0 else 0
            
            # Análise por posição
            position_analysis = []
            for pos in portfolio_positions:
                weight = (pos.market_value / total_market_value) * 100
                position_analysis.append({
                    'symbol': pos.symbol,
                    'sector': pos.sector,
                    'quantity': pos.quantity,
                    'avg_cost': round(pos.avg_cost, 2),
                    'current_price': round(pos.current_price, 2),
                    'market_value': round(pos.market_value, 2),
                    'weight_percent': round(weight, 2),
                    'gain_loss': round(pos.unrealized_gain_loss, 2),
                    'return_percent': round(pos.return_percent, 2)
                })
            
            # Análise por setor
            sector_analysis = {}
            for pos in portfolio_positions:
                sector = pos.sector
                if sector not in sector_analysis:
                    sector_analysis[sector] = {
                        'market_value': 0,
                        'weight_percent': 0,
                        'positions': 0
                    }
                
                sector_analysis[sector]['market_value'] += pos.market_value
                sector_analysis[sector]['positions'] += 1
            
            for sector in sector_analysis:
                sector_analysis[sector]['weight_percent'] = round(
                    (sector_analysis[sector]['market_value'] / total_market_value) * 100, 2
                )
                sector_analysis[sector]['market_value'] = round(sector_analysis[sector]['market_value'], 2)
            
            # Top e bottom performers
            sorted_positions = sorted(position_analysis, key=lambda x: x['return_percent'], reverse=True)
            top_performer = sorted_positions[0] if sorted_positions else None
            bottom_performer = sorted_positions[-1] if sorted_positions else None
            
            return {
                'success': True,
                'portfolio_summary': {
                    'total_market_value': round(total_market_value, 2),
                    'total_cost': round(total_cost, 2),
                    'total_gain_loss': round(total_gain_loss, 2),
                    'total_return_percent': round(total_return_percent, 2),
                    'number_of_positions': len(portfolio_positions)
                },
                'positions': position_analysis,
                'sector_allocation': sector_analysis,
                'top_performer': top_performer,
                'bottom_performer': bottom_performer,
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na análise da carteira: {str(e)}'}
    
    def _calculate_risk(self, positions: List[Dict], period: str = '1y') -> Dict[str, Any]:
        """Calcula métricas de risco da carteira."""
        if not positions:
            return {'success': False, 'error': 'Posições da carteira são obrigatórias'}
        
        try:
            symbols = []
            weights = []
            
            # Obter símbolos e pesos
            for pos in positions:
                symbol = pos['symbol']
                if not symbol.endswith('.SA') and len(symbol) <= 6 and symbol.isalpha():
                    symbol = f"{symbol}.SA"
                symbols.append(symbol)
                weights.append(pos.get('weight', 1.0))
            
            # Normalizar pesos
            total_weight = sum(weights)
            weights = [w / total_weight for w in weights]
            
            # Obter dados históricos
            data = yf.download(symbols, period=period, progress=False)['Close']
            
            if data.empty:
                return {'success': False, 'error': 'Dados históricos não encontrados'}
            
            # Calcular retornos
            returns = data.pct_change().dropna()
            
            # Retorno da carteira
            portfolio_returns = (returns * weights).sum(axis=1)
            
            # Métricas de risco
            portfolio_volatility = portfolio_returns.std() * np.sqrt(252) * 100  # Anualizada
            portfolio_return = portfolio_returns.mean() * 252 * 100  # Anualizada
            
            # Sharpe Ratio
            sharpe_ratio = (portfolio_return - self.risk_free_rate * 100) / portfolio_volatility if portfolio_volatility > 0 else 0
            
            # Value at Risk (VaR) - 95% confiança
            var_95 = np.percentile(portfolio_returns, 5) * 100
            
            # Maximum Drawdown
            cumulative_returns = (1 + portfolio_returns).cumprod()
            rolling_max = cumulative_returns.expanding().max()
            drawdown = (cumulative_returns - rolling_max) / rolling_max
            max_drawdown = drawdown.min() * 100
            
            # Beta em relação ao benchmark
            benchmark = yf.download(self.benchmark_symbol, period=period, progress=False)['Close']
            benchmark_returns = benchmark.pct_change().dropna()
            
            # Alinhar datas
            aligned_data = pd.concat([portfolio_returns, benchmark_returns], axis=1, join='inner')
            aligned_data.columns = ['portfolio', 'benchmark']
            
            beta = np.cov(aligned_data['portfolio'], aligned_data['benchmark'])[0, 1] / np.var(aligned_data['benchmark'])
            
            # Correlação com benchmark
            correlation = aligned_data['portfolio'].corr(aligned_data['benchmark'])
            
            return {
                'success': True,
                'risk_metrics': {
                    'portfolio_volatility': round(portfolio_volatility, 2),
                    'annualized_return': round(portfolio_return, 2),
                    'sharpe_ratio': round(sharpe_ratio, 2),
                    'var_95_percent': round(var_95, 2),
                    'max_drawdown': round(max_drawdown, 2),
                    'beta': round(beta, 2),
                    'correlation_with_benchmark': round(correlation, 2)
                },
                'risk_assessment': self._assess_risk_level(portfolio_volatility, sharpe_ratio, max_drawdown),
                'period': period,
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro no cálculo de risco: {str(e)}'}
    
    def _suggest_rebalancing(self, positions: List[Dict], target_allocation: Dict[str, float], tolerance: float = 0.05) -> Dict[str, Any]:
        """Sugere rebalanceamento da carteira."""
        if not positions or not target_allocation:
            return {'success': False, 'error': 'Posições e alocação alvo são obrigatórias'}
        
        try:
            # Calcular alocação atual
            total_value = sum(pos['quantity'] * pos.get('current_price', pos['avg_cost']) for pos in positions)
            
            current_allocation = {}
            for pos in positions:
                symbol = pos['symbol']
                value = pos['quantity'] * pos.get('current_price', pos['avg_cost'])
                current_allocation[symbol] = (value / total_value) * 100
            
            # Comparar com alocação alvo
            rebalancing_suggestions = []
            
            for symbol, target_percent in target_allocation.items():
                current_percent = current_allocation.get(symbol, 0)
                difference = target_percent - current_percent
                
                if abs(difference) > tolerance * 100:  # Converter tolerância para porcentagem
                    target_value = (target_percent / 100) * total_value
                    current_value = (current_percent / 100) * total_value
                    adjustment_value = target_value - current_value
                    
                    action = "COMPRAR" if adjustment_value > 0 else "VENDER"
                    
                    rebalancing_suggestions.append({
                        'symbol': symbol,
                        'current_percent': round(current_percent, 2),
                        'target_percent': target_percent,
                        'difference_percent': round(difference, 2),
                        'action': action,
                        'adjustment_value': round(abs(adjustment_value), 2)
                    })
            
            # Calcular desvio total da alocação alvo
            total_deviation = sum(abs(target_allocation.get(symbol, 0) - current_allocation.get(symbol, 0)) 
                                for symbol in set(list(target_allocation.keys()) + list(current_allocation.keys())))
            
            needs_rebalancing = total_deviation > tolerance * 100 * len(target_allocation)
            
            return {
                'success': True,
                'needs_rebalancing': needs_rebalancing,
                'total_deviation': round(total_deviation, 2),
                'current_allocation': {k: round(v, 2) for k, v in current_allocation.items()},
                'target_allocation': target_allocation,
                'rebalancing_suggestions': rebalancing_suggestions,
                'total_portfolio_value': round(total_value, 2),
                'tolerance_percent': tolerance * 100,
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na sugestão de rebalanceamento: {str(e)}'}
    
    def _analyze_diversification(self, positions: List[Dict]) -> Dict[str, Any]:
        """Analisa a diversificação da carteira."""
        if not positions:
            return {'success': False, 'error': 'Posições da carteira são obrigatórias'}
        
        try:
            # Obter informações dos setores
            sector_allocation = {}
            total_value = 0
            
            for pos in positions:
                symbol = pos['symbol']
                if not symbol.endswith('.SA') and len(symbol) <= 6 and symbol.isalpha():
                    symbol = f"{symbol}.SA"
                
                ticker = yf.Ticker(symbol)
                info = ticker.info
                sector = info.get('sector', 'Unknown')
                
                value = pos['quantity'] * pos.get('current_price', pos['avg_cost'])
                total_value += value
                
                if sector not in sector_allocation:
                    sector_allocation[sector] = 0
                sector_allocation[sector] += value
            
            # Converter para porcentagens
            sector_percentages = {
                sector: (value / total_value) * 100 
                for sector, value in sector_allocation.items()
            }
            
            # Calcular índice de concentração (Herfindahl-Hirschman Index)
            hhi = sum((percentage / 100) ** 2 for percentage in sector_percentages.values())
            
            # Número efetivo de setores
            effective_sectors = 1 / hhi if hhi > 0 else 0
            
            # Avaliar diversificação
            diversification_score = self._calculate_diversification_score(sector_percentages, len(positions))
            
            # Identificar concentrações
            concentrated_sectors = [
                {'sector': sector, 'percentage': round(percentage, 2)}
                for sector, percentage in sector_percentages.items()
                if percentage > 30  # Mais de 30% em um setor
            ]
            
            return {
                'success': True,
                'sector_allocation': {k: round(v, 2) for k, v in sector_percentages.items()},
                'diversification_metrics': {
                    'herfindahl_index': round(hhi, 3),
                    'effective_sectors': round(effective_sectors, 2),
                    'diversification_score': diversification_score,
                    'total_sectors': len(sector_allocation),
                    'total_positions': len(positions)
                },
                'concentrated_sectors': concentrated_sectors,
                'diversification_assessment': self._assess_diversification(diversification_score, len(sector_allocation)),
                'recommendations': self._generate_diversification_recommendations(sector_percentages),
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na análise de diversificação: {str(e)}'}
    
    def _compare_benchmark(self, positions: List[Dict], period: str = '1y') -> Dict[str, Any]:
        """Compara performance da carteira com benchmark."""
        if not positions:
            return {'success': False, 'error': 'Posições da carteira são obrigatórias'}
        
        try:
            # Obter dados da carteira (simplificado - assume pesos iguais)
            symbols = []
            for pos in positions:
                symbol = pos['symbol']
                if not symbol.endswith('.SA') and len(symbol) <= 6 and symbol.isalpha():
                    symbol = f"{symbol}.SA"
                symbols.append(symbol)
            
            # Obter dados históricos
            portfolio_data = yf.download(symbols, period=period, progress=False)['Close']
            benchmark_data = yf.download(self.benchmark_symbol, period=period, progress=False)['Close']
            
            if portfolio_data.empty or benchmark_data.empty:
                return {'success': False, 'error': 'Dados históricos não encontrados'}
            
            # Calcular retornos da carteira (média simples)
            portfolio_returns = portfolio_data.pct_change().mean(axis=1).dropna()
            benchmark_returns = benchmark_data.pct_change().dropna()
            
            # Alinhar datas
            aligned_data = pd.concat([portfolio_returns, benchmark_returns], axis=1, join='inner')
            aligned_data.columns = ['portfolio', 'benchmark']
            
            # Calcular performance acumulada
            portfolio_cumulative = (1 + aligned_data['portfolio']).cumprod()
            benchmark_cumulative = (1 + aligned_data['benchmark']).cumprod()
            
            # Métricas de performance
            portfolio_total_return = (portfolio_cumulative.iloc[-1] - 1) * 100
            benchmark_total_return = (benchmark_cumulative.iloc[-1] - 1) * 100
            
            excess_return = portfolio_total_return - benchmark_total_return
            
            # Tracking error
            tracking_error = (aligned_data['portfolio'] - aligned_data['benchmark']).std() * np.sqrt(252) * 100
            
            # Information ratio
            information_ratio = (excess_return / tracking_error) if tracking_error > 0 else 0
            
            # Beta e Alpha
            beta = np.cov(aligned_data['portfolio'], aligned_data['benchmark'])[0, 1] / np.var(aligned_data['benchmark'])
            alpha = (aligned_data['portfolio'].mean() - self.risk_free_rate/252) - beta * (aligned_data['benchmark'].mean() - self.risk_free_rate/252)
            alpha_annualized = alpha * 252 * 100
            
            return {
                'success': True,
                'performance_comparison': {
                    'portfolio_return': round(portfolio_total_return, 2),
                    'benchmark_return': round(benchmark_total_return, 2),
                    'excess_return': round(excess_return, 2),
                    'tracking_error': round(tracking_error, 2),
                    'information_ratio': round(information_ratio, 2),
                    'beta': round(beta, 2),
                    'alpha_annualized': round(alpha_annualized, 2)
                },
                'benchmark_symbol': self.benchmark_symbol,
                'outperformed_benchmark': excess_return > 0,
                'period': period,
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na comparação com benchmark: {str(e)}'}
    
    def _correlation_analysis(self, positions: List[Dict], period: str = '1y') -> Dict[str, Any]:
        """Analisa correlação entre ativos da carteira."""
        if not positions or len(positions) < 2:
            return {'success': False, 'error': 'Pelo menos 2 posições são necessárias para análise de correlação'}
        
        try:
            symbols = []
            for pos in positions:
                symbol = pos['symbol']
                if not symbol.endswith('.SA') and len(symbol) <= 6 and symbol.isalpha():
                    symbol = f"{symbol}.SA"
                symbols.append(symbol)
            
            # Obter dados históricos
            data = yf.download(symbols, period=period, progress=False)['Close']
            
            if data.empty:
                return {'success': False, 'error': 'Dados históricos não encontrados'}
            
            # Calcular retornos
            returns = data.pct_change().dropna()
            
            # Matriz de correlação
            correlation_matrix = returns.corr()
            
            # Converter para formato serializável
            correlation_dict = {}
            for i, symbol1 in enumerate(symbols):
                correlation_dict[symbol1] = {}
                for j, symbol2 in enumerate(symbols):
                    correlation_dict[symbol1][symbol2] = round(correlation_matrix.iloc[i, j], 3)
            
            # Identificar pares com alta correlação
            high_correlation_pairs = []
            for i, symbol1 in enumerate(symbols):
                for j, symbol2 in enumerate(symbols[i+1:], i+1):
                    corr = correlation_matrix.iloc[i, j]
                    if abs(corr) > 0.7:  # Alta correlação
                        high_correlation_pairs.append({
                            'asset1': symbol1,
                            'asset2': symbol2,
                            'correlation': round(corr, 3),
                            'type': 'Positiva' if corr > 0 else 'Negativa'
                        })
            
            # Correlação média da carteira
            avg_correlation = correlation_matrix.values[np.triu_indices_from(correlation_matrix.values, k=1)].mean()
            
            return {
                'success': True,
                'correlation_matrix': correlation_dict,
                'high_correlation_pairs': high_correlation_pairs,
                'average_correlation': round(avg_correlation, 3),
                'correlation_assessment': self._assess_correlation_level(avg_correlation),
                'period': period,
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na análise de correlação: {str(e)}'}
    
    def _performance_attribution(self, positions: List[Dict], period: str = '1y') -> Dict[str, Any]:
        """Analisa contribuição de cada ativo para a performance da carteira."""
        if not positions:
            return {'success': False, 'error': 'Posições da carteira são obrigatórias'}
        
        try:
            total_value = sum(pos['quantity'] * pos.get('current_price', pos['avg_cost']) for pos in positions)
            
            attribution_analysis = []
            
            for pos in positions:
                symbol = pos['symbol']
                if not symbol.endswith('.SA') and len(symbol) <= 6 and symbol.isalpha():
                    symbol = f"{symbol}.SA"
                
                # Obter dados históricos
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period=period)
                
                if hist.empty:
                    continue
                
                # Calcular retorno do ativo
                start_price = hist['Close'].iloc[0]
                end_price = hist['Close'].iloc[-1]
                asset_return = ((end_price - start_price) / start_price) * 100
                
                # Peso do ativo na carteira
                asset_value = pos['quantity'] * pos.get('current_price', pos['avg_cost'])
                weight = (asset_value / total_value) * 100
                
                # Contribuição para o retorno da carteira
                contribution = (weight / 100) * asset_return
                
                attribution_analysis.append({
                    'symbol': symbol,
                    'weight_percent': round(weight, 2),
                    'asset_return': round(asset_return, 2),
                    'contribution_to_portfolio': round(contribution, 2),
                    'market_value': round(asset_value, 2)
                })
            
            # Ordenar por contribuição
            attribution_analysis.sort(key=lambda x: x['contribution_to_portfolio'], reverse=True)
            
            # Calcular retorno total da carteira
            total_portfolio_return = sum(item['contribution_to_portfolio'] for item in attribution_analysis)
            
            # Top e bottom contributors
            top_contributor = attribution_analysis[0] if attribution_analysis else None
            bottom_contributor = attribution_analysis[-1] if attribution_analysis else None
            
            return {
                'success': True,
                'portfolio_return': round(total_portfolio_return, 2),
                'attribution_analysis': attribution_analysis,
                'top_contributor': top_contributor,
                'bottom_contributor': bottom_contributor,
                'period': period,
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na análise de atribuição: {str(e)}'}
    
    def _optimize_portfolio(self, symbols: List[str], risk_tolerance: str = 'moderate') -> Dict[str, Any]:
        """Otimiza carteira usando teoria moderna de portfólio (simplificada)."""
        if not symbols or len(symbols) < 2:
            return {'success': False, 'error': 'Pelo menos 2 símbolos são necessários para otimização'}
        
        try:
            # Ajustar símbolos
            adjusted_symbols = []
            for symbol in symbols:
                if not symbol.endswith('.SA') and len(symbol) <= 6 and symbol.isalpha():
                    symbol = f"{symbol}.SA"
                adjusted_symbols.append(symbol)
            
            # Obter dados históricos
            data = yf.download(adjusted_symbols, period='2y', progress=False)['Close']
            
            if data.empty:
                return {'success': False, 'error': 'Dados históricos não encontrados'}
            
            # Calcular retornos
            returns = data.pct_change().dropna()
            
            # Calcular retornos esperados e matriz de covariância
            expected_returns = returns.mean() * 252  # Anualizado
            cov_matrix = returns.cov() * 252  # Anualizada
            
            # Otimização simples baseada no perfil de risco
            risk_profiles = {
                'conservative': {'target_return': 0.08, 'max_volatility': 0.15},
                'moderate': {'target_return': 0.12, 'max_volatility': 0.20},
                'aggressive': {'target_return': 0.18, 'max_volatility': 0.30}
            }
            
            profile = risk_profiles.get(risk_tolerance, risk_profiles['moderate'])
            
            # Alocação simples baseada no Sharpe ratio
            sharpe_ratios = (expected_returns - self.risk_free_rate) / np.sqrt(np.diag(cov_matrix))
            
            # Normalizar para criar pesos
            positive_sharpe = np.maximum(sharpe_ratios, 0)
            if positive_sharpe.sum() > 0:
                weights = positive_sharpe / positive_sharpe.sum()
            else:
                weights = np.ones(len(adjusted_symbols)) / len(adjusted_symbols)
            
            # Calcular métricas da carteira otimizada
            portfolio_return = np.sum(weights * expected_returns)
            portfolio_volatility = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
            portfolio_sharpe = (portfolio_return - self.risk_free_rate) / portfolio_volatility
            
            # Criar recomendação de alocação
            allocation_recommendation = []
            for i, symbol in enumerate(adjusted_symbols):
                allocation_recommendation.append({
                    'symbol': symbol,
                    'recommended_weight': round(weights[i] * 100, 2),
                    'expected_return': round(expected_returns[i] * 100, 2),
                    'volatility': round(np.sqrt(cov_matrix.iloc[i, i]) * 100, 2),
                    'sharpe_ratio': round(sharpe_ratios[i], 2)
                })
            
            return {
                'success': True,
                'risk_tolerance': risk_tolerance,
                'optimized_portfolio': {
                    'expected_return': round(portfolio_return * 100, 2),
                    'volatility': round(portfolio_volatility * 100, 2),
                    'sharpe_ratio': round(portfolio_sharpe, 2)
                },
                'allocation_recommendation': allocation_recommendation,
                'optimization_method': 'Sharpe Ratio Maximization (Simplified)',
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na otimização da carteira: {str(e)}'}
    
    def _assess_risk_level(self, volatility: float, sharpe_ratio: float, max_drawdown: float) -> str:
        """Avalia o nível de risco da carteira."""
        risk_score = 0
        
        # Volatilidade
        if volatility > 25:
            risk_score += 3
        elif volatility > 15:
            risk_score += 2
        else:
            risk_score += 1
        
        # Sharpe ratio
        if sharpe_ratio < 0.5:
            risk_score += 2
        elif sharpe_ratio < 1.0:
            risk_score += 1
        
        # Max drawdown
        if abs(max_drawdown) > 20:
            risk_score += 2
        elif abs(max_drawdown) > 10:
            risk_score += 1
        
        if risk_score >= 6:
            return "Alto Risco"
        elif risk_score >= 4:
            return "Risco Moderado"
        else:
            return "Baixo Risco"
    
    def _calculate_diversification_score(self, sector_percentages: Dict[str, float], num_positions: int) -> str:
        """Calcula score de diversificação."""
        # Penalizar concentração em poucos setores
        max_sector_weight = max(sector_percentages.values()) if sector_percentages else 100
        num_sectors = len(sector_percentages)
        
        score = 0
        
        # Número de setores
        if num_sectors >= 5:
            score += 3
        elif num_sectors >= 3:
            score += 2
        else:
            score += 1
        
        # Concentração máxima
        if max_sector_weight < 30:
            score += 3
        elif max_sector_weight < 50:
            score += 2
        else:
            score += 1
        
        # Número de posições
        if num_positions >= 10:
            score += 2
        elif num_positions >= 5:
            score += 1
        
        if score >= 7:
            return "Bem Diversificada"
        elif score >= 5:
            return "Moderadamente Diversificada"
        else:
            return "Pouco Diversificada"
    
    def _assess_diversification(self, score: str, num_sectors: int) -> str:
        """Avalia o nível de diversificação."""
        return f"{score} - {num_sectors} setores representados"
    
    def _generate_diversification_recommendations(self, sector_percentages: Dict[str, float]) -> List[str]:
        """Gera recomendações para melhorar diversificação."""
        recommendations = []
        
        max_sector = max(sector_percentages.items(), key=lambda x: x[1])
        
        if max_sector[1] > 40:
            recommendations.append(f"Reduzir exposição ao setor {max_sector[0]} (atual: {max_sector[1]:.1f}%)")
        
        if len(sector_percentages) < 4:
            recommendations.append("Considerar adicionar ativos de outros setores")
        
        missing_sectors = ['Technology', 'Healthcare', 'Financial Services', 'Consumer Goods', 'Energy']
        current_sectors = list(sector_percentages.keys())
        
        for sector in missing_sectors:
            if sector not in current_sectors:
                recommendations.append(f"Considerar exposição ao setor {sector}")
                break  # Sugerir apenas um setor por vez
        
        return recommendations
    
    def _assess_correlation_level(self, avg_correlation: float) -> str:
        """Avalia o nível de correlação da carteira."""
        if avg_correlation > 0.7:
            return "Alta correlação - baixa diversificação"
        elif avg_correlation > 0.4:
            return "Correlação moderada"
        else:
            return "Baixa correlação - boa diversificação"
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        """Retorna o schema de parâmetros da ferramenta."""
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "analyze_portfolio", "calculate_risk", "suggest_rebalancing",
                        "analyze_diversification", "compare_benchmark", "correlation_analysis",
                        "performance_attribution", "optimize_portfolio"
                    ],
                    "description": "Tipo de análise a ser realizada"
                },
                "positions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "symbol": {"type": "string"},
                            "quantity": {"type": "number"},
                            "avg_cost": {"type": "number"},
                            "current_price": {"type": "number"}
                        },
                        "required": ["symbol", "quantity", "avg_cost"]
                    },
                    "description": "Lista de posições na carteira"
                },
                "target_allocation": {
                    "type": "object",
                    "description": "Alocação alvo por ativo (símbolo: porcentagem)"
                },
                "tolerance": {
                    "type": "number",
                    "description": "Tolerância para rebalanceamento (decimal, ex: 0.05 = 5%)"
                },
                "period": {
                    "type": "string",
                    "enum": ["1mo", "3mo", "6mo", "1y", "2y", "5y"],
                    "description": "Período de análise"
                },
                "symbols": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Lista de símbolos para otimização"
                },
                "risk_tolerance": {
                    "type": "string",
                    "enum": ["conservative", "moderate", "aggressive"],
                    "description": "Perfil de risco para otimização"
                }
            },
            "required": ["action"]
        }
