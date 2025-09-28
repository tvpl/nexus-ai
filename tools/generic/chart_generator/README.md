# Chart Generator Tool

## Descrição

A ferramenta **Chart Generator** permite aos agentes do Nexus criar gráficos e visualizações profissionais a partir de dados estruturados. Esta ferramenta é essencial para agentes que precisam apresentar dados de forma visual, criar relatórios com gráficos ou gerar dashboards.

## Dependências

Instale as bibliotecas necessárias:

```bash
pip install matplotlib seaborn pandas numpy
```

## Configuração

### Configuração Opcional

```yaml
agents:
  - name: report_writer
    tools:
      - chart_generator
    # ... outras configurações

# Configuração específica da ferramenta (opcional)
tools_config:
  chart_generator:
    output_dir: "./charts"          # Diretório de saída
    default_style: "seaborn"        # Estilo padrão
    default_figsize: [10, 6]        # Tamanho padrão [width, height]
```

## Tipos de Gráficos Suportados

| Tipo | Descrição | Formato de Dados |
|------|-----------|------------------|
| `bar` | Gráfico de barras | Dict ou lista de dicts com label/value |
| `line` | Gráfico de linhas | Dict ou lista de dicts com x/y |
| `pie` | Gráfico de pizza | Dict ou lista de dicts com label/value |
| `scatter` | Gráfico de dispersão | Lista de dicts com x/y |
| `histogram` | Histograma | Lista de valores |
| `heatmap` | Mapa de calor | Matriz 2D |

## Parâmetros

### Obrigatórios
- **chart_type**: Tipo de gráfico
- **data**: Dados para o gráfico

### Opcionais
- **title**: Título do gráfico
- **xlabel**: Label do eixo X
- **ylabel**: Label do eixo Y
- **filename**: Nome do arquivo (auto-gerado se não fornecido)
- **figsize**: Tamanho da figura [width, height]
- **colors**: Lista de cores personalizadas
- **bins**: Número de bins (apenas para histograma)

## Exemplos de Uso

### Para Agentes

Inclua estas instruções no prompt do seu agente:

```
Para criar gráficos, use a ferramenta chart_generator com os seguintes exemplos:

1. Gráfico de barras simples:
   - chart_type: "bar"
   - data: {"Janeiro": 100, "Fevereiro": 150, "Março": 120}
   - title: "Vendas por Mês"
   - xlabel: "Meses"
   - ylabel: "Vendas"

2. Gráfico de linhas:
   - chart_type: "line"
   - data: [{"x": 1, "y": 10}, {"x": 2, "y": 15}, {"x": 3, "y": 12}]
   - title: "Evolução Temporal"

3. Gráfico de pizza:
   - chart_type: "pie"
   - data: {"Desktop": 60, "Mobile": 30, "Tablet": 10}
   - title: "Distribuição de Acessos"
```

## Formatos de Dados Detalhados

### Gráfico de Barras

```python
# Formato 1: Dicionário simples
data = {
    "Categoria A": 25,
    "Categoria B": 40,
    "Categoria C": 30,
    "Categoria D": 35
}

# Formato 2: Lista de dicionários
data = [
    {"label": "Categoria A", "value": 25},
    {"label": "Categoria B", "value": 40},
    {"label": "Categoria C", "value": 30}
]
```

### Gráfico de Linhas

```python
# Formato 1: Dicionário (X -> Y)
data = {
    "2024-01": 100,
    "2024-02": 120,
    "2024-03": 110,
    "2024-04": 140
}

# Formato 2: Lista de pontos
data = [
    {"x": 1, "y": 100},
    {"x": 2, "y": 120},
    {"x": 3, "y": 110},
    {"x": 4, "y": 140}
]

# Formato 3: Lista simples (Y values, X será 0,1,2...)
data = [100, 120, 110, 140]
```

### Gráfico de Pizza

```python
# Formato 1: Dicionário
data = {
    "Chrome": 65,
    "Firefox": 20,
    "Safari": 10,
    "Edge": 5
}

# Formato 2: Lista de dicionários
data = [
    {"label": "Chrome", "value": 65},
    {"label": "Firefox", "value": 20},
    {"label": "Safari", "value": 10},
    {"label": "Edge", "value": 5}
]
```

### Scatter Plot

```python
# Lista de pontos X,Y
data = [
    {"x": 1.2, "y": 2.3},
    {"x": 2.1, "y": 3.1},
    {"x": 3.5, "y": 1.8},
    {"x": 4.2, "y": 4.1}
]
```

### Histograma

```python
# Lista de valores
data = [1, 2, 2, 3, 3, 3, 4, 4, 5, 6, 7, 8, 9]

# Ou com wrapper
data = {
    "values": [1, 2, 2, 3, 3, 3, 4, 4, 5, 6, 7, 8, 9]
}
```

### Mapa de Calor

```python
# Matriz 2D
data = [
    [1, 2, 3],
    [4, 5, 6],
    [7, 8, 9]
]

# Ou com wrapper
data = {
    "matrix": [
        [1, 2, 3],
        [4, 5, 6],
        [7, 8, 9]
    ]
}
```

## Casos de Uso Comuns

### 1. Dashboard de Métricas de Projeto

```python
# Status das issues
status_data = {"To Do": 15, "In Progress": 8, "Done": 25}
chart_generator.execute(
    chart_type="pie",
    data=status_data,
    title="Status das Issues",
    filename="project_status.png"
)

# Evolução do burndown
burndown_data = [
    {"x": 1, "y": 100},
    {"x": 2, "y": 85},
    {"x": 3, "y": 70},
    {"x": 4, "y": 45},
    {"x": 5, "y": 20}
]
chart_generator.execute(
    chart_type="line",
    data=burndown_data,
    title="Burndown Chart",
    xlabel="Dias",
    ylabel="Story Points",
    filename="burndown.png"
)
```

### 2. Análise de Performance

```python
# Tempo de resposta por endpoint
response_times = {
    "/api/users": 120,
    "/api/orders": 250,
    "/api/products": 180,
    "/api/reports": 450
}
chart_generator.execute(
    chart_type="bar",
    data=response_times,
    title="Tempo de Resposta por Endpoint",
    xlabel="Endpoints",
    ylabel="Tempo (ms)",
    filename="response_times.png"
)
```

### 3. Relatório de Vendas

```python
# Vendas mensais
monthly_sales = {
    "Jan": 45000,
    "Fev": 52000,
    "Mar": 48000,
    "Abr": 61000,
    "Mai": 58000,
    "Jun": 67000
}
chart_generator.execute(
    chart_type="line",
    data=monthly_sales,
    title="Vendas Mensais 2024",
    xlabel="Mês",
    ylabel="Vendas (R$)",
    figsize=[12, 6],
    filename="monthly_sales.png"
)
```

## Personalização

### Cores Personalizadas

```python
# Definir cores específicas
custom_colors = ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4"]

chart_generator.execute(
    chart_type="bar",
    data=data,
    colors=custom_colors,
    title="Gráfico com Cores Personalizadas"
)
```

### Tamanhos Personalizados

```python
# Gráfico maior para apresentação
chart_generator.execute(
    chart_type="pie",
    data=data,
    figsize=[12, 12],  # Quadrado grande
    title="Gráfico para Apresentação"
)

# Gráfico compacto para relatório
chart_generator.execute(
    chart_type="bar",
    data=data,
    figsize=[8, 4],  # Retangular compacto
    title="Gráfico Compacto"
)
```

## Arquivos Gerados

### Localização
- Diretório padrão: `./charts/`
- Configurável via `output_dir`

### Nomenclatura
- Automática: `{chart_type}_{timestamp}.png`
- Personalizada: Use parâmetro `filename`

### Qualidade
- Resolução: 300 DPI (alta qualidade)
- Formato: PNG com transparência
- Otimizado para impressão e web

## Integração com Outras Ferramentas

### Com Jira Reader

```python
# Obter dados do Jira
issues = jira_reader.execute(action="get_issues", project_key="PROJ")

# Processar dados para gráfico
status_count = {}
for issue in issues.data:
    status = issue['status']
    status_count[status] = status_count.get(status, 0) + 1

# Criar gráfico
chart_generator.execute(
    chart_type="pie",
    data=status_count,
    title=f"Status das Issues - Projeto {project_key}",
    filename="jira_status_chart.png"
)
```

### Com PDF Generator

```python
# Criar múltiplos gráficos
charts = []

# Gráfico 1
result1 = chart_generator.execute(
    chart_type="bar",
    data=sales_data,
    title="Vendas por Região"
)
charts.append(result1.data['filepath'])

# Gráfico 2
result2 = chart_generator.execute(
    chart_type="line",
    data=trend_data,
    title="Tendência Temporal"
)
charts.append(result2.data['filepath'])

# Incluir no PDF
pdf_generator.execute(
    action="create_report",
    title="Relatório de Vendas",
    images=charts
)
```

## Troubleshooting

### Erro: "Bibliotecas não encontradas"
```bash
pip install matplotlib seaborn pandas numpy
```

### Erro: "Formato de dados inválido"
- Verifique se os dados estão no formato correto para o tipo de gráfico
- Consulte os exemplos de formato acima

### Gráfico não aparece
- Verifique se o diretório de saída existe e tem permissões de escrita
- Confirme se o filename não contém caracteres especiais

### Qualidade baixa
- Use `figsize` maior para gráficos de apresentação
- A ferramenta já salva em 300 DPI automaticamente

## Limitações

- Suporte apenas para PNG (formato mais compatível)
- Gráficos 2D apenas (sem 3D)
- Dependente de bibliotecas externas
- Memória limitada para datasets muito grandes

## Dicas de Performance

1. **Datasets grandes**: Limite o número de pontos/categorias
2. **Múltiplos gráficos**: Reutilize configurações quando possível
3. **Cores**: Use paletas predefinidas para consistência
4. **Tamanho**: Ajuste `figsize` baseado no uso final
