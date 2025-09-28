# Nexus AI Engine: Framework Universal de IA Multi-Agente

<div align="center">

![Nexus AI Engine](https://img.shields.io/badge/Nexus-AI%20Engine-blue?style=for-the-badge&logo=robot)

**Framework universal para construir ecossistemas de IA multi-agente especializados**

[![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square&logo=python)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Production%20Ready-success?style=flat-square)]()

[🚀 Início Rápido](#início-rápido) • [📖 Documentação](#documentação) • [🎯 Casos de Uso](#casos-de-uso) • [🛠️ Configuração](#configuração)

</div>

## 🎯 Visão Geral

O **Nexus AI Engine** é um framework de código aberto em Python para construir, gerenciar e implantar sistemas de IA multi-agente. Ele permite que você crie um ecossistema de agentes de IA especializados, cada um com sua própria persona, habilidades e ferramentas, que podem colaborar para resolver tarefas complexas.

**Seja para analisar dados, gerenciar projetos, automatizar fluxos de trabalho, assessoria financeira, consultoria jurídica ou atuar como um conselheiro especializado**, o Nexus fornece a estrutura agnóstica para construir a solução de IA que você precisa.

### ✨ Principais Características

- 🤖 **Arquitetura Multi-Agente**: Crie equipes de agentes de IA que trabalham juntos, cada um contribuindo com sua especialidade
- 🧠 **Sistema de Memória Avançado**: Contexto persistente e aprendizado evolutivo entre sessões
- 🔌 **Suporte a MCPs**: Integração com bases de conhecimento externas via Model Context Protocol
- 🛠️ **Sistema de Ferramentas Modular**: Estenda as capacidades conectando a APIs, bancos de dados, sistemas externos
- 👤 **Personas Configuráveis**: Defina comportamento, regras e especialidade através de prompts personalizáveis
- 🔗 **Conectores de IA Flexíveis**: Integre com OpenAI, Ollama, Anthropic e outros provedores
- 🌐 **Interface Web Profissional**: Dashboard interativo para monitoramento e controle
- 📊 **CLI Completa**: Interface de linha de comando para automação e scripts
- 🏗️ **Arquitetura Extensível**: Projetada para ser facilmente adaptada a diversos domínios

## 🏗️ Arquitetura Universal

```mermaid
graph TB
    UI[Interface Web/CLI] --> Orchestrator[Orquestrador Central]
    Orchestrator --> Memory[Sistema de Memória]
    Orchestrator --> Agent1[Agente Especializado 1]
    Orchestrator --> Agent2[Agente Especializado 2]
    Orchestrator --> Agent3[Agente Especializado N]
    
    Agent1 --> Tools1[Ferramentas Específicas]
    Agent2 --> Tools2[Ferramentas Específicas]
    Agent3 --> Tools3[Ferramentas Específicas]
    
    Tools1 --> MCP1[Fonte de Dados 1]
    Tools2 --> MCP2[Fonte de Dados 2]
    Tools3 --> MCP3[Fonte de Dados N]
    
    Memory --> VectorDB[(Base Vetorial)]
    
    subgraph "Conectores IA"
        OpenAI[OpenAI]
        Ollama[Ollama]
        Anthropic[Anthropic]
    end
    
    Agent1 --> OpenAI
    Agent2 --> Ollama
    Agent3 --> Anthropic
```

## 🚀 Início Rápido

### Pré-requisitos

- Python 3.11+
- Node.js 18+ (para interface web)
- Chaves de API dos provedores de IA desejados

### Instalação

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/nexus-ai-engine.git
cd nexus-ai-engine

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Configure as variáveis de ambiente
cp .env.example .env
# Edite o arquivo .env com suas chaves de API

# 4. Inicialize o projeto
python main.py init

# 5. Execute uma configuração de exemplo
python main.py --config examples/basic_config.yaml
```

### Interface Web

```bash
# Em um terminal separado
cd nexus-web
npm install
npm run dev
```

Acesse: `http://localhost:5174`

## 📖 Documentação

### Guias Principais

- 🏗️ [**Arquitetura do Sistema**](docs/architecture.md) - Entendendo os componentes internos
- ⚙️ [**Configuração Avançada**](docs/configuration.md) - Personalizando agentes e ferramentas
- 🔌 [**Integração MCP**](docs/mcp_integration_guide.md) - Conectando bases de conhecimento externas
- 🛠️ [**Criando Ferramentas**](tools/README.md) - Desenvolvendo tools personalizadas

### Casos de Uso Especializados

- 💼 [**Assessoria Financeira**](docs/use_cases/financial_advisory_guide.md) - Time completo de analistas financeiros
- 📊 [**Gerenciamento de Projetos**](docs/use_cases/project_management_guide.md) - PM automatizado com dados do Jira/GitLab
- ⚖️ [**Consultoria Jurídica**](docs/use_cases/legal_consulting_guide.md) - Assistente jurídico especializado
- 🎓 [**Educação e Treinamento**](docs/use_cases/education_guide.md) - Professores virtuais especializados

### Exemplos de Configuração

- [**Configuração Básica**](examples/basic_config.yaml) - Agente assistente simples
- [**Gerente de Projetos**](examples/project_manager_config.yaml) - Análise de projetos e dados
- [**Assessoria Financeira**](examples/financial_advisory_config.yaml) - Time de analistas financeiros
- [**Consultoria Jurídica**](examples/legal_consulting_config.yaml) - Assistente jurídico completo

## 🎯 Casos de Uso

### 💼 Assessoria Financeira

```yaml
# Exemplo: Time de analistas financeiros
agents:
  - name: "Analista de Mercado"
    persona_prompt: "Especialista em análise macroeconômica..."
    tools: ["market_analyzer", "report_generator"]
    mcp_access: ["b3_data", "economic_indicators"]
    
  - name: "Gestor de Carteira"
    persona_prompt: "Gestor quantitativo focado em otimização..."
    tools: ["portfolio_analyzer", "risk_calculator"]
```

### 📊 Gerenciamento de Projetos

```yaml
# Exemplo: PM automatizado
agents:
  - name: "Project Manager"
    persona_prompt: "Gerente de projetos experiente..."
    tools: ["jira_reader", "gitlab_reader", "report_generator"]
    mcp_access: ["project_docs", "team_metrics"]
```

### ⚖️ Consultoria Jurídica

```yaml
# Exemplo: Assistente jurídico
agents:
  - name: "Consultor Jurídico"
    persona_prompt: "Advogado especialista em direito empresarial..."
    tools: ["legal_research", "document_analyzer"]
    mcp_access: ["legal_database", "jurisprudence"]
```

### 🎓 Educação Personalizada

```yaml
# Exemplo: Professores especializados
agents:
  - name: "Professor de Inglês"
    persona_prompt: "Professor nativo especializado..."
    tools: ["pdf_reader", "quiz_generator"]
    mcp_access: ["curriculum_materials"]
```

## 🛠️ Configuração

### Estrutura Universal de Configuração

```yaml
# config.yaml
version: 1.0

# Sistema de memória (opcional)
memory:
  enabled: true
  provider: vector_db  # ou local_json
  
# Servidores MCP (opcional)
mcp_servers:
  - name: "data_source_1"
    url: "https://api.example.com/mcp/v1"
    auth_type: "api_key"
    
# Agentes (obrigatório)
agents:
  - name: "Seu Agente"
    persona_prompt: "Definição da persona e especialidade..."
    llm_connector: "openai_gpt4_turbo"
    tools: ["tool1", "tool2"]  # opcional
    mcp_access: ["server1"]    # opcional

# Orquestração (opcional)
orchestration:
  - task: "nome_da_tarefa"
    description: "Descrição da tarefa complexa"
    initial_agent: "Agente Inicial"
    flow: [...]  # Fluxo de colaboração
```

### Conectores de IA Suportados

| Provedor | Modelos | Status |
|----------|---------|--------|
| **OpenAI** | GPT-4, GPT-3.5, GPT-4o | ✅ Completo |
| **Ollama** | Llama, CodeLlama, Mistral, etc. | ✅ Completo |
| **Anthropic** | Claude 3.5, Claude 3 | 🔄 Em desenvolvimento |
| **Google** | Gemini Pro, Gemini Ultra | 🔄 Planejado |

### Ferramentas Disponíveis

#### Ferramentas Genéricas
| Ferramenta | Descrição | Casos de Uso |
|------------|-----------|--------------|
| `jira_reader` | Integração com Jira | Gestão de projetos, análise de issues |
| `gitlab_reader` | Integração com GitLab | Análise de código, pipelines |
| `chart_generator` | Geração de gráficos | Visualização de dados |
| `pdf_generator` | Geração de relatórios PDF | Documentação, relatórios |

#### Ferramentas Especializadas (Exemplos)
| Ferramenta | Descrição | Domínio |
|------------|-----------|---------|
| `market_analyzer` | Análise de mercado financeiro | Finanças |
| `portfolio_analyzer` | Análise de carteiras | Finanças |
| `financial_coach` | Coaching financeiro | Finanças |
| `legal_research` | Pesquisa jurídica | Jurídico |
| `case_analyzer` | Análise de casos | Jurídico |

## 🔧 Desenvolvimento

### Estrutura do Projeto

```
nexus-ai-engine/
├── nexus/                   # Core do sistema
│   ├── agent.py            # Classe Agent
│   ├── orchestrator.py     # Orquestrador central
│   ├── memory.py           # Sistema de memória
│   ├── mcp_integration.py  # Integração MCP
│   └── connectors/         # Conectores de IA
├── tools/                  # Ferramentas modulares
│   ├── generic/            # Ferramentas genéricas
│   └── specialized/        # Ferramentas especializadas
├── nexus-web/             # Interface web React
├── docs/                  # Documentação
│   ├── use_cases/         # Guias por domínio
│   └── ...
├── examples/              # Exemplos de configuração
└── tests/                 # Testes automatizados
```

### Criando Novas Ferramentas

```python
# tools/minha_ferramenta/tool.py
from nexus.tools.base_tool import BaseTool

class MinhaFerramenta(BaseTool):
    def __init__(self, **config):
        super().__init__(**config)
        self.name = "minha_ferramenta"
        self.description = "Descrição da ferramenta"
        
    def execute(self, action: str, **kwargs):
        # Implementar lógica da ferramenta
        return {"success": True, "result": "..."}
        
    def get_parameters_schema(self):
        # Definir schema de parâmetros
        return {...}
```

### Executando Testes

```bash
# Testes unitários
python -m pytest tests/

# Testes de integração
python -m pytest tests/integration/

# Cobertura de código
python -m pytest --cov=nexus tests/
```

## 🌟 Exemplos Práticos

### Executar Tarefa Simples

```bash
# Via CLI
python main.py task "Analise os dados do projeto X"

# Com agente específico
python main.py agent run "Project Manager" --interactive
```

### Chat com Agente

```bash
# Conversar com agente
python main.py chat --agent "Consultor Jurídico" \
  --message "Preciso analisar este contrato"
```

### Executar Fluxo Complexo

```bash
# Executar orquestração
python main.py run-task --task analise_completa_projeto \
  --input '{"project_id": "PROJ_001"}'
```