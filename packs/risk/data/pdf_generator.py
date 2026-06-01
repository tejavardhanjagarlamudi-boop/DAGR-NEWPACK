from template.block_template import BlockTemplate
from typing import Type, Dict, Any, List
from pydantic import BaseModel, Field
import os

class PDFGeneratorInputs(BaseModel):
    output_path: str = Field(..., description="Target file path to write the compiled PDF document")
    title: str = Field("D.A.G.R Portfolio Risk Report", description="Header title of the generated report")
    metrics: Dict[str, Any] = Field(default_factory=dict, description="Calculated financial metrics (e.g. Volatility, VaR)")
    data_records: List[Dict[str, Any]] = Field(default_factory=list, description="Tabular data records to display inside the PDF report")

class PDFGeneratorOutputs(BaseModel):
    pdf_path: str = Field(description="Absolute path of the successfully generated PDF document")

class PDFGeneratorConfig(BaseModel):
    page_size: str = "letter"
    theme_color: str = "navy"  # options: navy, slate, charcoal

class PDFGeneratorBlock(BlockTemplate[PDFGeneratorInputs, PDFGeneratorOutputs, PDFGeneratorConfig]):
    """
    Formulates, formats, and compiles live quantitative metrics into a stunning corporate PDF report.
    
    This block represents a presentation-tier reporting gateway matching DAGR-level 
    Notepad and Action Hub exports. It consumes tabular position lists, risk outcomes, and 
    headers, designs an elegant layout template, and compiles it into a physically downloadable 
    PDF file on disk using ReportLab.
    
    Standard Visual Specs:
    - Elegant multi-layered typography using Helvetica.
    - Solid dark slate banner headers with alternating light-grey rows.
    - Visual separators, custom metadata timestamps, and perfect page margins.
    """

    def __init__(self):
        super().__init__()

    def get_block_config(self) -> Type[PDFGeneratorConfig]:
        return PDFGeneratorConfig

    def execute(self, *args, **kwargs) -> PDFGeneratorOutputs:
        """
        Builds a beautiful PDF document utilizing ReportLab's flowable objects.
        """
        inputs = self._extract_inputs(*args, **kwargs)
        output_path = inputs.output_path
        title = inputs.title
        metrics = inputs.metrics or {}
        data_records = inputs.data_records or []
        config = self.get_config()

        # Ensure parent directory exists
        parent_dir = os.path.dirname(output_path)
        if parent_dir and not os.path.exists(parent_dir):
            os.makedirs(parent_dir, exist_ok=True)

        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from datetime import datetime

        # Define page size
        page_size_obj = letter if config.page_size.lower() == "letter" else A4
        doc = SimpleDocTemplate(
            output_path, 
            pagesize=page_size_obj,
            rightMargin=54, leftMargin=54,
            topMargin=54, bottomMargin=54
        )

        styles = getSampleStyleSheet()
        
        # Define curating HSL-inspired palette colors
        primary_color = colors.HexColor("#0F172A")    # Deep Slate
        accent_color = colors.HexColor("#0284C7")     # Cobalt Blue
        light_bg = colors.HexColor("#F8FAFC")         # Soft White/Grey
        border_color = colors.HexColor("#CBD5E1")     # Cool Grey

        # Define customized Paragraph styles
        title_style = ParagraphStyle(
            name='ReportTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=24,
            leading=28,
            textColor=primary_color,
            spaceAfter=15
        )
        
        subtitle_style = ParagraphStyle(
            name='ReportSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=10,
            leading=12,
            textColor=colors.HexColor("#64748B"),
            spaceAfter=25
        )

        heading_style = ParagraphStyle(
            name='SectionHeading',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=14,
            leading=18,
            textColor=accent_color,
            spaceBefore=15,
            spaceAfter=10,
            keepWithNext=True
        )

        body_style = ParagraphStyle(
            name='ReportBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#334155")
        )

        table_header_style = ParagraphStyle(
            name='TableHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10,
            textColor=colors.white
        )

        table_body_style = ParagraphStyle(
            name='TableBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            textColor=colors.HexColor("#1E293B")
        )

        # Assemble the Story
        story = []

        # Title Block
        story.append(Paragraph(title, title_style))
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        story.append(Paragraph(f"D.A.G.R Platform Analytics • In-Memory Stitched Output • Generated at: {current_time}", subtitle_style))

        # Horizontal Divider Line using thin Table
        story.append(Table([[""]], colWidths=[504], rowHeights=[2], style=TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), accent_color),
            ('BOTTOMPADDING', (0,0), (-1,-1), 0),
            ('TOPPADDING', (0,0), (-1,-1), 0),
        ])))
        story.append(Spacer(1, 15))

        # 1. Executive Summary & Core Metrics
        story.append(Paragraph("Executive Summary & Risk Metrics", heading_style))
        story.append(Paragraph(
            "Below are the calculated portfolio risk profiles generated dynamically by the D.A.G.R Directed Acyclic Graph Runtime. "
            "All output metrics were mapped Ontologically between connected data ingestions and analytics engines.", 
            body_style
        ))
        story.append(Spacer(1, 10))

        # Metrics Grid Table
        if metrics:
            metric_data = [
                [Paragraph("<b>Metric Name</b>", table_header_style), Paragraph("<b>Calculated Value</b>", table_header_style)]
            ]
            for key, val in metrics.items():
                formatted_key = str(key).replace("_", " ").title()
                formatted_val = f"{val:.4f}" if isinstance(val, float) else str(val)
                metric_data.append([
                    Paragraph(formatted_key, table_body_style),
                    Paragraph(formatted_val, table_body_style)
                ])

            metrics_table = Table(metric_data, colWidths=[250, 254])
            metrics_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), primary_color),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6),
                ('TOPPADDING', (0,0), (-1,-1), 6),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, light_bg]),
                ('BOX', (0,0), (-1,-1), 1, border_color),
                ('INNERGRID', (0,0), (-1,-1), 0.5, border_color),
            ]))
            story.append(metrics_table)
            story.append(Spacer(1, 20))

        # 2. Detailed Data Records
        if data_records:
            story.append(Paragraph("Detailed Position & Pricing Breakdown", heading_style))
            story.append(Paragraph("The ledger contains individual asset records extracted from the unstructured data stream:", body_style))
            story.append(Spacer(1, 10))

            # Retrieve headers from dict keys
            sample_keys = list(data_records[0].keys())
            header_row = [Paragraph(f"<b>{str(k).upper()}</b>", table_header_style) for k in sample_keys]
            records_data = [header_row]

            for row in data_records:
                record_row = []
                for k in sample_keys:
                    val = row.get(k, "")
                    formatted_val = f"{val:.2f}" if isinstance(val, float) else str(val)
                    record_row.append(Paragraph(formatted_val, table_body_style))
                records_data.append(record_row)

            # Auto-compute columns to fit page nicely
            num_cols = len(sample_keys)
            col_width = 504.0 / num_cols
            records_table = Table(records_data, colWidths=[col_width] * num_cols)
            records_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), accent_color),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                ('TOPPADDING', (0,0), (-1,-1), 5),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, light_bg]),
                ('BOX', (0,0), (-1,-1), 1, border_color),
                ('INNERGRID', (0,0), (-1,-1), 0.5, border_color),
            ]))
            story.append(records_table)
            story.append(Spacer(1, 15))

        # Platform Footer / Sign off
        story.append(Spacer(1, 25))
        story.append(Paragraph(
            "<b>Compliance Notice:</b> This report contains internal, highly private enterprise analytics. "
            "Unsanitized distribution outside authorized boundaries is strictly prohibited under active compliance guardrails.", 
            ParagraphStyle(
                name='ReportFooter',
                parent=styles['Normal'],
                fontName='Helvetica-Oblique',
                fontSize=8,
                textColor=colors.HexColor("#94A3B8"),
                alignment=1 # Centered
            )
        ))

        # Build PDF
        doc.build(story)

        return PDFGeneratorOutputs(
            pdf_path=os.path.abspath(output_path)
        )

    def get_block_name(self) -> str:
        return "PDF Generator"

    def get_block_description(self) -> str:
        return (
            "\\textbf{Formulates and compiles analysis metrics into a stunning corporate PDF report.} "
            "Formats dynamic calculation headers, paragraph grids, and tabular asset records. "
            "Exports physically styled document binaries to disk using ReportLab flowables."
        )

    def get_block_inputs(self) -> Type[PDFGeneratorInputs]:
        return PDFGeneratorInputs

    def get_block_outputs(self) -> Type[PDFGeneratorOutputs]:
        return PDFGeneratorOutputs
