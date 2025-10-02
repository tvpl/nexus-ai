
# Configuração do Nexus AI Engine 2.0

A configuração do Nexus AI Engine 2.0 é gerenciada de forma centralizada através de um arquivo `config.yml` e variáveis de ambiente, utilizando a biblioteca Pydantic para validação e gerenciamento.

## Estrutura do Arquivo de Configuração

O arquivo de configuração principal (por exemplo, `config/development.yml`) é dividido em seções que correspondem aos principais componentes do sistema.

```yaml
environment: "development"

# Configurações do Core
core:
  log_level: "INFO"
  max_concurrent_tasks: 10

# Configurações da API
api:
  host: "0.0.0.0"
  port: 8000
  enabled: true

# Configurações do Barramento de Comunicação (A2A)
communication:
  redis_url: "redis://redis:6379/0"
  agent_discovery_interval: 60 # segundos

# Configurações do Serviço de Memória
memory:
  vector_db_url: "http://chromadb:8000"
  default_collection: "nexus_memory"

# Configurações do Gateway de Ferramentas (MCP)
mcp_gateway:
  tool_discovery_path: "src/nexus/tools/available"
  permission_policy_path: "config/permissions.json"

# Configurações da Chain-of-Custody
chain_of_custody:
  database_url: "postgresql://nexus:nexus@postgres:5432/nexus_coc"

# Configurações dos Conectores de LLM
connectors:
  openai:
    api_key: "${OPENAI_API_KEY}" # Carregado de variável de ambiente
    default_model: "gpt-4-turbo"
  ollama:
    base_url: "http://ollama:11434"
    default_model: "llama3"

# Configurações dos Agentes
agents:
  - name: "research-agent"
    type: "ResearchAgent"
    enabled: true
    llm_connector: "openai"
    capabilities:
      - "web_search"
      - "data_extraction"
    tools:
      - "web_search_tool"

  - name: "code-agent"
    type: "CodeAgent"
    enabled: true
    llm_connector: "ollama"
    capabilities:
      - "code_generation"
      - "code_analysis"
    tools:
      - "file_system_tool"
```

## Carregando a Configuração

O sistema carrega a configuração da seguinte forma:

1.  **Arquivo Padrão**: Procura por `config/default.yml`.
2.  **Arquivo de Ambiente**: Mescla com um arquivo específico do ambiente (ex: `config/development.yml` ou `config/production.yml`). O ambiente é definido pela variável de ambiente `NEXUS_ENV`.
3.  **Variáveis de Ambiente**: Sobrescreve quaisquer valores com variáveis de ambiente correspondentes. Por exemplo, `NEXUS_CORE_LOG_LEVEL="DEBUG"` sobrescreverá o `log_level` na seção `core`.
4.  **Expansão de Variáveis**: Valores no formato `${VAR_NAME}` são substituídos pelas variáveis de ambiente correspondentes (ex: `api_key: "${OPENAI_API_KEY}"`).

## Seções de Configuração

### `environment`
- **Descrição**: Define o ambiente de execução (ex: `development`, `staging`, `production`).
- **Uso**: Controla qual arquivo de configuração específico do ambiente é carregado.

### `core`
- **`log_level`**: Nível de log para o sistema (`DEBUG`, `INFO`, `WARNING`, `ERROR`).
- **`max_concurrent_tasks`**: Número máximo de tarefas que o `OrchestratorAgent` pode executar simultaneamente.

### `api`
- **`host`**, **`port`**: Endereço e porta para a API RESTful.
- **`enabled`**: Se a API deve ser iniciada.

### `communication`
- **`redis_url`**: URL de conexão para o Redis, usado pelo A2A Bus.
- **`agent_discovery_interval`**: Frequência (em segundos) com que os agentes se anunciam na rede.

### `memory`
- **`vector_db_url`**: URL de conexão para o banco de dados vetorial (ChromaDB).
- **`default_collection`**: Nome da coleção padrão para armazenar memórias.

### `mcp_gateway`
- **`tool_discovery_path`**: Diretório onde o gateway procura por definições de ferramentas disponíveis.
- **`permission_policy_path`**: Caminho para o arquivo JSON que define as políticas de permissão para as ferramentas.

### `chain_of_custody`
- **`database_url`**: URL de conexão para o banco de dados PostgreSQL usado para armazenar os registros de auditoria.

### `connectors`
- **Descrição**: Define as configurações para os diferentes conectores de LLM.
- **`api_key`**: Chave de API para serviços como OpenAI. É **altamente recomendado** carregar isso de variáveis de ambiente.
- **`base_url`**: URL base para serviços auto-hospedados como Ollama.
- **`default_model`**: Modelo de linguagem padrão a ser usado pelo conector.

### `agents`
- **Descrição**: Uma lista que define a configuração de cada agente especialista no sistema.
- **`name`**: Nome único do agente.
- **`type`**: Classe do agente a ser instanciada.
- **`enabled`**: Se o agente deve ser carregado e registrado no sistema.
- **`llm_connector`**: O nome do conector de LLM a ser usado por este agente.
- **`capabilities`**: Uma lista de habilidades que o agente declara ter. Usado pelo Orchestrator para seleção de agentes.
- **`tools`**: Uma lista de ferramentas que o agente tem permissão para usar.

## Configuração do Ambiente de Desenvolvimento com Docker

O `docker-compose.yml` é a maneira mais fácil de configurar todo o ambiente de infraestrutura necessário.

```bash
# Iniciar todos os serviços de infraestrutura em background
docker-compose up -d

# Parar todos os serviços
docker-compose down

# Visualizar logs de um serviço específico
docker-compose logs -f postgres
```

Isso iniciará automaticamente:
- **PostgreSQL**: Para a Chain-of-Custody.
- **Redis**: Para o A2A Bus.
- **ChromaDB**: Para o Memory Service.
- **OTEL Collector, Prometheus, Grafana**: Para observabilidade e métricas.

Com a infraestrutura rodando, você pode iniciar o sistema Nexus localmente, que se conectará aos serviços dentro do Docker.

