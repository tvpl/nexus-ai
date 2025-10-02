# Nexus AI Engine 2.0 - Guia Completo de Funcionamento e Uso

## Sumário

1. [Introdução ao Sistema](#introdução-ao-sistema)
2. [Conceitos Fundamentais](#conceitos-fundamentais)
3. [Configuração do Ambiente](#configuração-do-ambiente)
4. [Primeiro Uso - Passo a Passo](#primeiro-uso---passo-a-passo)
5. [Interface CLI Avançada](#interface-cli-avançada)
6. [API RESTful](#api-restful)
7. [Gerenciamento de Agentes](#gerenciamento-de-agentes)
8. [Sistema de Memória](#sistema-de-memória)
9. [Ferramentas e MCP](#ferramentas-e-mcp)
10. [Rastreamento e Auditoria](#rastreamento-e-auditoria)
11. [Casos de Uso Práticos](#casos-de-uso-práticos)
12. [Troubleshooting](#troubleshooting)

---

## Introdução ao Sistema

### O Que É o Nexus AI Engine 2.0

O Nexus AI Engine 2.0 é um **framework de sistemas multi-agente** que revoluciona a forma como tarefas complexas são executadas através da **colaboração inteligente entre agentes especializados**. Diferentemente de sistemas tradicionais onde uma única IA tenta resolver tudo, o Nexus decompõe problemas complexos e distribui as sub-tarefas para agentes especializados que trabalham em conjunto.

### Por Que Usar Sistemas Multi-Agente?

**Problema dos Sistemas Monolíticos de IA:**
- Uma única IA tentando ser "especialista em tudo" resulta em respostas genéricas
- Falta de especialização leva a qualidade inferior
- Impossibilidade de paralelização eficiente
- Dificuldade de manutenção e evolução

**Solução Multi-Agente:**
- **Especialização**: Cada agente é expert em seu domínio
- **Paralelização**: Múltiplas tarefas executam simultaneamente
- **Qualidade Superior**: Colaboração entre especialistas gera melhores resultados
- **Escalabilidade**: Fácil adição de novos agentes e capacidades

### Para Que Serve o Nexus

O Nexus é ideal para cenários que requerem:

1. **Análise Complexa**: Pesquisa, síntese e análise de grandes volumes de informação
2. **Tomada de Decisão**: Decisões que se beneficiam de múltiplas perspectivas
3. **Automação Inteligente**: Workflows que requerem diferentes tipos de expertise
4. **Processamento Paralelo**: Tarefas que podem ser decompostas e executadas em paralelo

---

## Conceitos Fundamentais

### 1. OrchestratorAgent - O Maestro do Sistema

O **OrchestratorAgent** é o componente central que atua como um "gerente de projetos inteligente". Sua função é:

**Por Que Existe:**
- Coordenar a execução de tarefas complexas
- Evitar que agentes trabalhem de forma descoordenada
- Garantir que o resultado final seja coerente

**Como Funciona:**
1. **Recebe** uma tarefa complexa do usuário
2. **Analisa** a tarefa e identifica sub-componentes
3. **Planeja** a sequência de execução
4. **Descobre** quais agentes estão disponíveis
5. **Delega** sub-tarefas para agentes especializados
6. **Monitora** o progresso de cada sub-tarefa
7. **Sintetiza** os resultados em uma resposta final

**Exemplo Prático:**
```
Tarefa: "Analise o mercado de ações brasileiras em 2024"

OrchestratorAgent decompõe em:
├── Sub-tarefa 1: Coletar dados de performance das principais ações
├── Sub-tarefa 2: Analisar tendências macroeconômicas
├── Sub-tarefa 3: Comparar com mercados internacionais
└── Sub-tarefa 4: Sintetizar insights e recomendações
```

### 2. Comunicação A2A (Agent-to-Agent) - O Sistema Nervoso

O **Barramento A2A** é o sistema de comunicação que permite que agentes conversem entre si, baseado no Redis.

**Por Que É Necessário:**
- Agentes precisam colaborar e trocar informações
- Execução assíncrona permite paralelização
- Desacoplamento facilita manutenção e escalabilidade

**Como Funciona:**
- **Descoberta**: Agentes se registram e descobrem uns aos outros
- **Mensageria**: Troca de mensagens assíncronas
- **Padrões**: Suporte a request/response, pub/sub, e broadcast

**Tipos de Mensagens:**
```python
# Delegação de tarefa
{
    "type": "TASK_DELEGATION",
    "from": "orchestrator-agent",
    "to": "research-agent",
    "content": {
        "task": "Pesquisar dados sobre PETR4",
        "deadline": "2024-01-15T10:00:00Z"
    }
}

# Colaboração entre agentes
{
    "type": "COLLABORATION",
    "from": "research-agent",
    "to": "analysis-agent",
    "content": {
        "data": {...},
        "request": "Analise estes dados de mercado"
    }
}
```

### 3. Memory Service - A Memória Coletiva

O **Memory Service** fornece memória persistente e inteligente para todos os agentes, usando ChromaDB para armazenamento vetorial.

**Por Que É Crucial:**
- LLMs têm limitações de contexto
- Agentes precisam "lembrar" de interações passadas
- Aprendizado contínuo melhora a qualidade ao longo do tempo

**Tipos de Memória:**
- **Episódica**: Eventos específicos e suas sequências
- **Semântica**: Conhecimento factual e conceitual
- **Procedural**: Como executar tarefas específicas
- **Working Memory**: Contexto da tarefa atual

**Como Funciona na Prática:**
```python
# Armazenar uma memória
await memory_service.store_memory(
    agent_id="research-agent",
    content="PETR4 teve alta de 15% após anúncio de dividendos",
    memory_type=MemoryType.EPISODIC,
    importance_score=0.8
)

# Recuperar memórias relevantes
memories = await memory_service.retrieve_memories(
    query="performance de PETR4",
    agent_id="research-agent",
    limit=5
)
```

### 4. MCP Gateway - A Ponte para o Mundo Exterior

O **MCP Gateway** (Model Context Protocol) é a interface segura para ferramentas externas.

**Por Que Existe:**
- Agentes precisam acessar dados e serviços externos
- Segurança e controle de acesso são essenciais
- Padronização facilita integração de novas ferramentas

**Ferramentas Típicas:**
- APIs de dados financeiros
- Sistemas de busca na web
- Bancos de dados corporativos
- Serviços de análise

---

## Configuração do Ambiente

### Pré-requisitos

Antes de começar, certifique-se de ter instalado:

```bash
# Verificar versões
python --version  # Deve ser 3.11+
docker --version
docker-compose --version
git --version
```

### Passo 1: Clonar e Configurar

```bash
# Clonar o repositório
git clone https://github.com/your-org/nexus-ai-engine-2.0.git
cd nexus-ai-engine-2.0

# Criar ambiente virtual (SEMPRE use venv para isolamento)
python -m venv venv

# Ativar ambiente virtual
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Verificar que está no ambiente correto
which python  # Deve apontar para o venv
```

**Por Que Usar Ambiente Virtual:**
- Isola dependências do projeto
- Evita conflitos com outras instalações Python
- Facilita reprodução do ambiente em diferentes máquinas

### Passo 2: Instalar Dependências

```bash
# Instalar o projeto em modo desenvolvimento
pip install -e .

# Verificar instalação
nexus --version
```

**Por Que `-e` (Editable Install):**
- Permite modificar o código sem reinstalar
- Ideal para desenvolvimento e customização
- Mudanças são refletidas imediatamente

### Passo 3: Configurar Variáveis de Ambiente

```bash
# Copiar template de configuração
cp .env.example .env

# Editar configurações
nano .env  # ou seu editor preferido
```

**Configurações Essenciais:**
```bash
# .env
OPENAI_API_KEY=sk-your-openai-key-here
NEXUS_ENV=development
NEXUS_LOG_LEVEL=INFO

# Configurações de infraestrutura (geralmente não precisam mudar)
REDIS_URL=redis://localhost:6379/0
POSTGRES_URL=postgresql://nexus:nexus@localhost:5432/nexus_coc
CHROMADB_URL=http://localhost:8000
```

**Por Que Usar Variáveis de Ambiente:**
- Segurança: chaves de API não ficam no código
- Flexibilidade: diferentes configurações por ambiente
- Boas práticas: seguem padrão 12-factor app

### Passo 4: Inicializar Infraestrutura

```bash
# Subir todos os serviços de infraestrutura
docker-compose up -d

# Verificar que todos os serviços estão rodando
docker-compose ps
```

**Serviços Iniciados:**
- **PostgreSQL** (porta 5432): Para Chain-of-Custody
- **Redis** (porta 6379): Para comunicação A2A
- **ChromaDB** (porta 8000): Para memória vetorial
- **Prometheus** (porta 9090): Para métricas
- **Grafana** (porta 3000): Para dashboards

**Por Que Docker Compose:**
- Configuração reproduzível
- Isolamento de serviços
- Fácil gerenciamento de dependências
- Ambiente idêntico em desenvolvimento e produção

### Passo 5: Verificar Instalação

```bash
# Verificar saúde do sistema
nexus status

# Deve mostrar algo como:
# ✅ Nexus AI Engine initialized successfully
# 🖥️ System: development
# 🤖 Agents: 0 registered
# 🔧 Tools: 0 available
# 🧠 Memory Service: ✅ Active
```

---

## Primeiro Uso - Passo a Passo

### Exemplo 1: Tarefa Simples de Pesquisa

Vamos executar nossa primeira tarefa para entender como o sistema funciona.

```bash
# Executar uma tarefa simples
nexus execute "Qual é a capital da França e sua população atual?"
```

**O Que Acontece Internamente:**

1. **CLI recebe o comando** e envia para o OrchestratorAgent
2. **OrchestratorAgent analisa** a tarefa e identifica que precisa de:
   - Informação geográfica (capital)
   - Dados demográficos (população)
3. **Descobre agentes disponíveis** através do A2A Bus
4. **Delega sub-tarefas** para o research-agent
5. **Research-agent usa ferramentas** (web search) via MCP Gateway
6. **Resultados são sintetizados** pelo OrchestratorAgent
7. **Resposta final** é apresentada na CLI

**Saída Esperada:**
```
🚀 Executing task: cli-20240115-143022
📝 Prompt: Qual é a capital da França e sua população atual?

✅ Task completed successfully
┌─────────────────────────────────────────────────────────────┐
│ Task Result                                                 │
├─────────────────────────────────────────────────────────────┤
│ A capital da França é Paris, com uma população atual de    │
│ aproximadamente 2,16 milhões de habitantes na cidade       │
│ propriamente dita, e cerca de 12,4 milhões na região       │
│ metropolitana (dados de 2023).                             │
└─────────────────────────────────────────────────────────────┘
⏱️ Execution time: 8.45s
```

### Exemplo 2: Tarefa Complexa com Múltiplos Agentes

```bash
nexus execute "Compare o desempenho das ações da Petrobras e Vale nos últimos 6 meses, incluindo análise de fatores macroeconômicos que influenciaram os preços"
```

**Por Que Esta Tarefa É Complexa:**
- Requer dados financeiros específicos
- Necessita análise temporal
- Envolve correlação com fatores externos
- Precisa de síntese de múltiplas fontes

**Decomposição Automática:**
1. **Sub-tarefa 1**: Coletar dados históricos PETR4
2. **Sub-tarefa 2**: Coletar dados históricos VALE3
3. **Sub-tarefa 3**: Analisar fatores macroeconômicos do período
4. **Sub-tarefa 4**: Correlacionar eventos com movimentos de preço
5. **Sub-tarefa 5**: Sintetizar comparação e insights

### Rastreando a Execução

```bash
# Obter o task-id da execução anterior
nexus trace task cli-20240115-143022
```

**Saída do Trace:**
```
Task Trace: cli-20240115-143022
├── 📊 Summary
│   ├── Total Entries: 12
│   ├── Agents Involved: orchestrator-agent, research-agent, synthesis-agent
│   └── Duration: 8.45s
└── ⏱️ Timeline
    ├── [14:30:22] orchestrator-agent - TASK_ANALYSIS (0.12s)
    │   └── Reasoning: Analyzing task complexity and requirements
    ├── [14:30:22] orchestrator-agent - AGENT_DISCOVERY (0.08s)
    │   └── Reasoning: Discovering available agents for task delegation
    ├── [14:30:22] research-agent - WEB_SEARCH (3.45s)
    │   └── Reasoning: Searching for information about Paris population
    ├── [14:30:26] synthesis-agent - RESULT_SYNTHESIS (2.12s)
    │   └── Reasoning: Synthesizing research results into final answer
    └── [14:30:28] orchestrator-agent - TASK_COMPLETION (0.05s)
        └── Reasoning: Task completed successfully
```

**Por Que o Trace É Importante:**
- **Transparência**: Você vê exatamente o que aconteceu
- **Debug**: Identifica gargalos e problemas
- **Auditoria**: Registro completo para compliance
- **Otimização**: Dados para melhorar performance

---

## Interface CLI Avançada

### Comandos Principais

#### Gerenciamento do Sistema

```bash
# Inicializar sistema (primeira vez)
nexus init

# Verificar status completo
nexus status

# Desligar sistema graciosamente
nexus shutdown
```

#### Execução de Tarefas

```bash
# Tarefa simples
nexus execute "Sua pergunta aqui"

# Tarefa com contexto adicional
nexus execute "Analise o mercado de ações" \
  --context '{"period": "6 months", "market": "brazilian"}'

# Tarefa com timeout customizado
nexus execute "Tarefa complexa" --timeout 600

# Tarefa com ID personalizado
nexus execute "Minha tarefa" --task-id "analise-mercado-001"
```

**Por Que Usar Contexto:**
- Fornece informações adicionais para os agentes
- Permite customização do comportamento
- Melhora a precisão dos resultados

#### Gerenciamento de Agentes

```bash
# Listar todos os agentes
nexus agents list

# Status detalhado de um agente
nexus agents status research-agent

# Histórico de ações de um agente
nexus trace agent research-agent
```

**Exemplo de Saída - Lista de Agentes:**
```
┌─────────────────┬──────────────┬─────────┬─────────────────┬──────────────────┬─────────────────────┐
│ Name            │ Type         │ Status  │ Capabilities    │ Tools            │ Last Seen           │
├─────────────────┼──────────────┼─────────┼─────────────────┼──────────────────┼─────────────────────┤
│ research-agent  │ ResearchAgent│ active  │ web_search,     │ web_search_tool, │ 2024-01-15 14:30:45 │
│                 │              │         │ data_extraction │ api_client_tool  │                     │
├─────────────────┼──────────────┼─────────┼─────────────────┼──────────────────┼─────────────────────┤
│ analysis-agent  │ AnalysisAgent│ active  │ data_analysis,  │ chart_generator, │ 2024-01-15 14:30:44 │
│                 │              │         │ visualization   │ statistical_tool │                     │
└─────────────────┴──────────────┴─────────┴─────────────────┴──────────────────┴─────────────────────┘
```

#### Sistema de Memória

```bash
# Buscar memórias
nexus memory search "Petrobras dividendos"

# Armazenar uma memória manualmente
nexus memory store "PETR4 pagou dividendos de R$ 1,20 por ação em dezembro 2023" \
  --agent-id research-agent \
  --type episodic \
  --importance 0.8

# Ver memórias de um agente específico
nexus memory agent research-agent --limit 10
```

**Exemplo de Busca de Memória:**
```
Memory Search Results: 'Petrobras dividendos'
┌──────────┬─────────────────────────────────────────────────┬────────────┬────────────┬──────────┐
│ ID       │ Content                                         │ Similarity │ Importance │ Type     │
├──────────┼─────────────────────────────────────────────────┼────────────┼────────────┼──────────┤
│ mem_a1b2 │ PETR4 pagou dividendos de R$ 1,20 por ação...  │ 0.892      │ 0.800      │ episodic │
│ mem_c3d4 │ Histórico de dividendos da Petrobras mostra... │ 0.756      │ 0.650      │ semantic │
│ mem_e5f6 │ Análise indica que dividendos da PETR4...      │ 0.723      │ 0.720      │ episodic │
└──────────┴─────────────────────────────────────────────────┴────────────┴────────────┴──────────┘
```

#### Ferramentas e MCP

```bash
# Listar ferramentas disponíveis
nexus tools list

# Ver esquema de uma ferramenta
nexus tools schema web_search_tool

# Executar ferramenta diretamente
nexus tools execute web_search_tool search \
  '{"query": "Petrobras stock price", "limit": 5}'
```

### Configuração Avançada da CLI

#### Arquivo de Configuração da CLI

Crie `~/.nexus/cli-config.yaml`:

```yaml
# Configurações padrão da CLI
defaults:
  timeout: 300
  verbose: false
  output_format: "table"

# Aliases para comandos frequentes
aliases:
  st: "status"
  ex: "execute"
  tr: "trace"

# Configurações de output
output:
  colors: true
  timestamps: true
  progress_bars: true

# Configurações de logging
logging:
  level: "INFO"
  file: "~/.nexus/cli.log"
```

#### Usando Perfis de Configuração

```bash
# Usar configuração específica
nexus --config configs/production.yaml execute "Tarefa"

# Definir perfil padrão
export NEXUS_CONFIG_PROFILE=production
nexus execute "Tarefa"
```

---

## API RESTful

### Iniciando o Servidor API

```bash
# Iniciar servidor em modo desenvolvimento
nexus-api

# Ou com configurações específicas
uvicorn nexus.api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Por Que Usar a API:**
- Integração com outros sistemas
- Automação de workflows
- Interfaces web customizadas
- Monitoramento programático

### Endpoints Principais

#### Execução de Tarefas

```bash
# POST /tasks/execute
curl -X POST "http://localhost:8000/tasks/execute" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Analise o mercado de criptomoedas hoje",
    "context": {"depth": "detailed"},
    "timeout": 300
  }'
```

**Resposta:**
```json
{
  "task_id": "api-550e8400-e29b-41d4-a716-446655440000",
  "success": true,
  "result": {
    "analysis": "O mercado de criptomoedas apresenta...",
    "key_points": ["Bitcoin subiu 3%", "Ethereum estável"],
    "recommendations": ["Manter posições", "Observar resistência"]
  },
  "execution_time": 12.34,
  "metadata": {
    "agents_used": ["research-agent", "analysis-agent"],
    "tools_executed": ["crypto_api", "news_scraper"]
  }
}
```

#### Gerenciamento de Agentes

```bash
# GET /agents
curl "http://localhost:8000/agents"

# GET /agents/{agent_name}
curl "http://localhost:8000/agents/research-agent"
```

#### Sistema de Memória

```bash
# POST /memory/store
curl -X POST "http://localhost:8000/memory/store" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "research-agent",
    "content": "Bitcoin atingiu $45,000 em 15/01/2024",
    "memory_type": "episodic",
    "importance_score": 0.7
  }'

# POST /memory/search
curl -X POST "http://localhost:8000/memory/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Bitcoin price",
    "limit": 5,
    "min_importance": 0.5
  }'
```

### Documentação Interativa

A API inclui documentação automática:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

**Por Que Documentação Automática:**
- Sempre atualizada com o código
- Interface interativa para testes
- Especificação OpenAPI padrão

### Exemplo de Integração Python

```python
import requests
import json

class NexusClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
    
    def execute_task(self, prompt, context=None, timeout=300):
        """Executa uma tarefa no Nexus"""
        payload = {
            "prompt": prompt,
            "context": context or {},
            "timeout": timeout
        }
        
        response = requests.post(
            f"{self.base_url}/tasks/execute",
            json=payload
        )
        
        return response.json()
    
    def get_task_trace(self, task_id):
        """Obtém o trace de uma tarefa"""
        response = requests.get(
            f"{self.base_url}/tasks/{task_id}/trace"
        )
        
        return response.json()

# Uso
client = NexusClient()

# Executar tarefa
result = client.execute_task(
    "Analise as tendências do mercado de IA em 2024",
    context={"focus": "startups brasileiras"}
)

print(f"Task ID: {result['task_id']}")
print(f"Success: {result['success']}")
print(f"Result: {result['result']}")

# Obter trace
trace = client.get_task_trace(result['task_id'])
print(f"Agents involved: {trace['agents_involved']}")
```

---

## Casos de Uso Práticos

### Caso 1: Análise de Investimentos

**Cenário**: Você quer analisar se deve investir em uma ação específica.

```bash
nexus execute "Faça uma análise completa da ação VALE3, incluindo fundamentals, análise técnica, e recomendação de investimento para o próximo trimestre"
```

**Por Que o Nexus É Ideal:**
- **Research Agent**: Coleta dados financeiros atualizados
- **Analysis Agent**: Realiza análise técnica e fundamentalista
- **Synthesis Agent**: Combina análises em recomendação clara

### Caso 2: Pesquisa Acadêmica

**Cenário**: Você precisa de um resumo sobre um tópico científico.

```bash
nexus execute "Crie um resumo executivo sobre os avanços em computação quântica em 2023, incluindo principais descobertas, empresas líderes e implicações futuras"
```

**Decomposição Automática:**
1. Busca por papers recentes
2. Identificação de empresas e pesquisadores
3. Análise de tendências e padrões
4. Síntese em formato executivo

### Caso 3: Análise de Mercado

**Cenário**: Análise competitiva de um setor.

```bash
nexus execute "Compare as estratégias de IA das big techs (Google, Microsoft, Amazon, Meta) em 2023, incluindo investimentos, produtos lançados e posicionamento de mercado" \
  --context '{"format": "presentation", "depth": "detailed"}'
```

### Caso 4: Automação de Relatórios

**Usando a API para automação:**

```python
import schedule
import time

def generate_daily_market_report():
    client = NexusClient()
    
    result = client.execute_task(
        "Gere um relatório diário do mercado brasileiro, incluindo principais movimentações, notícias relevantes e outlook para amanhã",
        context={
            "format": "email",
            "recipients": ["team@empresa.com"],
            "date": datetime.now().strftime("%Y-%m-%d")
        }
    )
    
    # Processar resultado e enviar email
    send_report_email(result['result'])

# Agendar para executar todo dia às 18h
schedule.every().day.at("18:00").do(generate_daily_market_report)

while True:
    schedule.run_pending()
    time.sleep(60)
```

---

## Troubleshooting

### Problemas Comuns

#### 1. "Nexus system not initialized"

**Sintoma**: Erro ao executar comandos
**Causa**: Sistema não foi inicializado
**Solução**:
```bash
nexus init
nexus status  # Verificar se inicializou corretamente
```

#### 2. "No agents registered"

**Sintoma**: Tarefas falham por falta de agentes
**Causa**: Agentes não estão se registrando no A2A Bus
**Solução**:
```bash
# Verificar se Redis está rodando
docker-compose ps redis

# Verificar logs
docker-compose logs redis

# Reiniciar se necessário
docker-compose restart redis
nexus init
```

#### 3. "Memory service unavailable"

**Sintoma**: Erros relacionados à memória
**Causa**: ChromaDB não está acessível
**Solução**:
```bash
# Verificar ChromaDB
curl http://localhost:8000/api/v1/heartbeat

# Se não responder, reiniciar
docker-compose restart chromadb
```

#### 4. "Tool execution failed"

**Sintoma**: Ferramentas não executam
**Causa**: Problemas de permissão ou configuração
**Solução**:
```bash
# Verificar ferramentas disponíveis
nexus tools list

# Testar ferramenta específica
nexus tools execute tool_name action '{"param": "value"}'

# Verificar logs detalhados
nexus --verbose tools execute tool_name action '{"param": "value"}'
```

### Logs e Debugging

#### Ativando Logs Detalhados

```bash
# Logs verbosos na CLI
nexus --verbose execute "Sua tarefa"

# Configurar nível de log
export NEXUS_LOG_LEVEL=DEBUG
nexus execute "Sua tarefa"
```

#### Localizando Arquivos de Log

```bash
# Logs do sistema
tail -f ~/.nexus/logs/nexus.log

# Logs da API
tail -f ~/.nexus/logs/api.log

# Logs dos containers
docker-compose logs -f postgres
docker-compose logs -f redis
docker-compose logs -f chromadb
```

#### Debugging de Tarefas

```bash
# Trace completo de uma tarefa
nexus trace task <task-id> --format json > task_trace.json

# Analisar performance
nexus trace task <task-id> --show-timing

# Ver apenas erros
nexus trace task <task-id> --filter errors
```

### Monitoramento de Performance

#### Métricas do Sistema

```bash
# Status detalhado
nexus status --detailed

# Métricas de agentes
nexus agents list --show-metrics

# Uso de memória
nexus memory stats
```

#### Dashboards Grafana

Acesse `http://localhost:3000` (admin/admin) para ver:

- **System Overview**: Métricas gerais do sistema
- **Agent Performance**: Performance individual dos agentes
- **Task Execution**: Tempos de execução e success rate
- **Resource Usage**: CPU, memória e I/O

### Otimização de Performance

#### 1. Configuração de Concorrência

```yaml
# config/production.yaml
core:
  max_concurrent_tasks: 20  # Aumentar para mais paralelização
  
communication:
  agent_discovery_interval: 30  # Reduzir para descoberta mais rápida
```

#### 2. Otimização de Memória

```yaml
memory:
  max_memory_entries: 10000  # Limitar para evitar uso excessivo
  compression_threshold: 0.8  # Comprimir contexto quando necessário
```

#### 3. Cache de Ferramentas

```yaml
mcp_gateway:
  cache_enabled: true
  cache_ttl: 3600  # Cache por 1 hora
```

---

**Este guia fornece uma base sólida para usar o Nexus AI Engine 2.0 de forma eficiente e profissional. Continue para os próximos documentos para aprofundar seu conhecimento sobre as tecnologias e arquitetura do sistema.**
