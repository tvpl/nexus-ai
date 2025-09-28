# Arquitetura do Nexus AI Engine

## Visão Geral

O Nexus AI Engine foi projetado com uma arquitetura modular e desacoplada, permitindo alta flexibilidade, extensibilidade e manutenção. A filosofia central é separar as preocupações, permitindo que cada componente evolua de forma independente.

Os principais componentes do sistema são:

- **Orchestrator**: O núcleo que gerencia o ciclo de vida das tarefas e a colaboração entre agentes.
- **Agents**: As entidades de IA, definidas por suas personas, capacidades e ferramentas.
- **Connectors**: Abstrações para comunicação com diferentes provedores de LLM.
- **Tools**: Módulos que fornecem aos agentes habilidades para interagir com o mundo exterior.
- **Config Manager**: Gerenciador centralizado de todas as configurações.
- **Interfaces (CLI & Web)**: Pontos de entrada para interação do usuário.

O diagrama a seguir ilustra a interação entre esses componentes:

```mermaid
graph TD
    subgraph User Interfaces
        CLI[CLI]
        WebUI[Interface Web]
    end

    subgraph Nexus Core
        Orchestrator
        ConfigManager[Config Manager]
    end

    subgraph AI Components
        AgentPool[Pool de Agentes]
        Agent1[Agente 1]
        Agent2[Agente 2]
        AgentN[...]
    end

    subgraph External Integrations
        Connectors[Connectors]
        Tools[Tools]
    end

    subgraph LLM Providers
        OpenAI
        Ollama
        Anthropic[...]
    end

    subgraph External Systems
        Jira
        GitLab
        Slack
        APIs[APIs Externas]
    end

    CLI --> Orchestrator
    WebUI --> Orchestrator

    Orchestrator -- "Gerencia" --> AgentPool
    Orchestrator -- "Usa" --> ConfigManager

    AgentPool --> Agent1
    AgentPool --> Agent2
    AgentPool --> AgentN

    Agent1 -- "Usa" --> Connectors
    Agent1 -- "Usa" --> Tools
    Agent2 -- "Usa" --> Connectors
    Agent2 -- "Usa" --> Tools

    Connectors --> OpenAI
    Connectors --> Ollama
    Connectors --> Anthropic

    Tools --> Jira
    Tools --> GitLab
    Tools --> Slack
    Tools --> APIs
```

## Componentes em Detalhe

### 1. Orchestrator (`orchestrator.py`)

O **Orchestrator** é o componente central que coordena todo o fluxo de trabalho. Suas responsabilidades incluem:

- **Recebimento de Tarefas**: Aceita solicitações do usuário (via CLI ou Web UI).
- **Seleção de Agente**: Com base na descrição da tarefa e nas especialidades dos agentes configurados, ele seleciona o agente (ou a equipe de agentes) mais adequado para a tarefa. Esta seleção pode ser baseada em palavras-chave, análise semântica do prompt ou regras predefinidas.
- **Gerenciamento de Contexto**: Mantém o estado da conversa e o histórico de interações para fornecer contexto aos agentes.
- **Ciclo de Execução**: Gerencia o ciclo de "pensamento" do agente, que envolve a chamada ao LLM, a interpretação da resposta e a execução de ferramentas.
- **Colaboração entre Agentes**: Em cenários mais complexos, o orquestrador pode facilitar a comunicação entre agentes, onde um agente principal pode delegar subtarefas a agentes especializados.

### 2. Agents (`agent.py`)

Um **Agente** é uma instância de IA com uma identidade e um conjunto de habilidades. Cada agente é definido por:

- **Nome e Descrição**: Identificadores únicos e uma descrição de sua especialidade.
- **Prompt de Persona**: Um prompt detalhado que instrui o LLM sobre como ele deve se comportar, qual é sua área de conhecimento, seu tom de voz e suas responsabilidades.
- **Conector de IA**: Define qual provedor de LLM o agente usará (ex: `openai`, `ollama`).
- **Modelo**: O modelo específico do provedor a ser usado (ex: `gpt-4o`, `llama3`).
- **Ferramentas (Tools)**: Uma lista de ferramentas que o agente está autorizado a usar.

Os agentes são instanciados pelo Orchestrator com base na configuração encontrada em `config.yaml`.

### 3. Connectors (`connectors/`)

O sistema de **Connectors** abstrai a comunicação com as diferentes APIs de LLM. Isso permite que o resto do sistema interaja com qualquer provedor de IA de maneira uniforme.

- **BaseLLMConnector**: Uma classe base abstrata que define a interface comum que todos os conectores devem implementar (ex: `invoke`, `get_available_models`).
- **Conectores Específicos**: Implementações para cada provedor, como `OpenAIConnector` e `OllamaConnector`. Eles lidam com os detalhes específicos de autenticação, formatação de requisição e tratamento de resposta de cada API.
- **ConnectorRegistry**: Um registro que descobre e gerencia as classes de conectores disponíveis, facilitando a adição de novos provedores sem alterar o código principal.

### 4. Tools (`tools/`)

As **Tools** são o que dão aos agentes a capacidade de agir e interagir com o mundo real. Elas são módulos Python que encapsulam uma funcionalidade específica.

- **BaseTool**: Uma classe base que define a interface para todas as ferramentas, incluindo métodos como `execute`, `get_parameters_schema` e `test`.
- **Ferramentas Específicas**: Cada ferramenta reside em seu próprio diretório (ex: `tools/jira_reader/`) e contém a lógica para interagir com um sistema externo (uma API, um banco de dados, o sistema de arquivos, etc.).
- **ToolRegistry**: Um sistema de descoberta automática que varre o diretório `tools/`, registra todas as ferramentas válidas e as torna disponíveis para os agentes.

Essa arquitetura permite que a comunidade crie e compartilhe novas ferramentas facilmente.

### 5. Config Manager (`config.py`)

O **ConfigManager** é responsável por carregar, validar e fornecer acesso a todas as configurações do sistema.

- **Carregamento**: Carrega a configuração principal do arquivo `config.yaml`.
- **Variáveis de Ambiente**: Integra-se com variáveis de ambiente (usando um arquivo `.env`) para gerenciar segredos e chaves de API de forma segura.
- **Validação**: Garante que a configuração esteja correta e que todos os campos necessários estejam presentes.
- **Acesso Centralizado**: Fornece um ponto único de acesso à configuração para todos os outros componentes do sistema.

### 6. Interfaces de Usuário (`cli.py`, `web_ui.py`)

O Nexus oferece duas interfaces principais para interação:

- **CLI (Command-Line Interface)**: Uma interface baseada em texto, construída com `argparse`, que permite controle total sobre o sistema. É ideal para desenvolvedores, automação e uso em servidores.
- **Web UI (Web User Interface)**: Uma interface gráfica simples, construída com **Flask**, que oferece uma maneira mais visual e interativa de conversar com os agentes e monitorar o sistema. É ideal para demonstrações e usuários finais.

Ambas as interfaces interagem com o **Orchestrator**, garantindo um comportamento consistente do sistema, independentemente de como ele é acessado.

## Fluxo de uma Tarefa

1. O **Usuário** envia uma tarefa através da **CLI** ou **Web UI** (ex: `python main.py task "Crie um gráfico de pizza com o status das issues do projeto 'NEXUS' no Jira"`).

2. O **Orchestrator** recebe a tarefa.

3. O **Orchestrator** analisa a tarefa e, com base na descrição e nas especialidades dos agentes, seleciona o agente `project_manager` como o mais adequado.

4. O **Orchestrator** prepara o prompt final para o agente, combinando o prompt da persona do agente com a tarefa do usuário e o histórico da conversa.

5. O **Agente** `project_manager`, através de seu **Conector OpenAI**, envia o prompt para o modelo `gpt-4o`.

6. O **LLM** responde, indicando que precisa usar uma ferramenta para obter os dados. A resposta pode ser algo como: `{"tool": "jira_reader", "parameters": {"action": "get_issues", "project_key": "NEXUS"}}`.

7. O **Agente** interpreta a resposta e identifica a chamada da ferramenta.

8. O **Orchestrator** (ou o próprio agente) invoca a ferramenta `jira_reader` com os parâmetros fornecidos.

9. A **Tool `jira_reader`** executa sua lógica, faz uma chamada à API do Jira e retorna os dados das issues em um formato estruturado.

10. O **Agente** recebe o resultado da ferramenta. Ele então formula um novo prompt para o LLM, incluindo o resultado da ferramenta, e pede para o LLM analisar os dados e decidir o próximo passo.

11. O **LLM** responde, indicando que agora precisa da ferramenta `chart_generator` para criar o gráfico: `{"tool": "chart_generator", "parameters": {"chart_type": "pie", "data": {"To Do": 15, "In Progress": 8, "Done": 25}, "title": "Status das Issues - Projeto NEXUS"}}`.

12. O **Agente** invoca a ferramenta `chart_generator`, que usa a biblioteca `matplotlib` para criar a imagem do gráfico e salvá-la em disco.

13. A ferramenta retorna o caminho do arquivo gerado (ex: `outputs/pie_chart_20240923_103000.png`).

14. O **Agente** recebe o resultado final e formula a resposta final para o usuário, incluindo o caminho para o gráfico.

15. O **Orchestrator** entrega a resposta final ao usuário através da interface original.

Este ciclo de **Pensamento -> Ação (Ferramenta) -> Observação** é a base do funcionamento do Nexus e permite que os agentes resolvam problemas complexos de forma iterativa.

