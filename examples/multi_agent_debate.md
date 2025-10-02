'''
# Exemplo de Uso Avançado: Debate Multi-Agente

Este exemplo demonstra como usar o padrão `Debate-Consensus` para tomar uma decisão complexa, envolvendo múltiplos agentes com diferentes papéis.

## Cenário

Vamos pedir ao Nexus para analisar a seguinte questão de investimento: **"É um bom momento para investir em ações de empresas de energia renovável?"**

## 1. Configuração dos Agentes

Primeiro, precisamos garantir que temos agentes configurados com os papéis necessários para um debate produtivo. No nosso `config.yml`, teríamos agentes como:

-   `investment-analyst-agent` (Papel: Advogado)
-   `risk-manager-agent` (Papel: Crítico)
-   `geopolitical-expert-agent` (Papel: Especialista)
-   `synthesis-agent` (Papel: Sintetizador)

## 2. Executar a Tarefa com o Padrão de Debate

Usamos a CLI, mas desta vez passamos um parâmetro no contexto para instruir o Orchestrator a usar o padrão de debate.

```bash
nexus execute \
  "Analise se é um bom momento para investir em ações de empresas de energia renovável." \
  --context '{"use_debate_pattern": true, "debate_participants": ["investment-analyst-agent", "risk-manager-agent", "geopolitical-expert-agent", "synthesis-agent"]}'
```

### O que Acontece nos Bastidores:

1.  O **OrchestratorAgent** identifica o parâmetro `use_debate_pattern`.
2.  Ele inicia uma sessão do padrão **Debate-Consensus**.
3.  **Fase de Posições**: O `investment-analyst-agent` apresenta uma posição favorável ao investimento, com argumentos e evidências (dados de crescimento do setor, subsídios governamentais, etc.).
4.  **Fase de Análise Crítica**: O `risk-manager-agent` examina a posição, apontando riscos como a volatilidade dos preços de commodities, mudanças regulatórias e a alta competição.
5.  **Fase de Contraponto**: O `investment-analyst-agent` responde às críticas, talvez sugerindo uma carteira diversificada para mitigar os riscos.
6.  **Fase de Especialista**: O `geopolitical-expert-agent` adiciona contexto sobre acordos climáticos internacionais e a estabilidade das cadeias de suprimentos de componentes (painéis solares, turbinas eólicas).
7.  **Fase de Síntese**: O `synthesis-agent` recebe todas as posições, críticas e análises. Ele é encarregado de encontrar um meio-termo e propor uma decisão de consenso.
8.  **Proposta de Consenso**: O `synthesis-agent` pode propor algo como: "O investimento é promissor, mas de alto risco. Recomenda-se uma alocação de no máximo 10% do portfólio, com foco em empresas geograficamente diversificadas e com forte balanço financeiro."
9.  **Decisão Final**: O Orchestrator recebe a proposta de consenso e a apresenta como resultado final.

## 3. Benefícios Desta Abordagem

-   **Visão 360°**: A decisão não é baseada em uma única perspectiva, mas sim em uma análise completa que considera múltiplos ângulos.
-   **Qualidade Superior**: O processo de debate e crítica ajuda a eliminar vieses e a fortalecer os argumentos, resultando em uma recomendação de maior qualidade.
-   **Transparência**: A **Chain-of-Custody** registrará cada etapa do debate, permitindo que o usuário final entenda exatamente como a decisão foi tomada.

Este exemplo mostra o poder do Nexus 2.0 não apenas para executar tarefas, mas para **raciocinar** sobre problemas complexos de forma colaborativa e robusta.
'''
