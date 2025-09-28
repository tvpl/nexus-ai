# Jira Reader Tool

## Descrição

A ferramenta **Jira Reader** permite aos agentes do Nexus consultar informações de projetos, issues, sprints e outros dados do Jira através da API REST. Esta ferramenta é essencial para agentes que precisam analisar o andamento de projetos, coletar métricas de desenvolvimento ou gerar relatórios baseados em dados do Jira.

## Configuração

### Variáveis de Ambiente

Configure as seguintes variáveis no arquivo `.env`:

```bash
# URL da instância Jira
JIRA_URL=https://sua-empresa.atlassian.net

# Credenciais de autenticação
JIRA_USERNAME=seu-email@empresa.com
JIRA_API_TOKEN=seu_token_de_api_aqui
```

### Configuração no Agent

```yaml
agents:
  - name: data_analyst
    tools:
      - jira_reader
    # ... outras configurações
```

### Obtendo Token de API

1. Acesse [Atlassian Account Settings](https://id.atlassian.com/manage-profile/security/api-tokens)
2. Clique em "Create API token"
3. Dê um nome descritivo para o token
4. Copie o token gerado (guarde com segurança)

## Funcionalidades

### Ações Disponíveis

| Ação | Descrição | Parâmetros Obrigatórios |
|------|-----------|------------------------|
| `get_issues` | Lista issues de um projeto | - |
| `get_project` | Obtém informações de um projeto | `project_key` |
| `get_issue` | Obtém detalhes de uma issue específica | `issue_key` |
| `search_jql` | Executa busca JQL personalizada | `jql` |

### Parâmetros Comuns

- **action** (obrigatório): Ação a ser executada
- **project_key** (opcional): Chave do projeto (ex: "PROJ", "DEV")
- **issue_key** (opcional): Chave da issue (ex: "PROJ-123")
- **jql** (opcional): Query JQL personalizada
- **max_results** (opcional): Número máximo de resultados (padrão: 50)

## Exemplos de Uso

### Para Agentes

Inclua estas instruções no prompt do seu agente:

```
Para consultar dados do Jira, use a ferramenta jira_reader com os seguintes exemplos:

1. Listar issues de um projeto:
   - action: "get_issues"
   - project_key: "PROJ"
   - max_results: 20

2. Obter detalhes de uma issue:
   - action: "get_issue" 
   - issue_key: "PROJ-123"

3. Buscar issues por status:
   - action: "search_jql"
   - jql: "project = PROJ AND status = 'In Progress'"

4. Obter informações do projeto:
   - action: "get_project"
   - project_key: "PROJ"
```

### Exemplos de JQL

```sql
-- Issues criadas na última semana
created >= -1w

-- Issues atribuídas a um usuário específico
assignee = "joao.silva@empresa.com"

-- Issues de alta prioridade em progresso
priority = High AND status = "In Progress"

-- Issues de um sprint específico
sprint = "Sprint 1"

-- Bugs não resolvidos
issuetype = Bug AND resolution = Unresolved
```

## Dados Retornados

### Estrutura de Issue

```json
{
  "key": "PROJ-123",
  "summary": "Implementar nova funcionalidade",
  "status": "In Progress",
  "assignee": "João Silva",
  "created": "2024-01-15T10:30:00.000Z",
  "updated": "2024-01-16T14:20:00.000Z",
  "priority": "High",
  "issue_type": "Story",
  "project": "PROJ"
}
```

### Estrutura de Projeto

```json
{
  "key": "PROJ",
  "name": "Projeto Exemplo",
  "description": "Descrição do projeto",
  "lead": "Maria Santos",
  "project_type": "software",
  "url": "https://empresa.atlassian.net/rest/api/3/project/PROJ"
}
```

## Casos de Uso Comuns

### 1. Relatório de Status do Projeto

```python
# Obter todas as issues do projeto
issues = jira_reader.execute(
    action="get_issues",
    project_key="PROJ",
    max_results=100
)

# Analisar distribuição por status
status_count = {}
for issue in issues.data:
    status = issue['status']
    status_count[status] = status_count.get(status, 0) + 1
```

### 2. Análise de Performance de Sprint

```python
# Buscar issues de um sprint específico
sprint_issues = jira_reader.execute(
    action="search_jql",
    jql="sprint = 'Sprint 1' AND project = PROJ"
)

# Calcular métricas de conclusão
completed = len([i for i in sprint_issues.data if i['status'] == 'Done'])
total = len(sprint_issues.data)
completion_rate = (completed / total) * 100
```

### 3. Identificar Gargalos

```python
# Buscar issues há muito tempo em progresso
old_issues = jira_reader.execute(
    action="search_jql",
    jql="status = 'In Progress' AND updated <= -2w"
)

# Analisar por assignee
bottlenecks = {}
for issue in old_issues.data:
    assignee = issue['assignee']
    if assignee not in bottlenecks:
        bottlenecks[assignee] = []
    bottlenecks[assignee].append(issue)
```

## Tratamento de Erros

A ferramenta trata os seguintes tipos de erro:

- **MISSING_JIRA_URL**: URL do Jira não configurada
- **MISSING_CREDENTIALS**: Credenciais não configuradas
- **CONNECTION_ERROR**: Erro de conexão com o Jira
- **API_ERROR**: Erro retornado pela API do Jira
- **PROJECT_NOT_FOUND**: Projeto não encontrado
- **ISSUE_NOT_FOUND**: Issue não encontrada
- **JQL_ERROR**: Erro na query JQL

## Limitações

- Máximo de 1000 resultados por consulta
- Rate limiting da API Atlassian (10.000 requests/hora para Cloud)
- Requer permissões adequadas no Jira para acessar projetos/issues
- Algumas funcionalidades podem variar entre Jira Cloud e Server

## Dicas de Performance

1. Use `max_results` para limitar resultados desnecessários
2. Construa queries JQL específicas em vez de filtrar depois
3. Cache resultados quando possível para evitar chamadas repetidas
4. Use campos específicos na API para reduzir payload

## Troubleshooting

### Erro 401 (Unauthorized)
- Verifique se o token de API está correto
- Confirme se o email está correto
- Teste o token manualmente via curl

### Erro 403 (Forbidden)
- Verifique permissões no projeto
- Confirme se o usuário tem acesso ao Jira

### Erro 404 (Not Found)
- Verifique se a URL do Jira está correta
- Confirme se o projeto/issue existe
- Teste a URL base no navegador
