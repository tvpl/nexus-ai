# Nexus AI Engine 2.0 - Arquitetura Técnica Detalhada

## Sumário

1. [Visão Geral da Arquitetura](#visão-geral-da-arquitetura)
2. [Componentes do Core](#componentes-do-core)
3. [Fluxo de Vida de uma Tarefa](#fluxo-de-vida-de-uma-tarefa)
4. [Arquitetura de Dados](#arquitetura-de-dados)
5. [Comunicação e Integração](#comunicação-e-integração)
6. [Arquitetura de Observabilidade](#arquitetura-de-observabilidade)
7. [Segurança e Compliance](#segurança-e-compliance)
8. [Escalabilidade e Performance](#escalabilidade-e-performance)

---

## Visão Geral da Arquitetura

O Nexus AI Engine 2.0 é projetado com uma **arquitetura de microserviços distribuída e orientada a eventos**, onde cada componente é especializado, desacoplado e se comunica através de interfaces bem definidas. Esta abordagem garante escalabilidade, resiliência e manutenibilidade.

### Diagrama de Alto Nível (C4 Model - Nível 2)

```mermaid
graph TD
    subgraph "Usuário/Sistema Externo"
        CLI[CLI Avançada]
        API[API RESTful]
    end

    subgraph "Nexus AI Engine 2.0 (Sistema)"
        subgraph "Core Engine (Container)"
            Orchestrator[OrchestratorAgent]
            A2ABus[Barramento A2A]
            MemoryService[Serviço de Memória]
            MCPGateway[Gateway MCP]
            CoC[Chain-of-Custody Service]
        end

        subgraph "Agentes (Containers)"
            Agent1[Agente Especialista 1]
            Agent2[Agente Especialista 2]
            AgentN[...]
        end

        subgraph "Infraestrutura (Containers)"
            Redis[(Redis)]
            Postgres[(PostgreSQL)]
            ChromaDB[(ChromaDB)]
            Observability[(Observability Stack)]
        end
    end

    CLI --> Orchestrator
    API --> Orchestrator

    Orchestrator -- "Delega tarefas via" --> A2ABus
    A2ABus -- "Comunicação" --> Agent1
    A2ABus -- "Comunicação" --> Agent2
    Agent1 -- "Usa" --> MCPGateway
    Agent2 -- "Usa" --> MemoryService
    Orchestrator -- "Registra" --> CoC

    A2ABus -- "Usa" --> Redis
    MemoryService -- "Usa" --> ChromaDB
    CoC -- "Usa" --> Postgres
    CoreEngine -- "Emite métricas/logs" --> Observability
```

### Princípios Arquiteturais

1.  **Desacoplamento Forte**: Componentes se comunicam via APIs e eventos, sem conhecimento direto de suas implementações internas.
2.  **Estado Externalizado**: O estado do sistema é gerenciado por serviços dedicados (Redis, PostgreSQL, ChromaDB), permitindo que os componentes do core sejam *stateless* e escaláveis.
3.  **Comunicação Assíncrona**: O uso do A2A Bus (baseado em Redis Pub/Sub e Streams) permite a comunicação assíncrona, melhorando a resiliência e a performance.
4.  **Observabilidade por Design**: Todos os componentes emitem logs estruturados, métricas e traces, permitindo um monitoramento completo.
5.  **Segurança em Camadas**: A segurança é aplicada em múltiplos níveis, desde a autenticação na API até o controle de permissões no MCP Gateway.

---

## Componentes do Core

### 1. OrchestratorAgent

**Responsabilidade**: O cérebro do sistema. Recebe tarefas, as decompõe, planeja a execução e sintetiza os resultados.

**Implementação Técnica**:
- **Classe Principal**: `nexus.core.orchestrator.OrchestratorAgent`
- **Estado**: É um componente *stateful* durante a execução de uma tarefa, mantendo o plano de execução em memória. O estado da tarefa é persistido no CoC Service.
- **Comunicação**: Interage com o A2A Bus para delegar tarefas e receber resultados.

```python
# nexus/core/orchestrator.py

class OrchestratorAgent:
    def __init__(self, a2a_bus: A2ABus, memory_service: MemoryService, coc_service: CoCService):
        self.a2a_bus = a2a_bus
        self.memory_service = memory_service
        self.coc_service = coc_service

    async def execute_task(self, prompt: str, context: dict) -> dict:
        """Ponto de entrada para a execução de uma tarefa."""
        task_id = self._generate_task_id()

        # 1. Análise e Decomposição
        # Por que usar um LLM para isso? Para lidar com a ambiguidade da linguagem natural.
        execution_plan = await self._decompose_task_with_llm(prompt, context)
        await self.coc_service.log_plan(task_id, execution_plan)

        # 2. Execução do Plano (DAG - Directed Acyclic Graph)
        # Por que um DAG? Para gerenciar dependências entre sub-tarefas.
        dag = self._build_dag_from_plan(execution_plan)
        task_results = await self._execute_dag(dag)

        # 3. Síntese Final
        # Por que sintetizar? Para consolidar os resultados parciais em uma resposta coerente.
        final_result = await self._synthesize_results_with_llm(prompt, task_results)
        await self.coc_service.log_final_result(task_id, final_result)

        return final_result

    async def _execute_dag(self, dag: DAG) -> dict:
        # Implementação do executor do grafo, que envia tarefas para o A2A Bus
        # e aguarda a conclusão, respeitando as dependências.
        pass
```

### 2. A2A Bus (Agent-to-Agent Bus)

**Responsabilidade**: O sistema nervoso do Nexus. Facilita a comunicação assíncrona entre todos os agentes.

**Implementação Técnica**:
- **Classe Principal**: `nexus.communication.a2a_bus.A2ABus`
- **Tecnologia Subjacente**: **Redis**. Utilizamos diferentes estruturas do Redis para diferentes padrões de comunicação:
    - **Redis Pub/Sub**: Para eventos de broadcast (ex: descoberta de agentes).
    - **Redis Streams**: Para filas de tarefas por agente (garante persistência e entrega).
    - **Redis Hashes**: Para registrar o estado e as capacidades dos agentes.

```python
# nexus/communication/a2a_bus.py

class A2ABus:
    def __init__(self, redis_client):
        self.redis = redis_client

    async def register_agent(self, agent_info: AgentInfo):
        """Registra um agente, armazenando suas capacidades em um Hash."""
        agent_key = f"agent:{agent_info.name}"
        await self.redis.hset(agent_key, mapping=agent_info.dict())
        # Publica um evento para notificar outros agentes.
        await self.redis.publish("agent_discovery", agent_info.json())

    async def delegate_task(self, agent_name: str, sub_task: SubTask):
        """Delega uma tarefa usando Redis Streams para garantir a entrega."""
        # Por que Streams e não Pub/Sub? Streams garantem que a mensagem não se perca
        # se o agente estiver temporariamente offline.
        stream_key = f"agent_stream:{agent_name}"
        await self.redis.xadd(stream_key, sub_task.dict())

    async def listen_for_tasks(self, agent_name: str, callback: Callable):
        """Agentes usam este método para consumir tarefas de sua stream."""
        stream_key = f"agent_stream:{agent_name}"
        # Implementação do loop de escuta usando XREAD com bloqueio.
        pass
```

### 3. Memory Service

**Responsabilidade**: Fornecer uma memória persistente e pesquisável para os agentes.

**Implementação Técnica**:
- **Classe Principal**: `nexus.memory.service.MemoryService`
- **Tecnologia Subjacente**: **ChromaDB**. Um banco de dados vetorial open-source.
    - **Por que um banco de dados vetorial?** Permite a busca por similaridade semântica, em vez de palavras-chave, o que é crucial para entender o contexto.
- **Processo**: Quando uma memória é armazenada, seu conteúdo é convertido em um *embedding* (vetor numérico) usando um modelo de IA (ex: `text-embedding-ada-002` da OpenAI) e então armazenado no ChromaDB.

### 4. MCP Gateway

**Responsabilidade**: Interface segura e padronizada para o uso de ferramentas externas.

**Implementação Técnica**:
- **Classe Principal**: `nexus.tools.gateway.MCPGateway`
- **Padrão**: Implementa o **Model Context Protocol**.
- **Funcionalidades**: Descoberta de ferramentas, validação de permissões, execução e auditoria.

---

## Fluxo de Vida de uma Tarefa

Compreender o fluxo completo de uma tarefa é essencial para entender a arquitetura em ação.

```mermaid
sequenceDiagram
    participant User
    participant CLI/API
    participant Orchestrator
    participant A2ABus
    participant ResearchAgent
    participant AnalysisAgent
    participant CoCService

    User->>CLI/API: nexus execute "Analisar PETR4"
    CLI/API->>Orchestrator: execute_task(prompt)
    
    Orchestrator->>Orchestrator: 1. Decompor Tarefa (LLM)
    Orchestrator->>CoCService: log_plan(plan)
    
    Orchestrator->>A2ABus: 2. Delegar Sub-tarefa 1 (Pesquisa)
    A2ABus->>ResearchAgent: (via Redis Stream)
    
    ResearchAgent->>ResearchAgent: Executar pesquisa (ex: API financeira)
    ResearchAgent->>A2ABus: Resultado da Pesquisa
    A2ABus->>Orchestrator: (via canal de resposta)
    Orchestrator->>CoCService: log_subtask_result(result)

    Orchestrator->>A2ABus: 3. Delegar Sub-tarefa 2 (Análise)
    A2ABus->>AnalysisAgent: (com dados da pesquisa)

    AnalysisAgent->>AnalysisAgent: Executar análise estatística
    AnalysisAgent->>A2ABus: Resultado da Análise
    A2ABus->>Orchestrator: (via canal de resposta)
    Orchestrator->>CoCService: log_subtask_result(result)

    Orchestrator->>Orchestrator: 4. Sintetizar Resultados (LLM)
    Orchestrator->>CoCService: log_final_result(final_result)

    Orchestrator->>CLI/API: Retornar resultado final
    CLI/API->>User: Exibir resposta formatada
```

**Por que este fluxo é robusto?**
- **Assíncrono**: Enquanto o `ResearchAgent` trabalha, o `Orchestrator` pode planejar outras tarefas.
- **Auditável**: Cada passo é registrado no `CoCService`.
- **Resiliente**: Se o `AnalysisAgent` falhar, o `Orchestrator` pode acionar um padrão de *Fallback Cascade* (ex: delegar para outro agente ou tentar com parâmetros simplificados).

---

## Arquitetura de Dados

O Nexus utiliza diferentes bancos de dados, cada um otimizado para sua finalidade específica, seguindo o princípio de **Poliglot Persistence**.

| Serviço | Banco de Dados | Tecnologia | Por Que Esta Escolha? |
| :--- | :--- | :--- | :--- |
| **Chain-of-Custody** | Banco de Dados Relacional | **PostgreSQL** | Necessidade de transações **ACID** para garantir a integridade e imutabilidade da cadeia de auditoria. A estrutura relacional é ideal para consultas complexas sobre o histórico de execuções. |
| **Comunicação A2A** | Banco de Dados In-Memory | **Redis** | Performance extremamente alta para mensageria em tempo real. As estruturas de dados versáteis (Streams, Pub/Sub, Hashes) são perfeitas para os diferentes padrões de comunicação necessários. |
| **Memory Service** | Banco de Dados Vetorial | **ChromaDB** | Otimizado para busca de alta performance por similaridade de vetores (embeddings), que é o core da memória semântica. Permite consultas ricas com metadados. |

### Schema do Chain-of-Custody (PostgreSQL)

```sql
-- Tabela principal de entradas da cadeia de custódia
CREATE TABLE coc_entries (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(255) NOT NULL,
    entry_order INT NOT NULL,
    agent_name VARCHAR(100) NOT NULL,
    action_type VARCHAR(50) NOT NULL,
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    reasoning TEXT, -- O "porquê" da decisão do agente
    context JSONB, -- O estado do mundo que o agente viu
    result JSONB, -- O resultado da ação
    execution_time_ms INT,
    previous_hash VARCHAR(64), -- Link para a entrada anterior
    current_hash VARCHAR(64) UNIQUE NOT NULL, -- Hash desta entrada
    
    UNIQUE(task_id, entry_order)
);

-- Tabela para armazenar os planos de execução
CREATE TABLE execution_plans (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(255) UNIQUE NOT NULL,
    plan_dag JSONB NOT NULL, -- Grafo de execução em formato JSON
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

**Por que `JSONB`?** Oferece flexibilidade para armazenar estruturas complexas (contexto, resultados, planos) e permite indexação e consulta eficientes dentro do JSON.

---

## Arquitetura de Observabilidade

**Problema**: Em um sistema distribuído, como entender o que está acontecendo, diagnosticar problemas e monitorar a performance?

**Solução**: Uma pilha de observabilidade completa, baseada nos **três pilares**: Logs, Métricas e Traces.

```mermaid
graph TD
    subgraph "Nexus Application"
        CoreEngine
        Agents
    end

    subgraph "Coleta"
        OTEL_Collector[OpenTelemetry Collector]
    end

    subgraph "Armazenamento & Visualização"
        Prometheus[(Prometheus)]
        Loki[(Loki)]
        Tempo[(Tempo)]
        Grafana[Grafana]
    end

    CoreEngine -- "Métricas, Logs, Traces" --> OTEL_Collector
    Agents -- "Métricas, Logs, Traces" --> OTEL_Collector

    OTEL_Collector -- "Métricas" --> Prometheus
    OTEL_Collector -- "Logs" --> Loki
    OTEL_Collector -- "Traces" --> Tempo

    Grafana -- "Query" --> Prometheus
    Grafana -- "Query" --> Loki
    Grafana -- "Query" --> Tempo
```

1.  **Logs Estruturados**: Todas as saídas de log são em formato JSON, contendo IDs de correlação (como `task_id` e `agent_id`).
    - **Por quê?** Permite filtrar e pesquisar logs de forma eficiente em ferramentas como o Loki ou Splunk.

2.  **Métricas**: O sistema expõe métricas no formato Prometheus.
    - **Exemplos**: `nexus_tasks_executed_total`, `nexus_agent_execution_time_seconds`, `nexus_a2a_messages_sent_total`.
    - **Por quê?** Permite criar alertas e dashboards para monitorar a saúde e a performance do sistema em tempo real.

3.  **Tracing Distribuído**: Usamos o padrão **OpenTelemetry** para propagar o contexto de trace através de todas as chamadas, desde a API até os agentes e bancos de dados.
    - **Por quê?** Permite visualizar o ciclo de vida completo de uma requisição, identificando gargalos e entendendo a interação entre os componentes.

---

**Esta documentação fornece uma visão aprofundada da arquitetura técnica do Nexus AI Engine 2.0. Ela foi projetada para ser robusta, escalável e observável, aplicando as melhores práticas de engenharia de software a sistemas de IA.**
IA.**

