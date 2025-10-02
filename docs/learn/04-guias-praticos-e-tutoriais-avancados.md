# Nexus AI Engine 2.0 - Guias Práticos e Tutoriais Avançados

## Sumário

1.  [**Tutorial 1: Criando um Novo Agente Especialista**](#tutorial-1-criando-um-novo-agente-especialista)
    -   *Objetivo: Aprender a estender o sistema com novas capacidades criando um `CodeReviewAgent`.*
2.  [**Tutorial 2: Desenvolvendo e Integrando uma Nova Ferramenta MCP**](#tutorial-2-desenvolvendo-e-integrando-uma-nova-ferramenta-mcp)
    -   *Objetivo: Conectar o Nexus a serviços externos criando uma `GitHubTool`.*
3.  [**Tutorial 3: Orquestração Avançada com Debate-Consensus**](#tutorial-3-orquestração-avançada-com-debate-consensus)
    -   *Objetivo: Utilizar o padrão de debate para resolver tarefas ambíguas e complexas.*
4.  [**Tutorial 4: Análise de Performance com a Pilha de Observabilidade**](#tutorial-4-análise-de-performance-com-a-pilha-de-observabilidade)
    -   *Objetivo: Aprender a monitorar, diagnosticar e otimizar o sistema usando Grafana, Prometheus e Tempo.*
5.  [**Tutorial 5: Automação de Workflows com a API RESTful**](#tutorial-5-automação-de-workflows-com-a-api-restful)
    -   *Objetivo: Integrar o Nexus em pipelines de automação usando a API.*

---

## Tutorial 1: Criando um Novo Agente Especialista

**Objetivo**: O poder do Nexus reside na sua capacidade de ser estendido. Neste tutorial, vamos criar um `CodeReviewAgent`, um agente especializado em analisar a qualidade de código-fonte.

### Passo 1: Por Que Criar um Agente Especializado?

-   **Especialização**: Um `CodeReviewAgent` pode ser treinado com prompts e ferramentas específicas para análise de código, superando em muito a capacidade de um agente genérico.
-   **Modularidade**: A lógica de revisão de código fica encapsulada, facilitando a manutenção e a evolução.
-   **Eficiência**: O `OrchestratorAgent` saberá exatamente a quem delegar tarefas de análise de código, otimizando o fluxo de trabalho.

### Passo 2: Criando a Classe do Agente

Crie um novo arquivo em `src/nexus/agents/code_review_agent.py`:

```python
# src/nexus/agents/code_review_agent.py

from nexus.agents.base import BaseAgent, AgentInfo
from nexus.communication.a2a_bus import A2ABus
from nexus.memory.service import MemoryService

class CodeReviewAgent(BaseAgent):
    """
    Um agente especializado em realizar revisões de qualidade de código.
    """
    def __init__(self, a2a_bus: A2ABus, memory_service: MemoryService):
        # Por que essas capacidades? Elas descrevem o que o agente sabe fazer.
        # O Orchestrator usará isso para delegar as tarefas corretas.
        agent_info = AgentInfo(
            name="code-review-agent",
            type="CodeReviewAgent",
            capabilities=[
                "code_quality_analysis",
                "best_practice_validation",
                "security_vulnerability_check",
                "performance_bottleneck_detection"
            ],
            tools=["static_analysis_tool", "dependency_checker_tool"] # Ferramentas que ele pode usar
        )
        super().__init__(agent_info, a2a_bus, memory_service)

    async def handle_task(self, task: dict) -> dict:
        """Ponto de entrada para o processamento de uma tarefa de revisão de código."""
        code_snippet = task.get("content")
        if not code_snippet:
            return {"error": "Nenhum trecho de código fornecido."}

        # Por que um prompt tão detalhado? Para guiar o LLM a agir como um especialista,
        # focando em aspectos específicos e produzindo um resultado estruturado.
        prompt = f"""
        Você é um engenheiro de software sênior especializado em revisão de código.
        Analise o seguinte trecho de código em busca de problemas de qualidade, performance,
        segurança e conformidade com boas práticas. Forneça sua análise em formato JSON.

        Código:
        ```
        {code_snippet}
        ```

        Responda com um objeto JSON contendo as seguintes chaves:
        - "quality_score": Um número de 0 a 10.
        - "summary": Um resumo geral da sua análise.
        - "issues": Uma lista de objetos, onde cada objeto contém "line", "severity" e "description".
        """

        # Aqui, você chamaria o LLM para obter a análise.
        # Para simplificar, vamos simular a resposta.
        # llm_response = await self.llm_provider.generate(prompt)
        simulated_response = {
            "quality_score": 7.5,
            "summary": "O código é funcional, mas pode ser melhorado em termos de legibilidade e segurança.",
            "issues": [
                {"line": 5, "severity": "Medium", "description": "A variável 'x' tem um nome pouco descritivo."},
                {"line": 12, "severity": "High", "description": "Possível vulnerabilidade de SQL Injection."}
            ]
        }

        return simulated_response
```

### Passo 3: Registrando o Novo Agente

Para que o sistema reconheça o novo agente, precisamos adicioná-lo ao ponto de entrada onde os agentes são instanciados. Em uma implementação real, isso seria feito através de um sistema de plugins, mas para este tutorial, vamos adicioná-lo em `src/nexus/main.py` (ou onde seus agentes são iniciados).

### Passo 4: Usando o Novo Agente

Agora, podemos executar uma tarefa que será automaticamente delegada ao nosso novo agente.

```bash
# A CLI do Nexus
nexus execute "Faça uma revisão de qualidade no seguinte código Python: [código aqui]"
```

**O que acontece nos bastidores?**
1.  O `OrchestratorAgent` recebe o prompt.
2.  Ele analisa o prompt e entende que se trata de uma "revisão de qualidade de código".
3.  Ele consulta o A2A Bus por agentes com a capacidade `code_quality_analysis`.
4.  Ele encontra o `code-review-agent`.
5.  Ele delega a tarefa para o `code-review-agent`, que executa a lógica que definimos.

---

## Tutorial 2: Desenvolvendo e Integrando uma Nova Ferramenta MCP

**Objetivo**: Agentes são poderosos, mas precisam de acesso ao mundo exterior. Vamos criar uma `GitHubTool` para permitir que os agentes interajam com repositórios do GitHub.

### Passo 1: Por Que Usar o MCP Gateway?

-   **Segurança**: O Gateway centraliza o controle de acesso. Um agente não pode usar uma ferramenta sem permissão.
-   **Padronização**: Todas as ferramentas seguem a mesma interface (`MCPTool`), facilitando a integração.
-   **Auditoria**: Todas as chamadas de ferramentas são registradas, fornecendo um rastro completo de auditoria.

### Passo 2: Criando a Classe da Ferramenta

Crie um novo arquivo em `src/nexus/tools/github_tool.py`:

```python
# src/nexus/tools/github_tool.py

import requests
from nexus.tools.base import MCPTool, MCPToolInfo

class GitHubTool(MCPTool):
    """
    Uma ferramenta para interagir com a API do GitHub.
    """
    def get_info(self) -> MCPToolInfo:
        # Por que essa informação? Para que o Gateway e os agentes saibam
        # o que a ferramenta faz, quais ações ela suporta e o que é necessário para usá-la.
        return MCPToolInfo(
            name="github_tool",
            description="Permite interagir com repositórios do GitHub, como listar issues e ler arquivos.",
            actions={
                "list_issues": "Lista as issues de um repositório.",
                "get_file_content": "Lê o conteúdo de um arquivo em um repositório."
            }
        )

    def __init__(self, config: dict):
        # A configuração (ex: API token) é injetada pelo Gateway.
        self.api_token = config.get("api_token")
        self.headers = {"Authorization": f"token {self.api_token}"}

    async def list_issues(self, owner: str, repo: str) -> list:
        """Implementação da ação 'list_issues'."""
        url = f"https://api.github.com/repos/{owner}/{repo}/issues"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status() # Lança exceção se a requisição falhar
        return response.json()

    async def get_file_content(self, owner: str, repo: str, path: str) -> str:
        """Implementação da ação 'get_file_content'."""
        url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        # A API do GitHub retorna o conteúdo em base64
        import base64
        content_base64 = response.json()["content"]
        return base64.b64decode(content_base64).decode("utf-8")
```

### Passo 3: Configurando e Usando a Ferramenta

O `MCPGateway` descobre as ferramentas disponíveis na inicialização. Agora, precisamos dar permissão a um agente para usá-la e criar uma tarefa.

1.  **Configure o Token**: Adicione seu token do GitHub ao arquivo `.env` ou à configuração de ferramentas.
2.  **Dê Permissão ao Agente**: Na configuração do seu agente (ex: `research-agent`), adicione `github_tool` à sua lista de ferramentas permitidas.

Agora, execute uma tarefa:

```bash
nexus execute "Liste as 3 issues mais recentes do repositório 'facebook/react' e resuma o conteúdo do README.md"
```

**O que acontece nos bastidores?**
1.  O `OrchestratorAgent` decompõe a tarefa em duas sub-tarefas: "listar issues" e "ler README".
2.  Ele delega a um agente que tenha a capacidade de usar ferramentas externas (ex: `ToolUserAgent`).
3.  O `ToolUserAgent` analisa a sub-tarefa e percebe que precisa da `github_tool`.
4.  Ele faz uma chamada ao `MCPGateway`: `gateway.execute("github_tool", "list_issues", {"owner": "facebook", "repo": "react"})`.
5.  O Gateway verifica as permissões, executa a ferramenta e retorna o resultado.
6.  O processo se repete para a leitura do `README.md`.

---

## Tutorial 3: Orquestração Avançada com Debate-Consensus

**Objetivo**: Para tarefas ambíguas ou estratégicas, uma única resposta pode não ser suficiente. O padrão `Debate-Consensus` força múltiplos agentes a debaterem um tópico para chegar a uma conclusão mais robusta.

### Passo 1: O Cenário Ideal para um Debate

Use o debate quando a tarefa for:
-   **Subjetiva**: "Qual é a melhor linguagem de programação para um novo projeto de IA?"
-   **Estratégica**: "Devemos migrar nossa infraestrutura para a nuvem?"
-   **De Alto Risco**: "Qual é a análise de risco para o lançamento deste novo produto?"

### Passo 2: Configurando um Time de Debate

Crie um arquivo de configuração, por exemplo `configs/debate-team.yaml`, para definir os participantes do debate.

```yaml
# configs/debate-team.yaml

task_prompt: "Qual é a melhor abordagem para refatorar nosso módulo de pagamentos legado: 'Strangler Fig' ou 'Big Bang Rewrite'?"

# Por que definir papéis? Para forçar perspectivas diferentes e evitar o pensamento de grupo.
participants:
  - agent: "pragmatic-engineer-agent"
    role: "Defensor da abordagem 'Strangler Fig', focando em segurança e continuidade."
    
  - agent: "agile-coach-agent"
    role: "Defensor da abordagem 'Big Bang Rewrite', focando em velocidade e inovação."

  - agent: "architect-agent"
    role: "Atuará como moderador e sintetizador, buscando um consenso que equilibre os riscos e benefícios."

debate_settings:
  max_rounds: 3
  consensus_threshold: 0.75
```

### Passo 3: Executando e Rastreando o Debate

```bash
# Inicia a tarefa usando a configuração do debate
nexus execute --config configs/debate-team.yaml

# Após a conclusão, rastreie a tarefa para ver o debate em ação
nexus trace task <task-id>
```

**Analisando o Trace do `ChainOfCustody`:**

O trace mostrará uma sequência de ações como esta:

1.  `DEBATE_START`: O `OrchestratorAgent` inicia o debate.
2.  `PRESENT_POSITION` (`pragmatic-engineer-agent`): Apresenta os argumentos para 'Strangler Fig'.
3.  `PRESENT_POSITION` (`agile-coach-agent`): Apresenta os argumentos para 'Big Bang Rewrite'.
4.  `CRITIQUE_POSITION` (`agile-coach-agent`): Critica a lentidão da abordagem 'Strangler Fig'.
5.  `CRITIQUE_POSITION` (`pragmatic-engineer-agent`): Critica o alto risco da abordagem 'Big Bang Rewrite'.
6.  `REBUTTAL` (`pragmatic-engineer-agent`): Defende sua posição contra a crítica.
7.  `REBUTTAL` (`agile-coach-agent`): Defende sua posição contra a crítica.
8.  `SYNTHESIZE_CONSENSUS` (`architect-agent`): Analisa todos os pontos e propõe uma solução de consenso (ex: "Usar 'Strangler Fig' para os componentes críticos e 'Big Bang' para os não-críticos").
9.  `DEBATE_END`: O debate é concluído com o consenso.

**Por que isso é poderoso?** O resultado não é apenas uma resposta, mas uma decisão bem fundamentada, com todos os prós, contras e a lógica de compromisso explicitamente registrados.

---

## Tutorial 4: Análise de Performance com a Pilha de Observabilidade

**Objetivo**: Um sistema complexo precisa de ferramentas de monitoramento. Vamos aprender a usar a pilha de observabilidade (Grafana, Prometheus, Tempo) para diagnosticar problemas e encontrar gargalos.

### Passo 1: Acessando os Dashboards do Grafana

1.  Abra seu navegador e acesse `http://localhost:3000`.
2.  Faça login com `admin` / `admin`.
3.  No menu à esquerda, vá para `Dashboards`.

Você encontrará dashboards pré-configurados:
-   **Nexus - System Overview**: Visão geral da saúde do sistema (taxa de sucesso de tarefas, latência média, etc.).
-   **Nexus - Agent Performance**: Métricas detalhadas por agente (tempo de execução, uso de memória, número de tarefas).
-   **Nexus - Infrastructure**: Saúde dos componentes da infraestrutura (Redis, PostgreSQL, etc.).

**Caso de Uso**: Você percebe no `System Overview` que a latência média das tarefas aumentou. No dashboard `Agent Performance`, você identifica que o `research-agent` está demorando mais que o normal. Isso lhe dá um ponto de partida para a investigação.

### Passo 2: Investigando Métricas com o Prometheus

1.  Acesse o Prometheus em `http://localhost:9090`.
2.  Na barra de expressão, digite `nexus_agent_execution_time_seconds_sum` e clique em `Execute`.
3.  Isso mostra a soma total do tempo de execução para cada agente.

**Caso de Uso**: Para aprofundar a investigação do passo anterior, você pode usar uma query mais complexa para ver a latência p99 (percentil 99) do `research-agent`:

```promql
histogram_quantile(0.99, sum(rate(nexus_agent_execution_time_seconds_bucket{agent="research-agent"}[5m])) by (le))
```

Se este valor estiver alto, confirma que o `research-agent` é o gargalo.

### Passo 3: Analisando Traces com o Tempo (via Grafana)

**O que é um Trace?** É a visualização do ciclo de vida completo de uma requisição, mostrando quanto tempo ela passou em cada componente do sistema.

1.  Execute uma tarefa na CLI e anote o `task-id`.
2.  No Grafana, vá para o menu `Explore`.
3.  Selecione a fonte de dados `Tempo`.
4.  Na aba `TraceQL`, cole o `task-id` e execute a busca.
5.  Clique no trace encontrado para ver a visualização em cascata (flame graph).

**Caso de Uso**: Ao analisar o trace da tarefa lenta, você vê um *span* (uma barra na cascata) muito longo correspondente à ação `MCPGateway:execute_tool` para a ferramenta `web_search_tool` dentro do `research-agent`. Agora você sabe que o problema não está no agente em si, mas na chamada à API externa de busca na web, que pode estar lenta.

**Por que essa abordagem é eficaz?** Ela permite que você vá de uma visão de alto nível (dashboard) para uma análise de métricas agregadas (Prometheus) e, finalmente, para uma investigação detalhada de uma única transação (Tempo), diagnosticando a causa raiz do problema de forma sistemática.

---

## Tutorial 5: Automação de Workflows com a API RESTful

**Objetivo**: O verdadeiro poder do Nexus é desbloqueado quando ele é integrado a outros sistemas. Vamos criar um script Python que automatiza um workflow de análise de sentimento de notícias.

### Passo 1: O Cenário de Automação

Queremos um script que, todos os dias:
1.  Busque as principais notícias sobre uma determinada empresa.
2.  Use o Nexus para realizar uma análise de sentimento aprofundada sobre essas notícias.
3.  Se o sentimento for predominantemente negativo, crie um alerta em um canal do Slack.

### Passo 2: O Script de Automação

```python
import requests
import schedule
import time
import os

NEXUS_API_URL = "http://localhost:8000"
SLACK_WEBHOOK_URL = os.environ.get("SLACK_WEBHOOK_URL")
COMPANY_TICKER = "PETR4"

def run_sentiment_analysis_workflow():
    print(f"Iniciando workflow de análise de sentimento para {COMPANY_TICKER}...")

    # Por que usar a API? Para integrar o poder do Nexus em qualquer aplicação ou script.
    prompt = f"""
    Realize uma análise de sentimento aprofundada sobre as notícias mais recentes
    relacionadas à empresa com o ticker '{COMPANY_TICKER}'.
    Considere o tom, o contexto e o impacto potencial no mercado.
    Retorne um objeto JSON com as chaves 'overall_sentiment' (um float de -1 a 1),
    'summary' e 'key_negative_news' (uma lista de strings).
    """

    try:
        # 1. Executar a tarefa no Nexus
        response = requests.post(
            f"{NEXUS_API_URL}/tasks/execute",
            json={"prompt": prompt, "timeout": 600},
            timeout=610
        )
        response.raise_for_status()
        result = response.json()["result"]

        print(f"Análise concluída. Sentimento geral: {result['overall_sentiment']:.2f}")

        # 2. Tomar uma decisão com base no resultado
        if result["overall_sentiment"] < -0.5:
            print("Sentimento fortemente negativo detectado. Enviando alerta para o Slack...")
            
            # 3. Acionar uma ação em outro sistema (Slack)
            alert_message = (
                f"🚨 Alerta de Sentimento Negativo para {COMPANY_TICKER}! 🚨\n"
                f"> Sentimento Geral: *{result['overall_sentiment']:.2f}*\n"
                f"> Resumo: {result['summary']}\n"
                f"> Principais Notícias Negativas: \n - " + "\n - ".join(result['key_negative_news'])
            )

            requests.post(SLACK_WEBHOOK_URL, json={"text": alert_message})
            print("Alerta enviado com sucesso.")
        else:
            print("Sentimento neutro ou positivo. Nenhuma ação necessária.")

    except requests.RequestException as e:
        print(f"Erro ao se comunicar com a API do Nexus: {e}")
    except KeyError as e:
        print(f"Erro ao processar a resposta do Nexus. Chave não encontrada: {e}")

if __name__ == "__main__":
    if not SLACK_WEBHOOK_URL:
        raise ValueError("A variável de ambiente SLACK_WEBHOOK_URL não está definida.")

    # Agendar a execução do workflow todos os dias às 9h da manhã
    # Por que agendar? Para criar automações contínuas e proativas.
    schedule.every().day.at("09:00").do(run_sentiment_analysis_workflow)

    print("Serviço de automação iniciado. Aguardando o próximo horário agendado...")
    while True:
        schedule.run_pending()
        time.sleep(60)
```

### Passo 3: Executando o Workflow

1.  Instale as dependências: `pip install requests schedule`.
2.  Defina a variável de ambiente: `export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."`.
3.  Execute o script: `python seu_script_de_automacao.py`.

**Resultado**: Você criou um pipeline de automação inteligente que combina a capacidade de análise profunda do Nexus com a capacidade de ação de outros sistemas, operando de forma autônoma e proativa.

---

**Estes tutoriais demonstram como o Nexus AI Engine 2.0 não é apenas um sistema, mas uma plataforma extensível e integrável, projetada para resolver problemas complexos do mundo real de forma robusta e profissional.**

