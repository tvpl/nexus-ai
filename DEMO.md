# Demonstração Prática do Nexus AI Engine

Este documento fornece um guia passo a passo para testar o Nexus AI Engine e ver suas funcionalidades em ação.

## Pré-requisitos

Antes de começar, certifique-se de ter:

1. Python 3.8+ instalado
2. Uma chave de API da OpenAI (ou acesso a um servidor Ollama local)
3. O projeto Nexus AI Engine baixado e configurado

## Passo 1: Configuração Inicial

### 1.1 Instalar Dependências

```bash
# Navegar para o diretório do projeto
cd nexus-ai-engine

# Criar ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# Instalar dependências
pip install -r requirements.txt
```

### 1.2 Inicializar o Projeto

```bash
# Inicializar com template básico
python main.py init --template=basic

# Verificar arquivos criados
ls -la
```

Você deverá ver:
- `config.yaml` - Configuração principal
- `.env.example` - Template para variáveis de ambiente
- Diretórios: `tools/`, `logs/`, `outputs/`

### 1.3 Configurar Chaves de API

```bash
# Copiar template de ambiente
cp .env.example .env

# Editar arquivo .env
nano .env
```

Adicione sua chave da OpenAI:
```bash
OPENAI_API_KEY=sk-sua_chave_aqui
```

## Passo 2: Verificação do Sistema

### 2.1 Validar Configuração

```bash
# Verificar se a configuração está válida
python main.py config validate
```

### 2.2 Verificar Status Geral

```bash
# Ver status de todos os componentes
python main.py status
```

Você deverá ver algo como:
```
📊 Status do Sistema Nexus
========================================
✅ Configuração: Válida
🔌 Conectores: 1/2 funcionando
🔧 Ferramentas: 1/1 funcionando
🤖 Agentes: 2 configurados
```

### 2.3 Listar Agentes Disponíveis

```bash
# Ver agentes configurados
python main.py agent list
```

## Passo 3: Primeiros Testes

### 3.1 Teste Simples com Agente Assistente

```bash
# Executar uma tarefa simples
python main.py task "Qual é a capital do Brasil?"
```

### 3.2 Teste Interativo

```bash
# Iniciar modo interativo com o assistente
python main.py agent run assistant --interactive
```

No modo interativo, você pode conversar diretamente:
```
💬 Você: Explique o que é inteligência artificial
💬 Você: Como funciona o machine learning?
💬 Você: quit
```

### 3.3 Teste com Agente Especializado

```bash
# Usar o agente de análise de dados
python main.py task "Crie um gráfico de barras com os dados: Python: 45, JavaScript: 30, Java: 25" --agent=data_analyst
```

## Passo 4: Testando Ferramentas

### 4.1 Listar Ferramentas

```bash
# Ver ferramentas disponíveis
python main.py tools list
```

### 4.2 Testar Ferramentas

```bash
# Testar todas as ferramentas
python main.py tools test

# Testar ferramenta específica
python main.py tools test chart_generator
```

### 4.3 Informações de Ferramenta

```bash
# Ver detalhes de uma ferramenta
python main.py tools info chart_generator
```

## Passo 5: Interface Web (Opcional)

### 5.1 Instalar Flask

```bash
# Se não instalou ainda
pip install flask
```

### 5.2 Iniciar Interface Web

```bash
# Iniciar servidor web
python -m nexus.web_ui
```

### 5.3 Acessar Interface

Abra seu navegador e acesse: `http://127.0.0.1:5000`

Na interface web você pode:
- Conversar com agentes
- Ver status do sistema
- Monitorar agentes disponíveis

## Passo 6: Cenários Avançados

### 6.1 Configuração para Gerente de Projetos

```bash
# Usar template de gerente de projetos
python main.py init --template=project_manager --force
```

### 6.2 Configuração Personalizada

Edite o arquivo `config.yaml` para adicionar um novo agente:

```yaml
agents:
  - name: "code_reviewer"
    description: "Especialista em revisão de código Python"
    prompt: |
      Você é um engenheiro de software sênior especializado em Python.
      Analise código fornecido e sugira melhorias de qualidade, performance e legibilidade.
    connector: openai
    model: "gpt-4o"
    tools: []
```

### 6.3 Teste do Novo Agente

```bash
# Validar nova configuração
python main.py config validate

# Testar novo agente
python main.py agent run code_reviewer --interactive
```

## Passo 7: Criando uma Ferramenta Personalizada

### 7.1 Criar Estrutura da Ferramenta

```bash
# Criar diretório para nova ferramenta
mkdir tools/weather_checker
```

### 7.2 Implementar a Ferramenta

Crie o arquivo `tools/weather_checker/tool.py`:

```python
from nexus.tools.base_tool import BaseTool
import requests

class WeatherChecker(BaseTool):
    def __init__(self, **config):
        super().__init__(**config)
        self.name = "weather_checker"
        self.description = "Verifica o clima de uma cidade"
    
    def execute(self, city: str) -> dict:
        # Implementação simplificada (use uma API real)
        return {
            "city": city,
            "temperature": "25°C",
            "condition": "Ensolarado",
            "humidity": "60%"
        }
    
    def get_parameters_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "Nome da cidade"
                }
            },
            "required": ["city"]
        }
```

### 7.3 Criar README da Ferramenta

Crie `tools/weather_checker/README.md`:

```markdown
# Weather Checker Tool

Esta ferramenta verifica informações meteorológicas de uma cidade.

## Uso

A ferramenta aceita o nome de uma cidade e retorna informações do clima.

## Parâmetros

- `city` (string): Nome da cidade para consulta

## Exemplo de Retorno

```json
{
    "city": "São Paulo",
    "temperature": "25°C",
    "condition": "Ensolarado",
    "humidity": "60%"
}
```
```

### 7.4 Testar Nova Ferramenta

```bash
# Recarregar ferramentas
python main.py tools reload

# Listar ferramentas (deve incluir weather_checker)
python main.py tools list

# Testar nova ferramenta
python main.py tools test weather_checker
```

## Passo 8: Monitoramento e Logs

### 8.1 Verificar Logs

```bash
# Ver logs do sistema
tail -f logs/nexus.log
```

### 8.2 Modo Debug

```bash
# Executar com debug ativado
python main.py --debug task "Teste com debug"
```

## Troubleshooting

### Problema: Erro de API Key

```
❌ Erro: Invalid API key
```

**Solução**: Verifique se a chave da OpenAI está correta no arquivo `.env`.

### Problema: Ferramenta não encontrada

```
❌ Ferramenta 'chart_generator' não encontrada
```

**Solução**: Execute `python main.py tools reload` para recarregar as ferramentas.

### Problema: Conector não funciona

```
❌ Conectores: 0/1 funcionando
```

**Solução**: Verifique a conectividade com a internet e a validade das chaves de API.

## Próximos Passos

Após completar esta demonstração, você pode:

1. **Explorar a documentação completa** em `docs/`
2. **Criar agentes especializados** para seus casos de uso
3. **Desenvolver ferramentas personalizadas** para integrar com seus sistemas
4. **Configurar múltiplos conectores** para usar diferentes modelos de IA
5. **Implementar workflows complexos** com múltiplos agentes