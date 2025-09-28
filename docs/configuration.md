# Guia de Configuração do Nexus AI Engine

Este guia detalha como configurar todos os aspectos do Nexus AI Engine, desde a configuração inicial até a personalização avançada de agentes, conectores e ferramentas.

## Estrutura de Configuração

A configuração do Nexus é gerenciada principalmente através de dois arquivos:

1.  **`config.yaml`**: O arquivo principal que define a estrutura do seu sistema multi-agente, incluindo agentes, conectores e configurações gerais.
2.  **`.env`**: Um arquivo para armazenar segredos, como chaves de API e tokens, de forma segura e fora do controle de versão.

## 1. Arquivo de Configuração Principal (`config.yaml`)

Este arquivo é o coração do seu projeto Nexus. Ele é escrito em YAML para ser legível e fácil de editar.

### Estrutura Geral

```yaml
version: "1.0"

# Configuração dos conectores de IA
connectors:
  # ... (veja a seção de conectores)

# Diretório onde as ferramentas personalizadas estão localizadas
tools_directory: "./tools"

# Configuração de logging
logging:
  level: INFO
  file: "logs/nexus.log"

# Definição dos agentes
agents:
  # ... (veja a seção de agentes)

# Configuração específica das ferramentas (opcional)
tools_config:
  # ... (veja a seção de ferramentas)
```

### Seção `connectors`

Esta seção define os provedores de IA que seus agentes podem usar.

```yaml
connectors:
  # Conector para a API da OpenAI
  openai:
    type: openai
    api_key: "${OPENAI_API_KEY}"  # Carrega da variável de ambiente
    default_model: "gpt-4o"

  # Conector para modelos locais via Ollama
  ollama:
    type: ollama
    base_url: "${OLLAMA_BASE_URL:-http://localhost:11434}" # Usa valor padrão se a variável não existir
    default_model: "llama3"
```

-   **`type`**: O nome do conector (deve corresponder a um conector registrado).
-   **`api_key`**: Exemplo de como carregar um segredo do arquivo `.env`. A sintaxe `${VAR_NAME}` é usada para isso.
-   **`default_model`**: O modelo padrão a ser usado por este conector se nenhum for especificado pelo agente.

### Seção `agents`

Esta é uma lista onde você define cada um dos seus agentes de IA.

```yaml
agents:
  - name: "assistant"
    description: "Um assistente geral para tarefas cotidianas."
    prompt: "Você é um assistente prestativo, amigável e eficiente. Responda de forma clara e concisa."
    connector: openai
    model: "gpt-4o-mini"
    tools: [] # Este agente não usa ferramentas

  - name: "project_manager"
    description: "Um gerente de projetos que analisa dados do Jira e GitLab."
    prompt: |
      Você é um gerente de projetos sênior especializado em metodologias ágeis.
      Sua função é analisar dados de ferramentas de desenvolvimento para fornecer insights sobre o progresso dos projetos.
      Use as ferramentas disponíveis para buscar dados e criar visualizações.
    connector: openai
    model: "gpt-4o"
    tools:
      - jira_reader
      - gitlab_reader
      - chart_generator
```

-   **`name`**: Um identificador único para o agente.
-   **`description`**: Uma breve descrição da especialidade do agente. Usado pelo orquestrador para selecionar o agente correto.
-   **`prompt`**: As instruções que definem a persona e o comportamento do agente. Pode ser uma string de múltiplas linhas.
-   **`connector`**: O nome do conector (definido na seção `connectors`) que este agente usará.
-   **`model`**: (Opcional) O modelo específico a ser usado. Se omitido, o `default_model` do conector será usado.
-   **`tools`**: Uma lista dos nomes das ferramentas que este agente tem permissão para usar.

### Seção `tools_config` (Opcional)

Esta seção permite que você forneça configurações específicas para suas ferramentas, centralizando a configuração em vez de passá-la em cada chamada.

```yaml
tools_config:
  jira_reader:
    jira_url: "${JIRA_URL}"
    username: "${JIRA_USERNAME}"
    api_token: "${JIRA_API_TOKEN}"

  chart_generator:
    output_dir: "./outputs/charts"
    default_style: "seaborn-v0_8-darkgrid"
```

-   O nome de cada entrada deve corresponder ao nome da ferramenta (o nome do diretório em `tools/`).
-   Os parâmetros aqui definidos são passados para o construtor da classe da ferramenta.

## 2. Arquivo de Segredos (`.env`)

Para manter suas chaves de API e outras informações sensíveis seguras, use um arquivo `.env` na raiz do seu projeto. **Nunca adicione este arquivo ao seu controle de versão (Git)**.

O arquivo `.env.example` serve como um template.

```bash
# .env

# Chave de API da OpenAI
OPENAI_API_KEY="sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"

# URL da sua instância do Jira
JIRA_URL="https://sua-empresa.atlassian.net"
JIRA_USERNAME="seu-email@empresa.com"
JIRA_API_TOKEN="seu-token-do-jira"

# Token de acesso pessoal do GitLab
GITLAB_TOKEN="glpat-xxxxxxxxxxxxxxxxxxxx"
```

O `ConfigManager` carregará automaticamente essas variáveis e as substituirá nos locais marcados com `${VAR_NAME}` no `config.yaml`.

## 3. Configuração de Logging (`logging`)

A seção `logging` no `config.yaml` controla como os logs são gravados.

```yaml
logging:
  level: INFO  # Níveis: DEBUG, INFO, WARNING, ERROR, CRITICAL
  file: "logs/nexus.log" # Caminho para o arquivo de log
```

-   **`level`**: O nível mínimo de severidade para registrar. `DEBUG` é o mais verboso, ideal para desenvolvimento. `INFO` é recomendado para produção.
-   **`file`**: O arquivo onde os logs serão salvos. Se omitido, os logs serão exibidos apenas no console.

## Validação da Configuração

Após fazer alterações na sua configuração, é uma boa prática validá-la usando a CLI:

```bash
python main.py config validate
```

Este comando verificará a sintaxe do `config.yaml`, a presença de campos obrigatórios e tentará carregar as variáveis de ambiente, alertando sobre possíveis erros antes de executar o sistema.

## Casos de Uso Avançados

### Usando Múltiplos Conectores

Você pode ter agentes usando diferentes provedores de IA simultaneamente. Por exemplo, um agente pode usar o `gpt-4o` para tarefas complexas, enquanto outro usa um modelo `llama3` local para tarefas mais simples e rápidas.

```yaml
agents:
  - name: "creative_writer"
    prompt: "Você é um escritor criativo..."
    connector: openai
    model: "gpt-4o"

  - name: "code_formatter"
    prompt: "Você é um formatador de código..."
    connector: ollama
    model: "codellama"
```

### Herança de Configuração (Em Desenvolvimento)

Versões futuras podem incluir a capacidade de definir templates de agentes ou configurações globais para herança, reduzindo a duplicação.

### Carregamento Dinâmico de Configuração

O `ConfigManager` pode ser estendido para carregar configurações de outras fontes, como um banco de dados ou um serviço de configuração remota, para ambientes de produção mais complexos.

