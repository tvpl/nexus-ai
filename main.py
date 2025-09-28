#!/usr/bin/env python3
"""
AIgents - Sistema de Assessoria Financeira com IA Multi-Agente

Este é o ponto de entrada principal para o sistema AIgents.
Pode ser executado como CLI ou importado como biblioteca.

Uso:
    python main.py [comandos CLI]
    
    ou
    
    from aigents import Orchestrator, Agent
"""

import sys
import os
from pathlib import Path

# Adicionar o diretório do projeto ao path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def main():
    """
    Função principal que decide entre CLI e modo biblioteca.
    """
    # Se executado diretamente com argumentos, usar CLI
    if len(sys.argv) > 1:
        from aigents.cli import main as cli_main
        return cli_main()
    
    # Se executado sem argumentos, mostrar informações
    print_welcome()
    return 0


def print_welcome():
    """Exibe informações de boas-vindas."""
    print("""
💰 AIgents - Sistema de Assessoria Financeira com IA Multi-Agente
================================================================

O AIgents é uma plataforma especializada em assessoria financeira que utiliza
múltiplos agentes de IA especializados para análise de mercado, recomendações
de investimento, gestão de carteiras e coaching financeiro.

📊 Funcionalidades Principais:

   Análise de Mercado:
   python main.py task "Analise o mercado de ações brasileiro hoje"
   python main.py task "Compare fundos imobiliários com dividend yield > 8%"

   Gestão de Carteiras:
   python main.py task "Analise minha carteira de investimentos"
   python main.py task "Sugira rebalanceamento para perfil conservador"

   Coaching Financeiro:
   python main.py agent run financial_coach --interactive
   python main.py task "Como posso economizar 30% da minha renda?"

   Relatórios e Insights:
   python main.py task "Crie relatório mensal de performance da carteira"
   python main.py task "Analise tendências do mercado internacional"

📋 Comandos de Sistema:

   Inicialização:
   python main.py init                    # Inicializar novo projeto
   python main.py init --template=financial_advisor

   Agentes Especializados:
   python main.py agent list              # Listar analistas disponíveis
   python main.py agent run market_analyst # Executar analista de mercado
   python main.py agent run portfolio_manager --interactive

   Configuração:
   python main.py config show             # Mostrar configuração
   python main.py config validate         # Validar configuração

   Ferramentas Financeiras:
   python main.py tools list              # Listar ferramentas financeiras
   python main.py tools test              # Testar integrações

   Sistema:
   python main.py status                  # Status geral do sistema

🧠 Recursos Avançados:
   - Sistema de memória persistente para contexto histórico
   - Suporte a MCPs (Model Context Protocol) para integrações
   - Interface web profissional para análises visuais
   - Múltiplos agentes especializados trabalhando em conjunto

📚 Documentação:
   - README.md: Visão geral e instalação
   - docs/financial_advisory_guide.md: Guia completo de assessoria
   - docs/mcp_integration.md: Integração com MCPs
   - tools/README.md: Ferramentas financeiras

🔧 Configuração Rápida:
   1. Execute 'python main.py init --template=financial_advisor'
   2. Configure suas chaves de API no arquivo .env
   3. Execute 'python main.py status' para verificar
   4. Inicie com 'python main.py agent run financial_coach --interactive'

💡 Exemplos para Começar:
   python main.py init --template=financial_advisor
   python main.py task "Qual a situação atual do Ibovespa?"
   python main.py task "Analise as melhores ações para dividendos"
   python main.py agent run portfolio_manager --interactive

Para ajuda detalhada: python main.py --help
""")


if __name__ == '__main__':
    sys.exit(main())
