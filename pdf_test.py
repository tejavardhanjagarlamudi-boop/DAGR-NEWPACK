import os
import sys
import logging
from packs.risk.data.pdf_reader import PDFReaderBlock, PDFReaderInputs
from packs.risk.data.pdf_generator import PDFGeneratorBlock, PDFGeneratorInputs
from runtime.dag.dag import DAG, DAGNode

# Configure logging to console
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("PDFVerificationSuite")

def create_mock_input_pdf(file_path: str):
    """Creates a mock unstructured PDF file containing financial records to test the Reader."""
    logger.info(f"Generating mock input PDF at: {file_path}")
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors

    doc = SimpleDocTemplate(file_path, pagesize=letter)
    styles = getSampleStyleSheet()

    story = []
    title_style = ParagraphStyle(
        name='Title',
        fontName='Helvetica-Bold',
        fontSize=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=15
    )
    body_style = ParagraphStyle(
        name='Body',
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#334155")
    )

    story.append(Paragraph("Unstructured Raw Financial Ledger", title_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph("This is a mock unstructured position log file compiled from multiple brokers.", body_style))
    story.append(Spacer(1, 10))

    # Add pricing and quantity lines that matches the regex patterns in PDFReaderBlock:
    # "Security: TSLA, Price: 220.5, Quantity: 100"
    story.append(Paragraph("Security: TSLA, Price: 220.50, Quantity: 500", body_style))
    story.append(Paragraph("Security: AAPL, Price: 175.25, Quantity: 1200", body_style))
    story.append(Paragraph("Security: GOOG, Price: 142.10, Quantity: 800", body_style))
    story.append(Paragraph("Security: MSFT, Price: 380.40, Quantity: 450", body_style))

    doc.build(story)
    logger.info("Mock input PDF generated successfully!")

def run_pdf_verification_suite():
    input_pdf_path = "mock_portfolio_ledger.pdf"
    output_pdf_path = "compiled_risk_report.pdf"

    print("\n" + "="*80)
    print("D.A.G.R PLATFORM PDF WORKFLOW VERIFICATION SUITE")
    print("="*80)

    try:
        # Step 1: Create dummy PDF input file
        create_mock_input_pdf(input_pdf_path)

        print("\n" + "-"*80)
        print("STAGE 1: VERIFYING PDF READER BLOCK")
        print("-"*80)
        
        # Instantiate and configure PDF Reader
        reader_block = PDFReaderBlock()
        # Mock configure step
        from pydantic import BaseModel
        class DummyConfig(BaseModel):
            extract_tables: bool = True
            ocr_fallback: bool = False
            encoding: str = "utf-8"
        reader_block.set_config(DummyConfig())

        # Execute Reader
        reader_inputs = PDFReaderInputs(file_path=input_pdf_path)
        reader_outputs = reader_block.execute(reader_inputs)

        print("\n[Raw Text Extracted from PDF]:")
        print(reader_outputs.text.strip())

        print("\n[Structured Data Parsed from PDF]:")
        import json
        print(json.dumps(reader_outputs.parsed_data, indent=2))

        # Asserts
        assert len(reader_outputs.parsed_data["prices"]) > 0, "Failed to parse security prices!"
        assert len(reader_outputs.parsed_data["positions"]) > 0, "Failed to parse portfolio positions!"
        
        # Extract parsed details for Stage 2
        parsed_prices = reader_outputs.parsed_data["prices"]
        parsed_positions = reader_outputs.parsed_data["positions"]
        
        print("\n[SUCCESS] PDFReaderBlock successfully loaded, read text, and parsed unstructured parameters!")

        print("\n" + "-"*80)
        print("STAGE 2: VERIFYING PDF GENERATOR BLOCK")
        print("-"*80)

        # Instantiate and configure PDF Generator
        generator_block = PDFGeneratorBlock()
        class GeneratorConfig(BaseModel):
            page_size: str = "letter"
            theme_color: str = "navy"
        generator_block.set_config(GeneratorConfig())

        # Build mock calculation inputs
        mock_metrics = {
            "daily_returns_mean": 0.0012,
            "portfolio_daily_volatility": 0.0154,
            "historical_simulation_var_99": -0.0345,
            "expected_shortfall_99": -0.0421
        }
        
        # Build composite records of pricing and positions to display in grid
        composite_records = []
        for i in range(min(len(parsed_prices), len(parsed_positions))):
            price_row = parsed_prices[i]
            pos_row = parsed_positions[i]
            composite_records.append({
                "asset": price_row["symbol"],
                "market_price": price_row["price"],
                "quantity": pos_row["quantity"],
                "asset_value": price_row["price"] * pos_row["quantity"]
            })

        generator_inputs = PDFGeneratorInputs(
            output_path=output_pdf_path,
            title="D.A.G.R Quantitative Risk Analytics Report",
            metrics=mock_metrics,
            data_records=composite_records
        )

        generator_outputs = generator_block.execute(generator_inputs)
        print(f"\nReport generated successfully! Output saved to: {generator_outputs.pdf_path}")

        # Asserts
        assert os.path.exists(output_pdf_path), "PDF Report file was not written to disk!"
        assert os.path.getsize(output_pdf_path) > 0, "Generated PDF is empty (0 bytes)!"

        print("\n[SUCCESS] PDFGeneratorBlock successfully compiled tabular grids, spacer lines, and styling styles into a physical PDF document!")

        print("\n" + "="*80)
        print("ALL PDF CAPABILITIES VERIFIED SUCCESSFULLY!")
        print("="*80 + "\n")

    finally:
        # Cleanup temporary files
        if os.path.exists(input_pdf_path):
            os.remove(input_pdf_path)
            logger.info(f"Cleaned up temporary input file: {input_pdf_path}")

if __name__ == "__main__":
    run_pdf_verification_suite()
