# Nexus AI Engine 2.0

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Tests](https://img.shields.io/badge/tests-pytest-green.svg)](https://pytest.org/)

**Sistema Multi-Agente Avançado para Automação Inteligente**

O Nexus AI Engine 2.0 é um framework de próxima geração para sistemas multi-agente, projetado para orquestrar tarefas complexas através da colaboração inteligente entre agentes especializados. Com arquitetura modular, padrões de design avançados e infraestrutura robusta, o Nexus oferece uma plataforma completa para automação inteligente em qualquer domínio.

## 🚀 Características Principais

### **Arquitetura Multi-Agente Avançada**
- **OrchestratorAgent**: Agente central que decompõe tarefas complexas e coordena a execução
- **Comunicação A2A (Agent-to-Agent)**: Barramento de comunicação assíncrona baseado em Redis
- **Descoberta Dinâmica**: Agentes se registram e descobrem uns aos outros automaticamente
- **Especialização**: Cada agente possui capacidades e ferramentas específicas

### **Padrões de Design Sofisticados**
- **Chain-of-Custody**: Rastreamento completo e auditável de todas as decisões e ações
- **Debate-Consensus**: Múltiplos agentes debatem para chegar a decisões mais robustas
- **Fallback Cascade**: Sistema hierárquico de recuperação de falhas com múltiplas estratégias

### **Memória Persistente e Inteligente**
- **Memória Vetorial**: Armazenamento semântico usando ChromaDB
- **Tipos de Memória**: Suporte a memória episódica, semântica, de curto e longo prazo
- **Aprendizado Contínuo**: Agentes aprendem com interações passadas
- **Compressão de Contexto**: Otimização automática para LLMs

### **Gateway de Ferramentas (MCP)**
- **Model Context Protocol**: Integração padronizada com ferramentas externas
- **Controle de Acesso**: Sistema granular de permissões e auditoria
- **Descoberta Automática**: Ferramentas são descobertas e registradas dinamicamente
- **Extensibilidade**: Fácil adição de novas ferramentas e integrações

### **Interfaces Profissionais**
- **CLI Avançada**: Interface de linha de comando rica com comandos interativos
- **API RESTful**: API completa para integração programática
- **Observabilidade**: Métricas, logs e traces com OpenTelemetry, Prometheus e Grafana

## 📋 Pré-requisitos

- **Python 3.11+**
- **Docker & Docker Compose**
- **Git**

## 🛠️ Instalação e Configuração

### 1. Clonar o Repositório

```bash
git clone https://github.com/your-org/nexus-ai-engine-2.0.git
cd nexus-ai-engine-2.0
```

### 2. Configurar Ambiente Virtual

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows
```

### 3. Instalar Dependências

```bash
pip install -e .
```

### 4. Configurar Variáveis de Ambiente

```bash
cp .env.example .env
# Edite o arquivo .env com suas configurações
```

**Variáveis essenciais:**
```bash
OPENAI_API_KEY=sk-your-key-here
NEXUS_ENV=development
```

### 5. Iniciar Infraestrutura

```bash
docker-compose up -d
```

Isso iniciará:
- **PostgreSQL**: Para Chain-of-Custody
- **Redis**: Para comunicação A2A
- **ChromaDB**: Para memória vetorial
- **Prometheus/Grafana**: Para observabilidade

### 6. Verificar Instalação

```bash
nexus status
```

## 🎯 Uso Rápido

### Executar uma Tarefa Simples

```bash
nexus execute "Analise as tendências do mercado de ações brasileiro em 2024"
```

### Usar a API

```bash
# Iniciar servidor API
nexus-api

# Em outro terminal, fazer uma requisição
curl -X POST "http://localhost:8000/tasks/execute" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Qual é a situação atual do mercado de criptomoedas?",
    "context": {"analysis_depth": "detailed"}
  }'
```

### Rastrear Execução

```bash
nexus trace task <task-id>
```

## 📁 Estrutura do Projeto

```
nexus-ai-engine-2.0/
├── src/                          # Código fonte principal
│   └── nexus/                    # Core do framework
│       ├── core/                 # Componentes centrais
│       │   ├── config.py         # Gerenciamento de configuração
│       │   └── orchestrator.py   # OrchestratorAgent
│       ├── agents/               # Agentes especializados
│       │   └── base.py           # Classe base para agentes
│       ├── communication/        # Sistema de comunicação
│       │   └── a2a_bus.py        # Barramento A2A
│       ├── memory/               # Serviço de memória
│       │   └── service.py        # Memory Service
│       ├── tools/                # Ferramentas e integrações
│       │   └── gateway.py        # Gateway MCP
│       ├── patterns/             # Padrões de design avançados
│       │   ├── chain_of_custody.py
│       │   ├── debate_consensus.py
│       │   └── fallback_cascade.py
│       ├── cli/                  # Interface CLI
│       │   └── main.py           # CLI principal
│       └── api/                  # API RESTful
│           └── main.py           # API principal
├── tests/                        # Testes automatizados
├── docs/                         # Documentação
├── examples/                     # Exemplos de uso
├── docker/                       # Configurações Docker
├── docker-compose.yml            # Infraestrutura
├── pyproject.toml               # Configuração do projeto
└── README.md                    # Este arquivo
```

## 🏗️ Arquitetura

```mermaid
graph TD
    subgraph "Interfaces"
        CLI[CLI Avançada]
        API[API RESTful]
    end

    subgraph "Core"
        Orchestrator[OrchestratorAgent]
        A2ABus[Barramento A2A]
        Memory[Serviço de Memória]
        MCP[Gateway MCP]
        CoC[Chain-of-Custody]
    end

    subgraph "Agentes"
        Research[Agente de Pesquisa]
        Analysis[Agente de Análise]
        Code[Agente de Código]
        Synthesis[Agente de Síntese]
    end

    subgraph "Infraestrutura"
        Redis[(Redis)]
        Postgres[(PostgreSQL)]
        ChromaDB[(ChromaDB)]
        Monitoring[Observabilidade]
    end

    CLI --> Orchestrator
    API --> Orchestrator
    Orchestrator --> A2ABus
    A2ABus <--> Research
    A2ABus <--> Analysis
    A2ABus <--> Code
    A2ABus <--> Synthesis
    
    Orchestrator --> Memory
    Orchestrator --> MCP
    Orchestrator --> CoC
    
    A2ABus --> Redis
    Memory --> ChromaDB
    CoC --> Postgres
```

## 🔧 Comandos CLI Principais

```bash
# Gerenciamento do Sistema
nexus init                    # Inicializar sistema
nexus status                  # Status do sistema
nexus shutdown               # Desligar sistema

# Execução de Tarefas
nexus execute "prompt"       # Executar tarefa
nexus execute --help         # Ver opções avançadas

# Gerenciamento de Agentes
nexus agents list            # Listar agentes
nexus agents status <name>   # Status de um agente

# Gerenciamento de Memória
nexus memory search "query"  # Buscar memórias
nexus memory store "content" # Armazenar memória

# Ferramentas
nexus tools list             # Listar ferramentas
nexus tools execute <tool>   # Executar ferramenta

# Rastreamento
nexus trace task <id>        # Rastrear tarefa
nexus trace agent <name>     # Rastrear agente
```

## 📚 Documentação

### Guias Principais
- [**Arquitetura**](docs/architecture.md) - Visão detalhada da arquitetura do sistema
- [**Configuração**](docs/configuration.md) - Guia completo de configuração
- [**API Reference**](docs/api.md) - Documentação completa da API RESTful
- [**CLI Reference**](docs/cli.md) - Comandos e opções da CLI

### Exemplos Práticos
- [**Tarefa Básica**](examples/basic_task.md) - Primeiro exemplo passo a passo
- [**Debate Multi-Agente**](examples/multi_agent_debate.md) - Usando o padrão Debate-Consensus
- [**Integração de Ferramentas**](examples/tool_integration.md) - Como criar e integrar novas ferramentas
- [**Casos de Uso Avançados**](examples/advanced_use_cases.md) - Cenários complexos e soluções

### Desenvolvimento
- [**Contribuindo**](CONTRIBUTING.md) - Como contribuir para o projeto
- [**Criando Agentes**](docs/creating_agents.md) - Guia para desenvolver novos agentes
- [**Criando Ferramentas**](docs/creating_tools.md) - Como desenvolver ferramentas MCP

## 🌟 Casos de Uso

### **Análise e Pesquisa**
- Análise de mercado financeiro
- Pesquisa acadêmica automatizada
- Síntese de informações complexas
- Relatórios executivos

### **Desenvolvimento de Software**
- Geração e revisão de código
- Análise de arquitetura
- Documentação automática
- Testes automatizados

### **Consultoria e Assessoria**
- Assessoria financeira
- Consultoria jurídica
- Análise de negócios
- Planejamento estratégico

### **Automação de Processos**
- Workflows complexos
- Integração de sistemas
- Processamento de dados
- Tomada de decisões automatizada

## 🔒 Segurança e Compliance

- **Auditoria Completa**: Todas as ações são registradas na Chain-of-Custody
- **Controle de Acesso**: Sistema granular de permissões para ferramentas
- **Isolamento**: Agentes executam em contextos isolados
- **Criptografia**: Comunicação segura entre componentes

## 📊 Observabilidade

O Nexus inclui observabilidade completa out-of-the-box:

- **Métricas**: Prometheus para coleta de métricas de performance
- **Logs**: Logging estruturado com correlação de traces
- **Traces**: OpenTelemetry para rastreamento distribuído
- **Dashboards**: Grafana com dashboards pré-configurados

Acesse o Grafana em: `http://localhost:3000` (admin/admin)

## 🧪 Testes

```bash
# Executar todos os testes
pytest

# Testes unitários apenas
pytest tests/unit/

# Testes com cobertura
pytest --cov=src/nexus --cov-report=html

# Testes de integração
pytest tests/integration/
```

## 🤝 Contribuindo

Contribuições são bem-vindas! Por favor, leia nosso [guia de contribuição](CONTRIBUTING.md) para detalhes sobre:

- Como reportar bugs
- Como sugerir melhorias
- Padrões de código
- Processo de pull request

## 📄 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 🆘 Suporte

- **Documentação**: [docs/](docs/)
- **Issues**: [GitHub Issues](https://github.com/your-org/nexus-ai-engine-2.0/issues)
- **Discussões**: [GitHub Discussions](https://github.com/your-org/nexus-ai-engine-2.0/discussions)

## 🗺️ Roadmap

### Versão 2.1 (Q2 2024)
- [ ] Interface Web completa
- [ ] Suporte a mais LLMs (Anthropic, Cohere)
- [ ] Ferramentas de análise financeira avançadas
- [ ] Integração com Kubernetes

### Versão 2.2 (Q3 2024)
- [ ] Agentes com aprendizado por reforço
- [ ] Marketplace de ferramentas
- [ ] Suporte a workflows visuais
- [ ] Integração com cloud providers

---

**Nexus AI Engine 2.0** - Transformando a automação inteligente através da colaboração multi-agente avançada.

*Desenvolvido com ❤️ pela comunidade open source*
