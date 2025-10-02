# Exemplo de Uso: Tarefa Básica com a CLI

Este exemplo demonstra como executar uma tarefa simples usando a CLI do Nexus AI Engine 2.0.

## 1. Iniciar a Infraestrutura

Primeiro, certifique-se de que todos os serviços de infraestrutura estão rodando com o Docker Compose.

```bash
cd /path/to/nexus-ai-engine-2.0
docker-compose up -d
```

## 2. Configurar o Ambiente

Exporte as variáveis de ambiente necessárias. No mínimo, você precisará da chave da API da OpenAI.

```bash
export OPENAI_API_KEY="sk-your-key-here"
```

## 3. Executar a Tarefa

Use o comando `nexus execute` para enviar um prompt ao sistema. O OrchestratorAgent receberá o prompt, o decomporá e delegará aos agentes apropriados.

```bash
nexus execute "Qual é a capital da França e qual a sua população em 2023?"
```

### O que Acontece nos Bastidores:

1.  A **CLI** envia o prompt para o **OrchestratorAgent**.
2.  O **OrchestratorAgent** analisa o prompt e determina que precisa de duas informações: a capital e a população.
3.  Ele descobre, através do **A2A Bus**, que o `research-agent` é capaz de realizar pesquisas na web.
4.  Ele delega a sub-tarefa "Encontrar a capital da França" para o `research-agent`.
5.  O `research-agent` usa a ferramenta `web_search_tool` (através do **MCP Gateway**) para encontrar a resposta.
6.  O `research-agent` retorna "Paris" para o Orchestrator.
7.  O Orchestrator delega a segunda sub-tarefa "Encontrar a população de Paris em 2023" para o `research-agent`.
8.  O `research-agent` busca e retorna a população.
9.  O **OrchestratorAgent** sintetiza as duas respostas em uma frase final.
10. A CLI exibe o resultado final.

## 4. Rastrear a Execução da Tarefa

Após a execução, você pode usar o comando `nexus trace task` para ver um detalhamento completo de como a tarefa foi processada.

```bash
nexus trace task <task_id_da_execucao_anterior>
```

Isso mostrará a **Chain-of-Custody** completa, incluindo cada agente envolvido, cada ação tomada e o tempo gasto em cada etapa, fornecendo uma visão transparente e depurável de todo o processo.
