"""
Ferramenta para geração de gráficos e visualizações.

Esta ferramenta permite aos agentes criar gráficos, charts e visualizações
a partir de dados estruturados.
"""

import os
import json
from typing import Dict, Any, List, Optional, Union
import logging
from pathlib import Path

from nexus.tools.base_tool import BaseTool, ToolResult, ToolError

logger = logging.getLogger(__name__)

try:
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    import seaborn as sns
    import pandas as pd
    import numpy as np
    from datetime import datetime, timedelta
    VISUALIZATION_AVAILABLE = True
except ImportError:
    VISUALIZATION_AVAILABLE = False
    logger.warning("Bibliotecas de visualização não encontradas. Instale com: pip install matplotlib seaborn pandas")


class ChartGeneratorTool(BaseTool):
    """
    Ferramenta para geração de gráficos e visualizações.
    
    Esta ferramenta permite criar diversos tipos de gráficos a partir de dados,
    incluindo gráficos de barras, linhas, pizza, scatter plots e mais.
    
    Configuração opcional:
    - output_dir: Diretório para salvar os gráficos (padrão: ./charts)
    - default_style: Estilo padrão dos gráficos (padrão: seaborn)
    - default_figsize: Tamanho padrão das figuras (padrão: [10, 6])
    """
    
    description = "Gera gráficos e visualizações a partir de dados estruturados"
    version = "1.0.0"
    category = "visualization"
    
    def __init__(self, name: str, description: str, version: str = "1.0.0", 
                 config: Dict[str, Any] = None):
        """
        Inicializa a ferramenta de geração de gráficos.
        
        Args:
            name (str): Nome da ferramenta
            description (str): Descrição da ferramenta
            version (str): Versão da ferramenta
            config (Dict): Configuração da ferramenta
        """
        super().__init__(name, description, version, config)
        
        # Configurações
        self.output_dir = Path(self.config.get('output_dir', './charts'))
        self.default_style = self.config.get('default_style', 'seaborn')
        self.default_figsize = self.config.get('default_figsize', [10, 6])
        
        # Criar diretório de saída se não existir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurar estilo padrão
        if VISUALIZATION_AVAILABLE:
            plt.style.use(self.default_style)
            sns.set_palette("husl")
    
    def _validate_config(self):
        """
        Valida a configuração da ferramenta.
        
        Raises:
            ToolError: Se a configuração for inválida
        """
        if not VISUALIZATION_AVAILABLE:
            raise ToolError(
                "Bibliotecas de visualização não disponíveis. Instale com: pip install matplotlib seaborn pandas",
                tool_name=self.name,
                error_code="MISSING_DEPENDENCIES"
            )
        
        # Validar diretório de saída
        output_dir = self.config.get('output_dir', './charts')
        try:
            Path(output_dir).mkdir(parents=True, exist_ok=True)
        except Exception as e:
            raise ToolError(
                f"Não foi possível criar diretório de saída: {str(e)}",
                tool_name=self.name,
                error_code="INVALID_OUTPUT_DIR"
            )
    
    def execute(self, **kwargs) -> ToolResult:
        """
        Executa a geração de gráfico.
        
        Args:
            chart_type (str): Tipo de gráfico ('bar', 'line', 'pie', 'scatter', 'histogram', 'heatmap')
            data (Union[List, Dict]): Dados para o gráfico
            title (str): Título do gráfico (opcional)
            xlabel (str): Label do eixo X (opcional)
            ylabel (str): Label do eixo Y (opcional)
            filename (str): Nome do arquivo (opcional, auto-gerado se não fornecido)
            figsize (List): Tamanho da figura [width, height] (opcional)
            style (str): Estilo do gráfico (opcional)
            colors (List): Cores personalizadas (opcional)
            
        Returns:
            ToolResult: Resultado com caminho do arquivo gerado
        """
        chart_type = kwargs.get('chart_type', 'bar')
        data = kwargs.get('data')
        
        if not data:
            raise ToolError(
                "Dados são obrigatórios para gerar gráfico",
                tool_name=self.name,
                error_code="MISSING_DATA"
            )
        
        try:
            if chart_type == 'bar':
                return self._create_bar_chart(**kwargs)
            elif chart_type == 'line':
                return self._create_line_chart(**kwargs)
            elif chart_type == 'pie':
                return self._create_pie_chart(**kwargs)
            elif chart_type == 'scatter':
                return self._create_scatter_plot(**kwargs)
            elif chart_type == 'histogram':
                return self._create_histogram(**kwargs)
            elif chart_type == 'heatmap':
                return self._create_heatmap(**kwargs)
            else:
                raise ToolError(
                    f"Tipo de gráfico '{chart_type}' não suportado",
                    tool_name=self.name,
                    error_code="UNSUPPORTED_CHART_TYPE"
                )
                
        except ToolError:
            raise
        except Exception as e:
            raise ToolError(
                f"Erro na geração do gráfico: {str(e)}",
                tool_name=self.name,
                error_code="GENERATION_ERROR"
            )
    
    def _create_bar_chart(self, **kwargs) -> ToolResult:
        """
        Cria um gráfico de barras.
        
        Returns:
            ToolResult: Resultado com caminho do arquivo
        """
        data = kwargs.get('data')
        title = kwargs.get('title', 'Gráfico de Barras')
        xlabel = kwargs.get('xlabel', 'Categorias')
        ylabel = kwargs.get('ylabel', 'Valores')
        figsize = kwargs.get('figsize', self.default_figsize)
        colors = kwargs.get('colors')
        
        # Processar dados
        if isinstance(data, dict):
            categories = list(data.keys())
            values = list(data.values())
        elif isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
            # Lista de dicionários com 'label' e 'value'
            categories = [item.get('label', f'Item {i}') for i, item in enumerate(data)]
            values = [item.get('value', 0) for item in data]
        else:
            raise ToolError(
                "Formato de dados inválido para gráfico de barras",
                tool_name=self.name,
                error_code="INVALID_DATA_FORMAT"
            )
        
        # Criar gráfico
        plt.figure(figsize=figsize)
        bars = plt.bar(categories, values, color=colors)
        
        # Adicionar valores nas barras
        for bar in bars:
            height = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}', ha='center', va='bottom')
        
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        # Salvar arquivo
        filename = self._generate_filename(kwargs.get('filename'), 'bar_chart')
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        return ToolResult(
            success=True,
            data={'filepath': str(filepath), 'filename': filename},
            message=f"Gráfico de barras criado: {filename}",
            metadata={
                'chart_type': 'bar',
                'categories_count': len(categories),
                'title': title
            }
        )
    
    def _create_line_chart(self, **kwargs) -> ToolResult:
        """
        Cria um gráfico de linhas.
        
        Returns:
            ToolResult: Resultado com caminho do arquivo
        """
        data = kwargs.get('data')
        title = kwargs.get('title', 'Gráfico de Linhas')
        xlabel = kwargs.get('xlabel', 'X')
        ylabel = kwargs.get('ylabel', 'Y')
        figsize = kwargs.get('figsize', self.default_figsize)
        
        # Processar dados
        if isinstance(data, dict):
            x_values = list(data.keys())
            y_values = list(data.values())
        elif isinstance(data, list) and len(data) > 0:
            if isinstance(data[0], dict):
                x_values = [item.get('x', i) for i, item in enumerate(data)]
                y_values = [item.get('y', 0) for item in data]
            else:
                x_values = list(range(len(data)))
                y_values = data
        else:
            raise ToolError(
                "Formato de dados inválido para gráfico de linhas",
                tool_name=self.name,
                error_code="INVALID_DATA_FORMAT"
            )
        
        # Criar gráfico
        plt.figure(figsize=figsize)
        plt.plot(x_values, y_values, marker='o', linewidth=2, markersize=6)
        
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        # Salvar arquivo
        filename = self._generate_filename(kwargs.get('filename'), 'line_chart')
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        return ToolResult(
            success=True,
            data={'filepath': str(filepath), 'filename': filename},
            message=f"Gráfico de linhas criado: {filename}",
            metadata={
                'chart_type': 'line',
                'data_points': len(x_values),
                'title': title
            }
        )
    
    def _create_pie_chart(self, **kwargs) -> ToolResult:
        """
        Cria um gráfico de pizza.
        
        Returns:
            ToolResult: Resultado com caminho do arquivo
        """
        data = kwargs.get('data')
        title = kwargs.get('title', 'Gráfico de Pizza')
        figsize = kwargs.get('figsize', [8, 8])
        colors = kwargs.get('colors')
        
        # Processar dados
        if isinstance(data, dict):
            labels = list(data.keys())
            values = list(data.values())
        elif isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
            labels = [item.get('label', f'Item {i}') for i, item in enumerate(data)]
            values = [item.get('value', 0) for item in data]
        else:
            raise ToolError(
                "Formato de dados inválido para gráfico de pizza",
                tool_name=self.name,
                error_code="INVALID_DATA_FORMAT"
            )
        
        # Criar gráfico
        plt.figure(figsize=figsize)
        wedges, texts, autotexts = plt.pie(
            values, 
            labels=labels, 
            autopct='%1.1f%%',
            colors=colors,
            startangle=90
        )
        
        # Melhorar aparência dos textos
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
        
        plt.title(title)
        plt.axis('equal')
        
        # Salvar arquivo
        filename = self._generate_filename(kwargs.get('filename'), 'pie_chart')
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        return ToolResult(
            success=True,
            data={'filepath': str(filepath), 'filename': filename},
            message=f"Gráfico de pizza criado: {filename}",
            metadata={
                'chart_type': 'pie',
                'segments': len(labels),
                'title': title
            }
        )
    
    def _create_scatter_plot(self, **kwargs) -> ToolResult:
        """
        Cria um gráfico de dispersão.
        
        Returns:
            ToolResult: Resultado com caminho do arquivo
        """
        data = kwargs.get('data')
        title = kwargs.get('title', 'Gráfico de Dispersão')
        xlabel = kwargs.get('xlabel', 'X')
        ylabel = kwargs.get('ylabel', 'Y')
        figsize = kwargs.get('figsize', self.default_figsize)
        
        # Processar dados
        if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
            x_values = [item.get('x', 0) for item in data]
            y_values = [item.get('y', 0) for item in data]
        else:
            raise ToolError(
                "Formato de dados inválido para scatter plot. Use lista de dicts com 'x' e 'y'",
                tool_name=self.name,
                error_code="INVALID_DATA_FORMAT"
            )
        
        # Criar gráfico
        plt.figure(figsize=figsize)
        plt.scatter(x_values, y_values, alpha=0.7, s=50)
        
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        # Salvar arquivo
        filename = self._generate_filename(kwargs.get('filename'), 'scatter_plot')
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        return ToolResult(
            success=True,
            data={'filepath': str(filepath), 'filename': filename},
            message=f"Gráfico de dispersão criado: {filename}",
            metadata={
                'chart_type': 'scatter',
                'data_points': len(x_values),
                'title': title
            }
        )
    
    def _create_histogram(self, **kwargs) -> ToolResult:
        """
        Cria um histograma.
        
        Returns:
            ToolResult: Resultado com caminho do arquivo
        """
        data = kwargs.get('data')
        title = kwargs.get('title', 'Histograma')
        xlabel = kwargs.get('xlabel', 'Valores')
        ylabel = kwargs.get('ylabel', 'Frequência')
        figsize = kwargs.get('figsize', self.default_figsize)
        bins = kwargs.get('bins', 30)
        
        # Processar dados
        if isinstance(data, list):
            values = data
        elif isinstance(data, dict) and 'values' in data:
            values = data['values']
        else:
            raise ToolError(
                "Formato de dados inválido para histograma",
                tool_name=self.name,
                error_code="INVALID_DATA_FORMAT"
            )
        
        # Criar gráfico
        plt.figure(figsize=figsize)
        plt.hist(values, bins=bins, alpha=0.7, edgecolor='black')
        
        plt.title(title)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        # Salvar arquivo
        filename = self._generate_filename(kwargs.get('filename'), 'histogram')
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        return ToolResult(
            success=True,
            data={'filepath': str(filepath), 'filename': filename},
            message=f"Histograma criado: {filename}",
            metadata={
                'chart_type': 'histogram',
                'data_points': len(values),
                'bins': bins,
                'title': title
            }
        )
    
    def _create_heatmap(self, **kwargs) -> ToolResult:
        """
        Cria um mapa de calor.
        
        Returns:
            ToolResult: Resultado com caminho do arquivo
        """
        data = kwargs.get('data')
        title = kwargs.get('title', 'Mapa de Calor')
        figsize = kwargs.get('figsize', [10, 8])
        
        # Processar dados
        if isinstance(data, list) and len(data) > 0 and isinstance(data[0], list):
            # Matriz 2D
            matrix = np.array(data)
        elif isinstance(data, dict) and 'matrix' in data:
            matrix = np.array(data['matrix'])
        else:
            raise ToolError(
                "Formato de dados inválido para heatmap. Use matriz 2D",
                tool_name=self.name,
                error_code="INVALID_DATA_FORMAT"
            )
        
        # Criar gráfico
        plt.figure(figsize=figsize)
        sns.heatmap(matrix, annot=True, cmap='viridis', fmt='.1f')
        
        plt.title(title)
        plt.tight_layout()
        
        # Salvar arquivo
        filename = self._generate_filename(kwargs.get('filename'), 'heatmap')
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        return ToolResult(
            success=True,
            data={'filepath': str(filepath), 'filename': filename},
            message=f"Mapa de calor criado: {filename}",
            metadata={
                'chart_type': 'heatmap',
                'matrix_shape': matrix.shape,
                'title': title
            }
        )
    
    def _generate_filename(self, custom_filename: str = None, chart_type: str = 'chart') -> str:
        """
        Gera nome de arquivo para o gráfico.
        
        Args:
            custom_filename (str): Nome personalizado
            chart_type (str): Tipo do gráfico
            
        Returns:
            str: Nome do arquivo
        """
        if custom_filename:
            if not custom_filename.endswith('.png'):
                custom_filename += '.png'
            return custom_filename
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"{chart_type}_{timestamp}.png"
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        """
        Retorna o schema dos parâmetros da ferramenta.
        
        Returns:
            Dict: Schema dos parâmetros
        """
        return {
            "type": "object",
            "properties": {
                "chart_type": {
                    "type": "string",
                    "description": "Tipo de gráfico a ser criado",
                    "enum": ["bar", "line", "pie", "scatter", "histogram", "heatmap"]
                },
                "data": {
                    "description": "Dados para o gráfico (formato varia por tipo)",
                    "oneOf": [
                        {"type": "object"},
                        {"type": "array"}
                    ]
                },
                "title": {
                    "type": "string",
                    "description": "Título do gráfico"
                },
                "xlabel": {
                    "type": "string",
                    "description": "Label do eixo X"
                },
                "ylabel": {
                    "type": "string",
                    "description": "Label do eixo Y"
                },
                "filename": {
                    "type": "string",
                    "description": "Nome do arquivo (opcional, auto-gerado se não fornecido)"
                },
                "figsize": {
                    "type": "array",
                    "description": "Tamanho da figura [width, height]",
                    "items": {"type": "number"},
                    "minItems": 2,
                    "maxItems": 2
                },
                "colors": {
                    "type": "array",
                    "description": "Cores personalizadas",
                    "items": {"type": "string"}
                },
                "bins": {
                    "type": "integer",
                    "description": "Número de bins para histograma",
                    "minimum": 5,
                    "maximum": 100
                }
            },
            "required": ["chart_type", "data"]
        }
    
    def test(self) -> ToolResult:
        """
        Testa a ferramenta criando um gráfico simples.
        
        Returns:
            ToolResult: Resultado do teste
        """
        try:
            # Dados de teste
            test_data = {'A': 10, 'B': 20, 'C': 15, 'D': 25}
            
            # Criar gráfico de teste
            result = self.execute(
                chart_type='bar',
                data=test_data,
                title='Teste da Ferramenta',
                filename='test_chart.png'
            )
            
            if result.success:
                return ToolResult(
                    success=True,
                    message="Ferramenta de gráficos funcionando corretamente",
                    data={
                        'test_chart': result.data['filename'],
                        'output_dir': str(self.output_dir)
                    }
                )
            else:
                return ToolResult(
                    success=False,
                    message="Falha no teste da ferramenta de gráficos",
                    data={'error': result.message}
                )
                
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Erro no teste da ferramenta: {str(e)}",
                data={'error': str(e)}
            )
