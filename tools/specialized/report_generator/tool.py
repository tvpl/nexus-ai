"""
Ferramenta de Geração de Relatórios Financeiros para AIgents.

Esta ferramenta gera relatórios profissionais em PDF, Excel e outros formatos
com análises financeiras, gráficos e visualizações.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
import json
import os
from pathlib import Path
import base64
from io import BytesIO
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

from aigents.tools.base_tool import BaseTool

logger = logging.getLogger(__name__)


class ReportGenerator(BaseTool):
    """
    Ferramenta para geração de relatórios financeiros profissionais.
    
    Funcionalidades:
    - Relatórios de análise de carteira
    - Relatórios de performance
    - Relatórios de mercado
    - Dashboards interativos
    - Exportação em múltiplos formatos
    - Gráficos e visualizações
    """
    
    def __init__(self, **config):
        super().__init__(**config)
        self.name = "report_generator"
        self.description = "Geração de relatórios financeiros profissionais"
        
        # Configurações
        self.output_dir = Path(config.get('output_dir', './reports'))
        self.output_dir.mkdir(exist_ok=True)
        
        # Configurar estilo dos gráficos
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
        
    def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        """
        Executa geração de relatórios.
        
        Args:
            action (str): Tipo de relatório
            **kwargs: Parâmetros específicos da ação
            
        Returns:
            Dict: Resultado da geração
        """
        try:
            if action == "portfolio_report":
                return self._generate_portfolio_report(kwargs.get('data', {}), kwargs.get('format', 'pdf'))
            
            elif action == "market_report":
                return self._generate_market_report(kwargs.get('data', {}), kwargs.get('format', 'pdf'))
            
            elif action == "performance_report":
                return self._generate_performance_report(kwargs.get('data', {}), kwargs.get('format', 'pdf'))
            
            elif action == "risk_report":
                return self._generate_risk_report(kwargs.get('data', {}), kwargs.get('format', 'pdf'))
            
            elif action == "dashboard":
                return self._generate_dashboard(kwargs.get('data', {}))
            
            elif action == "custom_chart":
                return self._generate_custom_chart(kwargs.get('chart_config', {}))
            
            elif action == "excel_report":
                return self._generate_excel_report(kwargs.get('data', {}))
            
            else:
                return {
                    'success': False,
                    'error': f'Ação não reconhecida: {action}',
                    'available_actions': [
                        'portfolio_report', 'market_report', 'performance_report',
                        'risk_report', 'dashboard', 'custom_chart', 'excel_report'
                    ]
                }
                
        except Exception as e:
            logger.error(f"Erro na geração de relatório: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _generate_portfolio_report(self, data: Dict[str, Any], format: str = 'pdf') -> Dict[str, Any]:
        """Gera relatório de carteira de investimentos."""
        if not data:
            return {'success': False, 'error': 'Dados da carteira são obrigatórios'}
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"portfolio_report_{timestamp}.{format}"
            filepath = self.output_dir / filename
            
            if format.lower() == 'pdf':
                return self._create_portfolio_pdf(data, filepath)
            elif format.lower() == 'html':
                return self._create_portfolio_html(data, filepath)
            else:
                return {'success': False, 'error': f'Formato não suportado: {format}'}
                
        except Exception as e:
            return {'success': False, 'error': f'Erro na geração do relatório de carteira: {str(e)}'}
    
    def _create_portfolio_pdf(self, data: Dict[str, Any], filepath: Path) -> Dict[str, Any]:
        """Cria relatório de carteira em PDF."""
        doc = SimpleDocTemplate(str(filepath), pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Título
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.darkblue,
            alignment=1  # Center
        )
        
        story.append(Paragraph("Relatório de Análise de Carteira", title_style))
        story.append(Spacer(1, 20))
        
        # Data do relatório
        date_style = ParagraphStyle(
            'DateStyle',
            parent=styles['Normal'],
            fontSize=12,
            alignment=1
        )
        story.append(Paragraph(f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}", date_style))
        story.append(Spacer(1, 30))
        
        # Resumo da carteira
        if 'portfolio_summary' in data:
            summary = data['portfolio_summary']
            story.append(Paragraph("Resumo da Carteira", styles['Heading2']))
            
            summary_data = [
                ['Métrica', 'Valor'],
                ['Valor Total da Carteira', f"R$ {summary.get('total_market_value', 0):,.2f}"],
                ['Custo Total', f"R$ {summary.get('total_cost', 0):,.2f}"],
                ['Ganho/Perda Total', f"R$ {summary.get('total_gain_loss', 0):,.2f}"],
                ['Retorno Total (%)', f"{summary.get('total_return_percent', 0):.2f}%"],
                ['Número de Posições', str(summary.get('number_of_positions', 0))]
            ]
            
            summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(summary_table)
            story.append(Spacer(1, 20))
        
        # Gráfico de alocação por setor
        if 'sector_allocation' in data:
            story.append(Paragraph("Alocação por Setor", styles['Heading2']))
            
            # Criar gráfico de pizza
            sector_chart_path = self._create_sector_pie_chart(data['sector_allocation'])
            if sector_chart_path:
                img = Image(sector_chart_path, width=4*inch, height=3*inch)
                story.append(img)
                story.append(Spacer(1, 20))
        
        # Tabela de posições
        if 'positions' in data:
            story.append(Paragraph("Detalhamento das Posições", styles['Heading2']))
            
            positions_data = [['Ativo', 'Preço Atual', 'Peso (%)', 'Retorno (%)']]
            
            for pos in data['positions'][:10]:  # Limitar a 10 posições
                positions_data.append([
                    pos.get('symbol', ''),
                    f"R$ {pos.get('current_price', 0):.2f}",
                    f"{pos.get('weight_percent', 0):.1f}%",
                    f"{pos.get('return_percent', 0):.2f}%"
                ])
            
            positions_table = Table(positions_data, colWidths=[1.5*inch, 1.2*inch, 1*inch, 1*inch])
            positions_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(positions_table)
            story.append(Spacer(1, 20))
        
        # Top e Bottom performers
        if 'top_performer' in data and 'bottom_performer' in data:
            story.append(Paragraph("Destaques da Carteira", styles['Heading2']))
            
            top = data['top_performer']
            bottom = data['bottom_performer']
            
            highlights_data = [
                ['Categoria', 'Ativo', 'Retorno (%)'],
                ['Melhor Performance', top.get('symbol', ''), f"{top.get('return_percent', 0):.2f}%"],
                ['Pior Performance', bottom.get('symbol', ''), f"{bottom.get('return_percent', 0):.2f}%"]
            ]
            
            highlights_table = Table(highlights_data, colWidths=[2*inch, 1.5*inch, 1.5*inch])
            highlights_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(highlights_table)
        
        # Construir PDF
        doc.build(story)
        
        return {
            'success': True,
            'report_path': str(filepath),
            'report_type': 'portfolio_pdf',
            'file_size_mb': round(filepath.stat().st_size / (1024 * 1024), 2),
            'generated_at': datetime.now().isoformat()
        }
    
    def _create_sector_pie_chart(self, sector_data: Dict[str, float]) -> Optional[str]:
        """Cria gráfico de pizza para alocação por setor."""
        try:
            fig, ax = plt.subplots(figsize=(8, 6))
            
            sectors = list(sector_data.keys())
            values = list(sector_data.values())
            
            # Criar gráfico de pizza
            wedges, texts, autotexts = ax.pie(
                values, 
                labels=sectors, 
                autopct='%1.1f%%',
                startangle=90,
                colors=sns.color_palette("husl", len(sectors))
            )
            
            # Melhorar aparência
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontweight('bold')
            
            ax.set_title('Alocação por Setor', fontsize=16, fontweight='bold', pad=20)
            
            # Salvar gráfico
            chart_path = self.output_dir / f"sector_chart_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            return str(chart_path)
            
        except Exception as e:
            logger.error(f"Erro ao criar gráfico de setor: {str(e)}")
            return None
    
    def _generate_market_report(self, data: Dict[str, Any], format: str = 'pdf') -> Dict[str, Any]:
        """Gera relatório de análise de mercado."""
        if not data:
            return {'success': False, 'error': 'Dados de mercado são obrigatórios'}
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"market_report_{timestamp}.{format}"
            filepath = self.output_dir / filename
            
            if format.lower() == 'pdf':
                return self._create_market_pdf(data, filepath)
            else:
                return {'success': False, 'error': f'Formato não suportado: {format}'}
                
        except Exception as e:
            return {'success': False, 'error': f'Erro na geração do relatório de mercado: {str(e)}'}
    
    def _create_market_pdf(self, data: Dict[str, Any], filepath: Path) -> Dict[str, Any]:
        """Cria relatório de mercado em PDF."""
        doc = SimpleDocTemplate(str(filepath), pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Título
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.darkgreen,
            alignment=1
        )
        
        story.append(Paragraph("Relatório de Análise de Mercado", title_style))
        story.append(Spacer(1, 20))
        
        # Data do relatório
        date_style = ParagraphStyle(
            'DateStyle',
            parent=styles['Normal'],
            fontSize=12,
            alignment=1
        )
        story.append(Paragraph(f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}", date_style))
        story.append(Spacer(1, 30))
        
        # Visão geral do mercado
        if 'indices' in data:
            story.append(Paragraph("Principais Índices", styles['Heading2']))
            
            indices_data = [['Índice', 'Valor', 'Variação (%)']]
            
            for index, info in data['indices'].items():
                variation_color = 'green' if info.get('change_percent', 0) >= 0 else 'red'
                indices_data.append([
                    index,
                    f"{info.get('value', 0):,.2f}",
                    f"{info.get('change_percent', 0):+.2f}%"
                ])
            
            indices_table = Table(indices_data, colWidths=[2*inch, 1.5*inch, 1.5*inch])
            indices_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(indices_table)
            story.append(Spacer(1, 20))
        
        # Ações em destaque
        if 'key_stocks' in data:
            story.append(Paragraph("Ações em Destaque", styles['Heading2']))
            
            stocks_data = [['Ação', 'Preço', 'Variação (%)']]
            
            for stock, info in data['key_stocks'].items():
                stocks_data.append([
                    stock,
                    f"R$ {info.get('price', 0):.2f}",
                    f"{info.get('change_percent', 0):+.2f}%"
                ])
            
            stocks_table = Table(stocks_data, colWidths=[2*inch, 1.5*inch, 1.5*inch])
            stocks_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(stocks_table)
            story.append(Spacer(1, 20))
        
        # Sentimento do mercado
        if 'market_sentiment' in data:
            story.append(Paragraph("Análise de Sentimento", styles['Heading2']))
            
            sentiment = data['market_sentiment']
            sentiment_text = f"O sentimento geral do mercado está <b>{sentiment}</b> baseado na performance dos principais índices."
            
            story.append(Paragraph(sentiment_text, styles['Normal']))
            story.append(Spacer(1, 20))
        
        # Construir PDF
        doc.build(story)
        
        return {
            'success': True,
            'report_path': str(filepath),
            'report_type': 'market_pdf',
            'file_size_mb': round(filepath.stat().st_size / (1024 * 1024), 2),
            'generated_at': datetime.now().isoformat()
        }
    
    def _generate_dashboard(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Gera dashboard interativo com Plotly."""
        if not data:
            return {'success': False, 'error': 'Dados são obrigatórios para dashboard'}
        
        try:
            # Criar subplots
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=('Alocação da Carteira', 'Performance por Ativo', 
                              'Evolução Temporal', 'Métricas de Risco'),
                specs=[[{"type": "pie"}, {"type": "bar"}],
                       [{"type": "scatter"}, {"type": "bar"}]]
            )
            
            # Gráfico de pizza - Alocação
            if 'sector_allocation' in data:
                sectors = list(data['sector_allocation'].keys())
                values = list(data['sector_allocation'].values())
                
                fig.add_trace(
                    go.Pie(labels=sectors, values=values, name="Alocação"),
                    row=1, col=1
                )
            
            # Gráfico de barras - Performance
            if 'positions' in data:
                symbols = [pos.get('symbol', '') for pos in data['positions'][:10]]
                returns = [pos.get('return_percent', 0) for pos in data['positions'][:10]]
                
                colors_list = ['green' if r >= 0 else 'red' for r in returns]
                
                fig.add_trace(
                    go.Bar(x=symbols, y=returns, name="Retorno %", 
                          marker_color=colors_list),
                    row=1, col=2
                )
            
            # Atualizar layout
            fig.update_layout(
                title_text="Dashboard Financeiro",
                title_x=0.5,
                height=800,
                showlegend=False
            )
            
            # Salvar dashboard
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            dashboard_path = self.output_dir / f"dashboard_{timestamp}.html"
            
            fig.write_html(str(dashboard_path))
            
            return {
                'success': True,
                'dashboard_path': str(dashboard_path),
                'dashboard_type': 'interactive_html',
                'file_size_mb': round(dashboard_path.stat().st_size / (1024 * 1024), 2),
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na geração do dashboard: {str(e)}'}
    
    def _generate_custom_chart(self, chart_config: Dict[str, Any]) -> Dict[str, Any]:
        """Gera gráfico customizado."""
        if not chart_config:
            return {'success': False, 'error': 'Configuração do gráfico é obrigatória'}
        
        try:
            chart_type = chart_config.get('type', 'line')
            data = chart_config.get('data', {})
            title = chart_config.get('title', 'Gráfico Personalizado')
            
            fig, ax = plt.subplots(figsize=(10, 6))
            
            if chart_type == 'line':
                x_data = data.get('x', [])
                y_data = data.get('y', [])
                ax.plot(x_data, y_data, marker='o', linewidth=2)
                
            elif chart_type == 'bar':
                x_data = data.get('x', [])
                y_data = data.get('y', [])
                ax.bar(x_data, y_data, color=sns.color_palette("husl", len(x_data)))
                
            elif chart_type == 'scatter':
                x_data = data.get('x', [])
                y_data = data.get('y', [])
                ax.scatter(x_data, y_data, alpha=0.7, s=100)
            
            ax.set_title(title, fontsize=16, fontweight='bold')
            ax.set_xlabel(chart_config.get('xlabel', 'X'))
            ax.set_ylabel(chart_config.get('ylabel', 'Y'))
            ax.grid(True, alpha=0.3)
            
            # Salvar gráfico
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            chart_path = self.output_dir / f"custom_chart_{timestamp}.png"
            
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            return {
                'success': True,
                'chart_path': str(chart_path),
                'chart_type': chart_type,
                'file_size_mb': round(chart_path.stat().st_size / (1024 * 1024), 2),
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na geração do gráfico: {str(e)}'}
    
    def _generate_excel_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Gera relatório em Excel."""
        if not data:
            return {'success': False, 'error': 'Dados são obrigatórios'}
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            excel_path = self.output_dir / f"financial_report_{timestamp}.xlsx"
            
            with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
                # Aba de resumo
                if 'portfolio_summary' in data:
                    summary_df = pd.DataFrame([data['portfolio_summary']])
                    summary_df.to_excel(writer, sheet_name='Resumo', index=False)
                
                # Aba de posições
                if 'positions' in data:
                    positions_df = pd.DataFrame(data['positions'])
                    positions_df.to_excel(writer, sheet_name='Posições', index=False)
                
                # Aba de alocação por setor
                if 'sector_allocation' in data:
                    sector_df = pd.DataFrame(list(data['sector_allocation'].items()), 
                                           columns=['Setor', 'Percentual'])
                    sector_df.to_excel(writer, sheet_name='Setores', index=False)
                
                # Aba de análise de risco (se disponível)
                if 'risk_metrics' in data:
                    risk_df = pd.DataFrame([data['risk_metrics']])
                    risk_df.to_excel(writer, sheet_name='Risco', index=False)
            
            return {
                'success': True,
                'excel_path': str(excel_path),
                'file_size_mb': round(excel_path.stat().st_size / (1024 * 1024), 2),
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Erro na geração do Excel: {str(e)}'}
    
    def get_parameters_schema(self) -> Dict[str, Any]:
        """Retorna o schema de parâmetros da ferramenta."""
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "portfolio_report", "market_report", "performance_report",
                        "risk_report", "dashboard", "custom_chart", "excel_report"
                    ],
                    "description": "Tipo de relatório a ser gerado"
                },
                "data": {
                    "type": "object",
                    "description": "Dados para o relatório"
                },
                "format": {
                    "type": "string",
                    "enum": ["pdf", "html", "excel"],
                    "description": "Formato do relatório"
                },
                "chart_config": {
                    "type": "object",
                    "description": "Configuração para gráfico customizado"
                }
            },
            "required": ["action"]
        }
