# Sistema de Ferramentas do Nexus AI Engine

O sistema de ferramentas (tools) do Nexus AI Engine é projetado para ser **modular**, **extensível** e **agnóstico ao domínio**. Cada ferramenta é um módulo independente que pode ser usado por qualquer agente para estender suas capacidades.

## 📁 Estrutura de Organização

```
tools/
├── generic/              # Ferramentas genéricas (qualquer domínio)
│   ├── jira_reader/     # Integração com Jira
│   ├── chart_generator/ # Geração de gráficos
│   ├── pdf_generator/   # Geração de PDFs
│   └── ...
├── specialized/         # Ferramentas especializadas por domínio
│   ├── financial/       # Ferramentas financeiras
│   ├── legal/          # Ferramentas jurídicas
│   ├── education/      # Ferramentas educacionais
│   └── ...
└── README.md           # Este arquivo
```

## 🛠️ Ferramentas Genéricas

### Integração e Automação
- **`jira_reader`**: Lê issues, projetos e métricas do Jira
- **`gitlab_reader`**: Analisa repositórios, pipelines e merge requests
- **`slack_connector`**: Envia mensagens e lê conversas do Slack
- **`email_sender`**: Envia emails formatados

### Visualização e Relatórios
- **`chart_generator`**: Cria gráficos (barras, linhas, pizza, etc.)
- **`pdf_generator`**: Gera relatórios em PDF
- **`excel_processor`**: Manipula planilhas Excel
- **`dashboard_creator`**: Cria dashboards interativos

### Processamento de Dados
- **`csv_processor`**: Processa arquivos CSV
- **`json_parser`**: Manipula dados JSON
- **`web_scraper`**: Extrai dados de websites
- **`api_caller`**: Faz chamadas para APIs REST

## 🎯 Ferramentas Especializadas

### Domínio Financeiro (`specialized/financial/`)
- **`market_analyzer`**: Análise de mercado e cotações
- **`portfolio_analyzer`**: Análise de carteiras de investimento
- **`financial_coach`**: Coaching e educação financeira
- **`risk_calculator`**: Cálculos de risco financeiro

### Domínio Jurídico (`specialized/legal/`)
- **`legal_research`**: Pesquisa em bases jurídicas
- **`contract_analyzer`**: Análise de contratos
- **`case_tracker`**: Acompanhamento de processos

### Domínio Educacional (`specialized/education/`)
- **`quiz_generator`**: Criação de questionários
- **`curriculum_planner`**: Planejamento de currículo
- **`progress_tracker`**: Acompanhamento de progresso

## 🔧 Criando uma Nova Ferramenta

### 1. Estrutura Básica

Cada ferramenta deve seguir esta estrutura:

```
minha_ferramenta/
├── tool.py              # Implementação principal
├── README.md            # Documentação da ferramenta
├── config.yaml          # Configurações (opcional)
├── requirements.txt     # Dependências específicas (opcional)
└── tests/              # Testes (opcional)
    └── test_tool.py
```

### 2. Implementação da Classe

```python
# tools/minha_ferramenta/tool.py
from nexus.tools.base_tool import BaseTool
from typing import Dict, Any, List

class MinhaFerramenta(BaseTool):
    """
    Descrição da sua ferramenta.
    
    Esta ferramenta serve para [explicar o propósito].
    Casos de uso: [listar casos de uso].
    """
    
    def __init__(self, **config):
        super().__init__(**config)
        self.name = "minha_ferramenta"
        self.description = "Descrição breve da ferramenta"
        self.version = "1.0.0"
        
        # Configurações específicas
        self.api_key = config.get('api_key')
        self.base_url = config.get('base_url', 'https://api.example.com')
        
    def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        """
        Executa uma ação da ferramenta.
        
        Args:
            action: Nome da ação a ser executada
            **kwargs: Parâmetros específicos da ação
            
        Returns:
            Dict com resultado da execução
        """
        if action == "buscar_dados":
            return self._buscar_dados(**kwargs)
        elif action == "processar_informacao":
            return self._processar_informacao(**kwargs)
        else:
            return {"error": f"Ação '{action}' não suportada"}
    
    def get_available_actions(self) -> List[str]:
        """Retorna lista de ações disponíveis."""
        return ["buscar_dados", "processar_informacao"]
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        """
        Retorna schema dos parâmetros para cada ação.
        
        Usado para validação e documentação automática.
        """
        return {
            "buscar_dados": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Consulta a ser executada"},
                    "limit": {"type": "integer", "default": 10, "description": "Limite de resultados"}
                },
                "required": ["query"]
            },
            "processar_informacao": {
                "type": "object",
                "properties": {
                    "data": {"type": "array", "description": "Dados a serem processados"},
                    "format": {"type": "string", "enum": ["json", "csv"], "default": "json"}
                },
                "required": ["data"]
            }
        }
    
    def _buscar_dados(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """Implementa a busca de dados."""
        try:
            # Sua lógica aqui
            results = []  # Buscar dados da API/banco/etc
            
            return {
                "success": True,
                "data": results,
                "count": len(results),
                "query": query
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _processar_informacao(self, data: List, format: str = "json") -> Dict[str, Any]:
        """Implementa o processamento de informações."""
        try:
            # Sua lógica de processamento
            processed_data = data  # Processar os dados
            
            return {
                "success": True,
                "processed_data": processed_data,
                "format": format
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
```

### 3. Documentação da Ferramenta

Cada ferramenta deve ter um README.md completo explicando:

- **Propósito e casos de uso**
- **Configuração necessária**
- **Ações disponíveis e parâmetros**
- **Exemplos práticos de uso**
- **Integração com agentes**

### 4. Registro Automático

O Nexus descobre automaticamente novas ferramentas. Certifique-se de que:

1. A ferramenta está em um diretório dentro de `tools/`
2. Existe um arquivo `tool.py` com a classe principal
3. A classe herda de `BaseTool`
4. O método `__init__` chama `super().__init__(**config)`

## 🔍 Descoberta e Carregamento

O sistema de ferramentas funciona através de descoberta automática:

```python
# nexus/tools/registry.py
class ToolRegistry:
    def discover_tools(self):
        """Descobre automaticamente todas as ferramentas disponíveis."""
        tools = {}
        
        # Buscar em tools/generic/
        for tool_dir in Path("tools/generic").iterdir():
            if tool_dir.is_dir() and (tool_dir / "tool.py").exists():
                tools[tool_dir.name] = self._load_tool(tool_dir)
        
        # Buscar em tools/specialized/
        for domain_dir in Path("tools/specialized").iterdir():
            if domain_dir.is_dir():
                for tool_dir in domain_dir.iterdir():
                    if tool_dir.is_dir() and (tool_dir / "tool.py").exists():
                        tools[tool_dir.name] = self._load_tool(tool_dir)
        
        return tools
```

## 🎯 Boas Práticas

### 1. Nomenclatura
- Use nomes descritivos: `market_analyzer` em vez de `ma`
- Siga o padrão snake_case
- Seja específico sobre a função

### 2. Documentação
- Sempre inclua um README.md detalhado
- Documente todos os parâmetros e retornos
- Forneça exemplos práticos de uso

### 3. Tratamento de Erros
- Sempre trate exceções adequadamente
- Retorne estruturas consistentes de erro
- Inclua mensagens de erro informativas

### 4. Configuração
- Use variáveis de ambiente para credenciais
- Forneça valores padrão sensatos
- Valide configurações no `__init__`

### 5. Testes
- Escreva testes para todas as ações
- Inclua testes de erro e edge cases
- Use mocks para APIs externas

## 🚀 Contribuindo

Para contribuir com novas ferramentas:

1. **Fork** o repositório
2. **Crie** sua ferramenta seguindo este guia
3. **Teste** thoroughly sua implementação
4. **Documente** completamente a ferramenta
5. **Submeta** um pull request

### Checklist de Contribuição

- [ ] Implementação segue a estrutura padrão
- [ ] README.md completo e detalhado
- [ ] Testes implementados e passando
- [ ] Tratamento adequado de erros
- [ ] Configuração via variáveis de ambiente
- [ ] Exemplos de uso funcionais
- [ ] Schema de parâmetros definido

## 📞 Suporte

Para dúvidas sobre desenvolvimento de ferramentas:

- 📖 [Documentação Completa](../docs/)
- 💬 [Discussões no GitHub](https://github.com/seu-usuario/nexus-ai-engine/discussions)
- 🐛 [Reportar Bugs](https://github.com/seu-usuario/nexus-ai-engine/issues)

---

**O sistema de ferramentas é o coração da extensibilidade do Nexus AI Engine. Cada ferramenta que você cria expande as possibilidades de todos os agentes do sistema!** 🚀
