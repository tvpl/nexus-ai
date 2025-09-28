"""
Ferramenta de Coaching Financeiro para AIgents.

Esta ferramenta fornece orientações personalizadas de educação financeira,
planejamento financeiro e estratégias de investimento baseadas no perfil
e objetivos do usuário.
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
from dataclasses import dataclass

from aigents.tools.base_tool import BaseTool

logger = logging.getLogger(__name__)


@dataclass
class FinancialProfile:
    """Perfil financeiro do usuário."""
    age: int
    monthly_income: float
    monthly_expenses: float
    current_savings: float
    debt_amount: float
    risk_tolerance: str  # conservative, moderate, aggressive
    investment_experience: str  # beginner, intermediate, advanced
    financial_goals: List[str]
    time_horizon: int  # anos


class FinancialCoach(BaseTool):
    """
    Ferramenta de coaching financeiro personalizado.
    
    Funcionalidades:
    - Análise de perfil financeiro
    - Planejamento de orçamento
    - Estratégias de investimento
    - Educação financeira
    - Simulações de cenários
    - Metas financeiras
    - Planejamento de aposentadoria
    """
    
    def __init__(self, **config):
        super().__init__(**config)
        self.name = "financial_coach"
        self.description = "Coaching financeiro personalizado e educação financeira"
        
        # Configurações
        self.inflation_rate = config.get('inflation_rate', 0.045)  # 4.5% ao ano
        self.selic_rate = config.get('selic_rate', 0.1075)  # 10.75% ao ano
        
    def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        """
        Executa coaching financeiro.
        
        Args:
            action (str): Tipo de coaching
            **kwargs: Parâmetros específicos da ação
            
        Returns:
            Dict: Resultado do coaching
        """
        try:
            if action == "analyze_profile":
                return self._analyze_profile(kwargs.get('profile', {}))
            
            elif action == "create_budget":
                return self._create_budget(kwargs.get('income'), kwargs.get('expenses', {}))
            
            elif action == "investment_strategy":
                return self._investment_strategy(kwargs.get('profile', {}))
            
            elif action == "retirement_planning":
                return self._retirement_planning(kwargs.get('profile', {}))
            
            elif action == "debt_management":
                return self._debt_management(kwargs.get('debts', []))
            
            elif action == "emergency_fund":
                return self._emergency_fund_planning(kwargs.get('monthly_expenses'), kwargs.get('current_savings'))
            
            elif action == "goal_planning":
                return self._goal_planning(kwargs.get('goal', {}))
            
            elif action == "financial_education":
                return self._financial_education(kwargs.get('topic'))
            
            elif action == "scenario_simulation":
                return self._scenario_simulation(kwargs.get('scenario', {}))
            
            else:
                return {
                    'success': False,
                    'error': f'Ação não reconhecida: {action}',
                    'available_actions': [
                        'analyze_profile', 'create_budget', 'investment_strategy',
                        'retirement_planning', 'debt_management', 'emergency_fund',
                        'goal_planning', 'financial_education', 'scenario_simulation'
                    ]
                }
                
        except Exception as e:
            logger.error(f"Erro no coaching financeiro: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _analyze_profile(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analisa o perfil financeiro do usuário."""
        if not profile_data:
            return {'success': False, 'error': 'Dados do perfil são obrigatórios'}
        
        try:
            # Criar perfil
            profile = FinancialProfile(
                age=profile_data.get('age', 30),
                monthly_income=profile_data.get('monthly_income', 0),
                monthly_expenses=profile_data.get('monthly_expenses', 0),
                current_savings=profile_data.get('current_savings', 0),
                debt_amount=profile_data.get('debt_amount', 0),
                risk_tolerance=profile_data.get('risk_tolerance', 'moderate'),
                investment_experience=profile_data.get('investment_experience', 'beginner'),
                financial_goals=profile_data.get('financial_goals', []),
                time_horizon=profile_data.get('time_horizon', 10)
            )
            
            # Calcular métricas
            monthly_surplus = profile.monthly_income - profile.monthly_expenses
            savings_rate = (monthly_surplus / profile.monthly_income) * 100 if profile.monthly_income > 0 else 0
            debt_to_income = (profile.debt_amount / (profile.monthly_income * 12)) * 100 if profile.monthly_income > 0 else 0
            
            # Avaliar situação financeira
            financial_health = self._assess_financial_health(profile, savings_rate, debt_to_income)
            
            # Gerar recomendações
            recommendations = self._generate_profile_recommendations(profile, savings_rate, debt_to_income)
            
            return {
                'success': True,
                'profile_analysis': {
                    'monthly_surplus': round(monthly_surplus, 2),
                    'savings_rate': round(savings_rate, 2),
                    'debt_to_income_ratio': round(debt_to_income, 2),
                    'financial_health_score': financial_health['score'],
                    'financial_health_level': financial_health['level']
                },
                'strengths': financial_health['strengths'],
                'areas_for_improvement': financial_health['weaknesses'],
                'recommendations': recommendations,
                'next_steps': self._generate_next_steps(profile, savings_rate, debt_to_income),
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na análise do perfil: {str(e)}'}
    
    def _create_budget(self, income: float, expenses: Dict[str, float]) -> Dict[str, Any]:
        """Cria um orçamento personalizado."""
        if not income or not expenses:
            return {'success': False, 'error': 'Renda e gastos são obrigatórios'}
        
        try:
            total_expenses = sum(expenses.values())
            surplus = income - total_expenses
            
            # Regra 50/30/20
            recommended_budget = {
                'necessidades': income * 0.50,
                'desejos': income * 0.30,
                'poupanca_investimentos': income * 0.20
            }
            
            # Categorizar gastos atuais
            essential_categories = ['moradia', 'alimentacao', 'transporte', 'saude', 'educacao']
            current_essentials = sum(expenses.get(cat, 0) for cat in essential_categories)
            current_non_essentials = total_expenses - current_essentials
            
            # Análise do orçamento
            budget_analysis = {
                'renda_total': round(income, 2),
                'gastos_totais': round(total_expenses, 2),
                'sobra_atual': round(surplus, 2),
                'taxa_poupanca_atual': round((surplus / income) * 100, 2) if income > 0 else 0,
                'gastos_essenciais': round(current_essentials, 2),
                'gastos_nao_essenciais': round(current_non_essentials, 2)
            }
            
            # Comparar com regra 50/30/20
            budget_comparison = {
                'necessidades': {
                    'atual': round(current_essentials, 2),
                    'recomendado': round(recommended_budget['necessidades'], 2),
                    'diferenca': round(recommended_budget['necessidades'] - current_essentials, 2)
                },
                'desejos': {
                    'atual': round(current_non_essentials, 2),
                    'recomendado': round(recommended_budget['desejos'], 2),
                    'diferenca': round(recommended_budget['desejos'] - current_non_essentials, 2)
                },
                'poupanca': {
                    'atual': round(surplus, 2),
                    'recomendado': round(recommended_budget['poupanca_investimentos'], 2),
                    'diferenca': round(recommended_budget['poupanca_investimentos'] - surplus, 2)
                }
            }
            
            # Sugestões de otimização
            optimization_suggestions = self._generate_budget_suggestions(expenses, income, surplus)
            
            return {
                'success': True,
                'budget_analysis': budget_analysis,
                'recommended_allocation': {k: round(v, 2) for k, v in recommended_budget.items()},
                'comparison_50_30_20': budget_comparison,
                'optimization_suggestions': optimization_suggestions,
                'budget_health': self._assess_budget_health(surplus, income),
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na criação do orçamento: {str(e)}'}
    
    def _investment_strategy(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sugere estratégia de investimento personalizada."""
        if not profile_data:
            return {'success': False, 'error': 'Perfil do investidor é obrigatório'}
        
        try:
            age = profile_data.get('age', 30)
            risk_tolerance = profile_data.get('risk_tolerance', 'moderate')
            investment_experience = profile_data.get('investment_experience', 'beginner')
            time_horizon = profile_data.get('time_horizon', 10)
            monthly_investment = profile_data.get('monthly_investment', 1000)
            
            # Alocação baseada no perfil
            allocation = self._calculate_asset_allocation(age, risk_tolerance, time_horizon)
            
            # Produtos recomendados por categoria
            product_recommendations = {
                'renda_fixa': self._recommend_fixed_income(risk_tolerance, investment_experience),
                'renda_variavel': self._recommend_variable_income(risk_tolerance, investment_experience),
                'fundos_imobiliarios': self._recommend_reits(risk_tolerance),
                'internacional': self._recommend_international(risk_tolerance, investment_experience)
            }
            
            # Simulação de crescimento
            growth_simulation = self._simulate_investment_growth(monthly_investment, time_horizon, allocation)
            
            # Estratégia por fase da vida
            life_stage_strategy = self._get_life_stage_strategy(age, time_horizon)
            
            return {
                'success': True,
                'investor_profile': {
                    'age': age,
                    'risk_tolerance': risk_tolerance,
                    'experience_level': investment_experience,
                    'time_horizon_years': time_horizon
                },
                'recommended_allocation': allocation,
                'product_recommendations': product_recommendations,
                'investment_strategy': life_stage_strategy,
                'growth_simulation': growth_simulation,
                'key_principles': self._get_investment_principles(risk_tolerance),
                'monthly_investment_plan': self._create_monthly_plan(monthly_investment, allocation),
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na estratégia de investimento: {str(e)}'}
    
    def _retirement_planning(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Planeja aposentadoria baseada no perfil."""
        if not profile_data:
            return {'success': False, 'error': 'Perfil é obrigatório para planejamento de aposentadoria'}
        
        try:
            current_age = profile_data.get('age', 30)
            retirement_age = profile_data.get('retirement_age', 65)
            current_income = profile_data.get('monthly_income', 5000)
            current_savings = profile_data.get('current_savings', 0)
            desired_income_replacement = profile_data.get('income_replacement', 0.8)  # 80% da renda atual
            
            years_to_retirement = retirement_age - current_age
            
            if years_to_retirement <= 0:
                return {'success': False, 'error': 'Idade de aposentadoria deve ser maior que idade atual'}
            
            # Calcular necessidade de renda na aposentadoria
            desired_monthly_income = current_income * desired_income_replacement
            
            # Ajustar pela inflação
            future_monthly_need = desired_monthly_income * ((1 + self.inflation_rate) ** years_to_retirement)
            
            # Calcular patrimônio necessário (regra dos 4%)
            required_portfolio = future_monthly_need * 12 / 0.04
            
            # Valor presente do patrimônio atual
            current_savings_future_value = current_savings * ((1 + 0.08) ** years_to_retirement)  # 8% ao ano
            
            # Déficit a ser coberto
            deficit = required_portfolio - current_savings_future_value
            
            # Contribuição mensal necessária
            if deficit > 0:
                # PMT calculation para anuidade
                monthly_rate = 0.08 / 12  # 8% ao ano / 12 meses
                months = years_to_retirement * 12
                monthly_contribution_needed = deficit * monthly_rate / ((1 + monthly_rate) ** months - 1)
            else:
                monthly_contribution_needed = 0
            
            # Cenários de contribuição
            contribution_scenarios = self._calculate_contribution_scenarios(
                current_savings, years_to_retirement, required_portfolio
            )
            
            # Estratégia por faixa etária
            retirement_strategy = self._get_retirement_strategy(current_age, years_to_retirement)
            
            return {
                'success': True,
                'retirement_analysis': {
                    'current_age': current_age,
                    'retirement_age': retirement_age,
                    'years_to_retirement': years_to_retirement,
                    'current_monthly_income': round(current_income, 2),
                    'desired_monthly_income': round(desired_monthly_income, 2),
                    'future_monthly_need': round(future_monthly_need, 2),
                    'required_portfolio': round(required_portfolio, 2),
                    'current_savings': round(current_savings, 2),
                    'current_savings_future_value': round(current_savings_future_value, 2),
                    'deficit_to_cover': round(max(deficit, 0), 2),
                    'monthly_contribution_needed': round(monthly_contribution_needed, 2)
                },
                'contribution_scenarios': contribution_scenarios,
                'retirement_strategy': retirement_strategy,
                'recommendations': self._generate_retirement_recommendations(
                    current_age, years_to_retirement, monthly_contribution_needed, current_income
                ),
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro no planejamento de aposentadoria: {str(e)}'}
    
    def _debt_management(self, debts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Estratégia de gestão de dívidas."""
        if not debts:
            return {'success': False, 'error': 'Lista de dívidas é obrigatória'}
        
        try:
            total_debt = sum(debt.get('balance', 0) for debt in debts)
            total_minimum_payment = sum(debt.get('minimum_payment', 0) for debt in debts)
            
            # Ordenar dívidas por taxa de juros (método avalanche)
            debts_by_interest = sorted(debts, key=lambda x: x.get('interest_rate', 0), reverse=True)
            
            # Ordenar dívidas por saldo (método bola de neve)
            debts_by_balance = sorted(debts, key=lambda x: x.get('balance', 0))
            
            # Calcular tempo para quitar cada dívida
            debt_analysis = []
            for debt in debts:
                balance = debt.get('balance', 0)
                interest_rate = debt.get('interest_rate', 0) / 100 / 12  # Taxa mensal
                minimum_payment = debt.get('minimum_payment', 0)
                
                if minimum_payment > 0 and interest_rate > 0:
                    # Calcular meses para quitar
                    if minimum_payment > balance * interest_rate:
                        months_to_payoff = -np.log(1 - (balance * interest_rate) / minimum_payment) / np.log(1 + interest_rate)
                        total_interest = (minimum_payment * months_to_payoff) - balance
                    else:
                        months_to_payoff = float('inf')
                        total_interest = float('inf')
                else:
                    months_to_payoff = balance / minimum_payment if minimum_payment > 0 else float('inf')
                    total_interest = 0
                
                debt_analysis.append({
                    'name': debt.get('name', 'Dívida'),
                    'balance': round(balance, 2),
                    'interest_rate': debt.get('interest_rate', 0),
                    'minimum_payment': round(minimum_payment, 2),
                    'months_to_payoff': round(months_to_payoff, 1) if months_to_payoff != float('inf') else 'Infinito',
                    'total_interest': round(total_interest, 2) if total_interest != float('inf') else 'Infinito',
                    'priority_avalanche': debts_by_interest.index(debt) + 1,
                    'priority_snowball': debts_by_balance.index(debt) + 1
                })
            
            # Estratégias de pagamento
            strategies = {
                'avalanche': {
                    'description': 'Pagar primeiro as dívidas com maior taxa de juros',
                    'order': [debt['name'] for debt in debts_by_interest],
                    'total_interest_saved': 'Máxima economia de juros'
                },
                'snowball': {
                    'description': 'Pagar primeiro as dívidas com menor saldo',
                    'order': [debt['name'] for debt in debts_by_balance],
                    'psychological_benefit': 'Motivação por vitórias rápidas'
                }
            }
            
            # Recomendações gerais
            recommendations = self._generate_debt_recommendations(debts, total_debt, total_minimum_payment)
            
            return {
                'success': True,
                'debt_summary': {
                    'total_debt': round(total_debt, 2),
                    'total_minimum_payment': round(total_minimum_payment, 2),
                    'number_of_debts': len(debts),
                    'highest_interest_rate': max(debt.get('interest_rate', 0) for debt in debts)
                },
                'debt_analysis': debt_analysis,
                'payment_strategies': strategies,
                'recommendations': recommendations,
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na gestão de dívidas: {str(e)}'}
    
    def _emergency_fund_planning(self, monthly_expenses: float, current_savings: float) -> Dict[str, Any]:
        """Planeja reserva de emergência."""
        if not monthly_expenses:
            return {'success': False, 'error': 'Gastos mensais são obrigatórios'}
        
        try:
            # Recomendações padrão: 3-6 meses de gastos
            emergency_fund_targets = {
                'conservative': monthly_expenses * 6,
                'moderate': monthly_expenses * 4,
                'minimum': monthly_expenses * 3
            }
            
            current_coverage = current_savings / monthly_expenses if monthly_expenses > 0 else 0
            
            # Calcular déficit para cada cenário
            deficits = {
                level: max(0, target - current_savings)
                for level, target in emergency_fund_targets.items()
            }
            
            # Sugerir cronograma de formação
            monthly_savings_scenarios = {}
            for level, deficit in deficits.items():
                if deficit > 0:
                    # Cenários de tempo para formar a reserva
                    monthly_savings_scenarios[level] = {
                        '6_months': round(deficit / 6, 2),
                        '12_months': round(deficit / 12, 2),
                        '18_months': round(deficit / 18, 2),
                        '24_months': round(deficit / 24, 2)
                    }
                else:
                    monthly_savings_scenarios[level] = {'status': 'Meta já atingida'}
            
            # Onde investir a reserva
            investment_options = self._recommend_emergency_fund_investments()
            
            # Status atual
            if current_coverage >= 6:
                status = "Excelente - Reserva completa"
            elif current_coverage >= 3:
                status = "Boa - Reserva adequada"
            elif current_coverage >= 1:
                status = "Insuficiente - Precisa aumentar"
            else:
                status = "Crítico - Sem reserva de emergência"
            
            return {
                'success': True,
                'current_situation': {
                    'current_savings': round(current_savings, 2),
                    'monthly_expenses': round(monthly_expenses, 2),
                    'current_coverage_months': round(current_coverage, 1),
                    'status': status
                },
                'emergency_fund_targets': {k: round(v, 2) for k, v in emergency_fund_targets.items()},
                'deficits_to_cover': {k: round(v, 2) for k, v in deficits.items()},
                'monthly_savings_plans': monthly_savings_scenarios,
                'investment_recommendations': investment_options,
                'tips': self._get_emergency_fund_tips(),
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro no planejamento de reserva de emergência: {str(e)}'}
    
    def _goal_planning(self, goal: Dict[str, Any]) -> Dict[str, Any]:
        """Planeja uma meta financeira específica."""
        if not goal:
            return {'success': False, 'error': 'Meta financeira é obrigatória'}
        
        try:
            goal_name = goal.get('name', 'Meta Financeira')
            target_amount = goal.get('target_amount', 0)
            time_horizon = goal.get('time_horizon_months', 12)
            current_amount = goal.get('current_amount', 0)
            risk_tolerance = goal.get('risk_tolerance', 'moderate')
            
            if target_amount <= 0:
                return {'success': False, 'error': 'Valor da meta deve ser maior que zero'}
            
            # Calcular necessidade
            amount_needed = target_amount - current_amount
            monthly_savings_needed = amount_needed / time_horizon if time_horizon > 0 else 0
            
            # Estratégia de investimento baseada no prazo
            investment_strategy = self._get_goal_investment_strategy(time_horizon, risk_tolerance)
            
            # Simulação com diferentes taxas de retorno
            return_scenarios = {
                'conservative': 0.06,  # 6% ao ano
                'moderate': 0.08,      # 8% ao ano
                'aggressive': 0.12     # 12% ao ano
            }
            
            simulations = {}
            for scenario, annual_return in return_scenarios.items():
                monthly_return = annual_return / 12
                
                if monthly_return > 0:
                    # Calcular PMT necessário para atingir a meta
                    future_value_current = current_amount * ((1 + monthly_return) ** time_horizon)
                    remaining_needed = target_amount - future_value_current
                    
                    if remaining_needed > 0:
                        pmt_needed = remaining_needed * monthly_return / ((1 + monthly_return) ** time_horizon - 1)
                    else:
                        pmt_needed = 0
                else:
                    pmt_needed = monthly_savings_needed
                
                simulations[scenario] = {
                    'monthly_investment_needed': round(pmt_needed, 2),
                    'total_invested': round(pmt_needed * time_horizon + current_amount, 2),
                    'expected_return': round(annual_return * 100, 1)
                }
            
            # Cronograma de acompanhamento
            milestones = self._create_goal_milestones(target_amount, time_horizon)
            
            return {
                'success': True,
                'goal_details': {
                    'name': goal_name,
                    'target_amount': round(target_amount, 2),
                    'current_amount': round(current_amount, 2),
                    'amount_needed': round(amount_needed, 2),
                    'time_horizon_months': time_horizon,
                    'monthly_savings_needed': round(monthly_savings_needed, 2)
                },
                'investment_strategy': investment_strategy,
                'return_scenarios': simulations,
                'recommended_scenario': self._recommend_scenario(risk_tolerance, time_horizon),
                'milestones': milestones,
                'tips': self._get_goal_achievement_tips(time_horizon),
                'analysis_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro no planejamento de meta: {str(e)}'}
    
    def _financial_education(self, topic: str) -> Dict[str, Any]:
        """Fornece educação financeira sobre tópicos específicos."""
        education_content = {
            'juros_compostos': {
                'title': 'Juros Compostos - O Poder do Tempo',
                'explanation': 'Juros compostos são juros calculados sobre o capital inicial mais os juros acumulados. É considerado a oitava maravilha do mundo.',
                'example': 'R$ 1.000 investidos a 10% ao ano por 10 anos = R$ 2.594',
                'formula': 'M = C × (1 + i)^t',
                'tips': [
                    'Comece a investir o quanto antes',
                    'Seja consistente com aportes mensais',
                    'Reinvista os rendimentos',
                    'Tenha paciência - o tempo é seu aliado'
                ]
            },
            'diversificacao': {
                'title': 'Diversificação - Não Coloque Todos os Ovos na Mesma Cesta',
                'explanation': 'Diversificação é a estratégia de distribuir investimentos entre diferentes ativos para reduzir riscos.',
                'example': '60% renda fixa, 30% ações, 10% fundos imobiliários',
                'benefits': [
                    'Reduz o risco da carteira',
                    'Melhora a relação risco-retorno',
                    'Protege contra volatilidade de um setor'
                ],
                'tips': [
                    'Diversifique entre classes de ativos',
                    'Considere diversificação geográfica',
                    'Rebalanceie periodicamente',
                    'Não exagere na diversificação'
                ]
            },
            'inflacao': {
                'title': 'Inflação - O Inimigo Silencioso do Seu Dinheiro',
                'explanation': 'Inflação é o aumento geral dos preços, que reduz o poder de compra do dinheiro ao longo do tempo.',
                'example': 'Com inflação de 4% ao ano, R$ 100 hoje valerão R$ 96 no próximo ano',
                'protection_strategies': [
                    'Investir em ativos que superam a inflação',
                    'Considerar títulos indexados ao IPCA',
                    'Investir em ações de empresas sólidas',
                    'Diversificar internacionalmente'
                ],
                'tips': [
                    'Nunca deixe dinheiro parado na conta corrente',
                    'Poupança não protege da inflação',
                    'Considere investimentos em dólar',
                    'Monitore a inflação regularmente'
                ]
            },
            'renda_fixa': {
                'title': 'Renda Fixa - Segurança e Previsibilidade',
                'explanation': 'Investimentos de renda fixa oferecem rentabilidade conhecida ou previsível.',
                'types': [
                    'Tesouro Direto - Títulos do governo',
                    'CDB - Certificado de Depósito Bancário',
                    'LCI/LCA - Isentos de IR',
                    'Debêntures - Títulos de empresas'
                ],
                'tips': [
                    'Compare as taxas oferecidas',
                    'Considere o prazo de vencimento',
                    'Verifique a garantia do FGC',
                    'Diversifique entre diferentes emissores'
                ]
            },
            'renda_variavel': {
                'title': 'Renda Variável - Potencial de Crescimento',
                'explanation': 'Investimentos com rentabilidade variável, oferecendo maior potencial de retorno e risco.',
                'types': [
                    'Ações - Participação em empresas',
                    'Fundos de Ações - Gestão profissional',
                    'ETFs - Fundos de índice',
                    'FIIs - Fundos Imobiliários'
                ],
                'tips': [
                    'Estude as empresas antes de investir',
                    'Invista apenas o que pode perder',
                    'Tenha horizonte de longo prazo',
                    'Não se deixe levar pela emoção'
                ]
            }
        }
        
        content = education_content.get(topic.lower())
        
        if not content:
            available_topics = list(education_content.keys())
            return {
                'success': False,
                'error': f'Tópico não encontrado: {topic}',
                'available_topics': available_topics
            }
        
        return {
            'success': True,
            'topic': topic,
            'content': content,
            'related_topics': [t for t in education_content.keys() if t != topic.lower()],
            'analysis_date': datetime.now().isoformat()
        }
    
    def _scenario_simulation(self, scenario: Dict[str, Any]) -> Dict[str, Any]:
        """Simula cenários financeiros."""
        if not scenario:
            return {'success': False, 'error': 'Cenário é obrigatório'}
        
        try:
            scenario_type = scenario.get('type', 'investment_growth')
            
            if scenario_type == 'investment_growth':
                return self._simulate_investment_growth_scenario(scenario)
            elif scenario_type == 'retirement_impact':
                return self._simulate_retirement_impact(scenario)
            elif scenario_type == 'debt_payoff':
                return self._simulate_debt_payoff(scenario)
            elif scenario_type == 'emergency_impact':
                return self._simulate_emergency_impact(scenario)
            else:
                return {
                    'success': False,
                    'error': f'Tipo de cenário não reconhecido: {scenario_type}',
                    'available_types': ['investment_growth', 'retirement_impact', 'debt_payoff', 'emergency_impact']
                }
                
        except Exception as e:
            return {'success': False, 'error': f'Erro na simulação: {str(e)}'}
    
    # Métodos auxiliares (implementação simplificada)
    def _assess_financial_health(self, profile: FinancialProfile, savings_rate: float, debt_to_income: float) -> Dict[str, Any]:
        """Avalia saúde financeira."""
        score = 0
        strengths = []
        weaknesses = []
        
        # Avaliar taxa de poupança
        if savings_rate >= 20:
            score += 3
            strengths.append("Excelente taxa de poupança")
        elif savings_rate >= 10:
            score += 2
            strengths.append("Boa taxa de poupança")
        else:
            score += 1
            weaknesses.append("Taxa de poupança baixa")
        
        # Avaliar endividamento
        if debt_to_income <= 30:
            score += 2
            strengths.append("Endividamento controlado")
        else:
            weaknesses.append("Endividamento alto")
        
        # Avaliar reserva de emergência
        emergency_months = profile.current_savings / profile.monthly_expenses if profile.monthly_expenses > 0 else 0
        if emergency_months >= 6:
            score += 2
            strengths.append("Reserva de emergência adequada")
        elif emergency_months >= 3:
            score += 1
            strengths.append("Reserva de emergência básica")
        else:
            weaknesses.append("Reserva de emergência insuficiente")
        
        if score >= 6:
            level = "Excelente"
        elif score >= 4:
            level = "Boa"
        else:
            level = "Precisa melhorar"
        
        return {
            'score': score,
            'level': level,
            'strengths': strengths,
            'weaknesses': weaknesses
        }
    
    def _generate_profile_recommendations(self, profile: FinancialProfile, savings_rate: float, debt_to_income: float) -> List[str]:
        """Gera recomendações baseadas no perfil."""
        recommendations = []
        
        if savings_rate < 10:
            recommendations.append("Aumente sua taxa de poupança para pelo menos 10% da renda")
        
        if debt_to_income > 30:
            recommendations.append("Foque em reduzir suas dívidas para menos de 30% da renda")
        
        if profile.current_savings < profile.monthly_expenses * 3:
            recommendations.append("Priorize a formação de uma reserva de emergência")
        
        if profile.investment_experience == 'beginner':
            recommendations.append("Comece com investimentos conservadores e educação financeira")
        
        return recommendations
    
    def _generate_next_steps(self, profile: FinancialProfile, savings_rate: float, debt_to_income: float) -> List[str]:
        """Gera próximos passos."""
        steps = []
        
        if profile.current_savings < profile.monthly_expenses * 3:
            steps.append("1. Formar reserva de emergência de 3-6 meses de gastos")
        
        if debt_to_income > 30:
            steps.append("2. Criar plano para reduzir dívidas")
        
        steps.append("3. Definir objetivos financeiros claros")
        steps.append("4. Começar ou aumentar investimentos mensais")
        
        return steps
    
    def _calculate_asset_allocation(self, age: int, risk_tolerance: str, time_horizon: int) -> Dict[str, float]:
        """Calcula alocação de ativos."""
        # Regra básica: 100 - idade = % em renda variável
        base_equity = max(20, 100 - age)
        
        # Ajustar por tolerância ao risco
        risk_adjustments = {
            'conservative': -20,
            'moderate': 0,
            'aggressive': +20
        }
        
        equity_percent = max(10, min(80, base_equity + risk_adjustments.get(risk_tolerance, 0)))
        fixed_income_percent = 100 - equity_percent
        
        return {
            'renda_fixa': round(fixed_income_percent, 1),
            'renda_variavel': round(equity_percent * 0.7, 1),
            'fundos_imobiliarios': round(equity_percent * 0.2, 1),
            'internacional': round(equity_percent * 0.1, 1)
        }
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        """Retorna o schema de parâmetros da ferramenta."""
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "analyze_profile", "create_budget", "investment_strategy",
                        "retirement_planning", "debt_management", "emergency_fund",
                        "goal_planning", "financial_education", "scenario_simulation"
                    ],
                    "description": "Tipo de coaching financeiro"
                },
                "profile": {
                    "type": "object",
                    "description": "Perfil financeiro do usuário"
                },
                "income": {
                    "type": "number",
                    "description": "Renda mensal"
                },
                "expenses": {
                    "type": "object",
                    "description": "Gastos por categoria"
                },
                "debts": {
                    "type": "array",
                    "description": "Lista de dívidas"
                },
                "goal": {
                    "type": "object",
                    "description": "Meta financeira específica"
                },
                "topic": {
                    "type": "string",
                    "description": "Tópico de educação financeira"
                },
                "scenario": {
                    "type": "object",
                    "description": "Cenário para simulação"
                }
            },
            "required": ["action"]
        }
