# Exemplos de Uso do Nexus AI Engine

Esta seção demonstra cenários práticos de como o Nexus AI Engine pode ser usado para resolver problemas do mundo real, combinando diferentes agentes e ferramentas.

## Exemplo 1: Análise de Projetos com Jira e Geração de Relatórios

Neste cenário, queremos automatizar a criação de um relatório de status semanal para um projeto de software, buscando dados diretamente do Jira e apresentando-os em um formato visual.

### Objetivo

Gerar um relatório em PDF contendo:
1.  Um resumo do status atual do projeto.
2.  Um gráfico de pizza mostrando a distribuição de issues por status (To Do, In Progress, Done).
3.  Uma lista de issues críticas ou bloqueadas.

### Agentes e Ferramentas Envolvidas

-   **Agente**: `project_manager`
-   **Ferramentas**:
    -   `jira_reader`: Para buscar dados do Jira.
    -   `chart_generator`: Para criar o gráfico de pizza.
    -   `pdf_generator`: Para montar o relatório final em PDF (ferramenta hipotética para este exemplo).

### Configuração (`config.yaml`)

```yaml
agents:
  - name: "project_manager"
    description: "Gerente de projetos que analisa dados e cria relatórios."
    prompt: |
      Você é um PM experiente. Sua tarefa é buscar dados de projetos usando as ferramentas disponíveis,
      analisar esses dados, criar visualizações e compilar tudo em um relatório claro e conciso.
    connector: openai
    model: "gpt-4o"
    tools:
      - jira_reader
      - chart_generator
      - pdf_generator

tools_config:
  jira_reader:
    jira_url: "${JIRA_URL}"
    username: "${JIRA_USERNAME}"
    api_token: "${JIRA_API_TOKEN}"
```

### Execução da Tarefa

O usuário executa a seguinte tarefa via CLI:

```bash
python main.py task "Crie um relatório de status para o projeto 'NEXUS', incluindo um gráfico de pizza da distribuição de issues por status e uma lista de issues com prioridade 'Highest'."
```

### Fluxo de Execução Interno

1.  **Seleção do Agente**: O **Orchestrator** identifica palavras-chave como "relatório", "projeto", "Jira" e "gráfico", e seleciona o agente `project_manager`.

2.  **Primeiro Passo (Buscar Dados)**: O agente `project_manager` determina que precisa primeiro obter os dados do Jira. Ele decide usar a ferramenta `jira_reader`.
    -   **Ação do Agente**: Chama `jira_reader.execute(action="get_issues", project_key="NEXUS", max_results=200)`.

3.  **Segundo Passo (Processar Dados e Criar Gráfico)**: Com a lista de issues em mãos, o agente analisa os dados internamente para contar a quantidade de issues por status. Em seguida, ele decide criar um gráfico de pizza.
    -   **Dados Processados**: `{"To Do": 25, "In Progress": 15, "Done": 60}`.
    -   **Ação do Agente**: Chama `chart_generator.execute(chart_type="pie", data=..., title="Status das Issues - Projeto NEXUS")`.
    -   A ferramenta retorna o caminho do arquivo, ex: `outputs/charts/pie_chart_...png`.

4.  **Terceiro Passo (Identificar Issues Críticas)**: O agente filtra a lista de issues para encontrar aquelas com prioridade "Highest".

5.  **Quarto Passo (Gerar Relatório)**: O agente agora tem todas as peças: um resumo, o caminho para o gráfico e a lista de issues críticas. Ele formata essas informações em Markdown e chama a ferramenta `pdf_generator`.
    -   **Ação do Agente**: Chama `pdf_generator.execute(content="# Relatório de Status...", images=["outputs/charts/pie_chart_...png"], filename="relatorio_nexus.pdf")`.

6.  **Resposta Final**: O agente retorna a confirmação para o usuário.
    -   **Resposta**: "Relatório de status para o projeto 'NEXUS' gerado com sucesso. O arquivo foi salvo como `outputs/reports/relatorio_nexus.pdf`."

## Exemplo 2: Assistente de Programação para Análise de Código

Neste cenário, um desenvolvedor quer obter feedback sobre um arquivo de código, usando um agente especializado em revisão de código.

### Objetivo

Analisar um arquivo Python (`utils.py`), identificar possíveis melhorias, violações de boas práticas (PEP8) e sugerir refatorações.

### Agentes e Ferramentas Envolvidas

-   **Agente**: `code_reviewer`
-   **Ferramentas**:
    -   `file_reader`: Para ler o conteúdo de arquivos locais.
    -   `linter`: Uma ferramenta hipotética que executa um linter como `flake8`.

### Configuração (`config.yaml`)

```yaml
agents:
  - name: "code_reviewer"
    description: "Um especialista em Python que analisa a qualidade do código."
    prompt: |
      Você é um engenheiro de software sênior e especialista em Python. Sua função é revisar arquivos de código,
      identificar problemas de estilo, bugs potenciais e oportunidades de refatoração para melhorar a clareza e a eficiência.
      Seja específico em suas sugestões e forneça exemplos de código corrigido.
    connector: ollama
    model: "codellama:13b"
    tools:
      - file_reader
      - linter
```

### Execução da Tarefa

O desenvolvedor inicia uma sessão interativa com o agente:

```bash
python main.py agent run code_reviewer --interactive
```

**Usuário**: `Analise o arquivo 'src/utils.py' e me dê sugestões de melhoria.`

### Fluxo de Execução Interno

1.  **Primeiro Passo (Ler o Arquivo)**: O agente `code_reviewer` entende que precisa primeiro ler o conteúdo do arquivo.
    -   **Ação do Agente**: Chama `file_reader.execute(path="src/utils.py")`.

2.  **Segundo Passo (Análise com Linter)**: Com o código em mãos, o agente decide usar a ferramenta `linter` para uma análise automatizada inicial.
    -   **Ação do Agente**: Chama `linter.execute(code=...)`.
    -   A ferramenta retorna uma lista de violações do PEP8.

3.  **Terceiro Passo (Análise com LLM)**: O agente combina o código original, os resultados do linter e seu próprio prompt de persona em uma única chamada para o modelo `codellama`.

4.  **Resposta Final**: O LLM gera uma análise detalhada, que o agente formata e entrega ao usuário.
    -   **Resposta**: 
        "Analisei o arquivo `src/utils.py`. Aqui estão minhas sugestões:

        **1. Violações de Estilo (PEP8):**
        -   Linha 25: `E501 - linha muito longa (120 > 79 caracteres)`
        -   Linha 42: `W292 - sem nova linha no final do arquivo`

        **2. Sugestão de Refatoração (Função `process_data`):**
        A função `process_data` está fazendo muitas coisas. Ela pode ser dividida em funções menores e mais focadas (`load_data`, `clean_data`, `transform_data`). Isso melhora a legibilidade e a testabilidade.

        *Código Original:*
        ```python
        def process_data(file_path):
            # ... (código longo)
        ```

        *Sugestão de Refatoração:*
        ```python
        def process_data(file_path):
            data = load_data(file_path)
            cleaned_data = clean_data(data)
            return transform_data(cleaned_data)
        ```

        **3. Oportunidade de Melhoria (Uso de Type Hints):**
        Adicionar anotações de tipo (type hints) nas assinaturas das funções aumentaria a clareza e ajudaria na detecção de erros estáticos. Exemplo: `def load_data(file_path: str) -> pd.DataFrame:`
        ..."

## Exemplo 3: Orquestração de Múltiplos Agentes

Neste cenário mais avançado, uma tarefa complexa requer a colaboração de múltiplos agentes.

### Objetivo

"Pesquise as últimas notícias sobre os avanços em IA generativa, escreva um resumo dos 3 principais tópicos, crie um post para o blog da empresa sobre isso e envie uma notificação no Slack para o canal #marketing quando o rascunho estiver pronto."

### Agentes e Ferramentas Envolvidas

-   **Agente Principal**: `general_coordinator` (um agente de alto nível que pode delegar tarefas).
-   **Agentes Especializados**:
    -   `news_researcher`: Especializado em buscar notícias.
    -   `content_writer`: Especializado em escrever artigos.
    -   `social_media_poster`: Especializado em comunicação.
-   **Ferramentas**:
    -   `web_search`: Para buscar notícias.
    -   `slack_notifier`: Para enviar mensagens no Slack.

### Fluxo de Execução (Hipotético)

1.  A tarefa é recebida pelo `general_coordinator`.

2.  O `general_coordinator` quebra a tarefa em subtarefas:
    a.  Pesquisar notícias sobre IA generativa.
    b.  Escrever um resumo e um post de blog.
    c.  Enviar notificação no Slack.

3.  **Delegação 1**: O `general_coordinator` delega a subtarefa (a) para o agente `news_researcher`.

4.  O `news_researcher` usa a ferramenta `web_search` para encontrar artigos e retorna um resumo compilado para o `general_coordinator`.

5.  **Delegação 2**: O `general_coordinator` recebe o resumo e delega a subtarefa (b) para o `content_writer`, fornecendo o resumo como contexto.

6.  O `content_writer` escreve o post do blog e retorna o texto final para o `general_coordinator`.

7.  **Delegação 3**: O `general_coordinator` recebe o post e delega a subtarefa (c) para o `social_media_poster`.

8.  O `social_media_poster` usa a ferramenta `slack_notifier` para enviar a mensagem: "Olá, equipe! O rascunho do novo post sobre IA generativa está pronto para revisão."

9.  O `general_coordinator` confirma que todas as subtarefas foram concluídas e informa o usuário.

Este exemplo ilustra o poder da arquitetura multi-agente, onde a complexidade é gerenciada através da especialização e delegação, espelhando a forma como equipes humanas trabalham.

