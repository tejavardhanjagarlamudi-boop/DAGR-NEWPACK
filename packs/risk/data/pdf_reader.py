from template.block_template import BlockTemplate
from typing import Type, Dict, Any, List
from pydantic import BaseModel, Field
import os
import re
import json

class PDFReaderInputs(BaseModel):
    file_path: str = Field(..., description="Absolute path to the input PDF file to parse")

class PDFReaderOutputs(BaseModel):
    text: str = Field(description="Full raw text extracted from the PDF document")
    parsed_data: Dict[str, Any] = Field(description="Structured data parsed from the PDF (such as prices, positions, or cash flows)")

class PDFReaderConfig(BaseModel):
    extract_tables: bool = True
    ocr_fallback: bool = False
    encoding: str = "utf-8"

class PDFReaderBlock(BlockTemplate[PDFReaderInputs, PDFReaderOutputs, PDFReaderConfig]):
    """
    Ingests and parses unstructured PDF files to extract raw text and structured data.
    
    This block represents an unstructured ingestion gateway matching DAGR-level 
    document ingestion and OCR pipelines. It loads PDF binaries using pypdf, extracts 
    page-by-page text streams, and performs high-speed lexical parsing to extract tabular 
    financial records, portfolio prices, and security details.
    
    Standard Output Structures:
    - Text: Complete raw string text.
    - Parsed Data: Extracted pricing lists or position records compatible with downstream 
      volatility, VaR, or returns calculation blocks.
    """

    def __init__(self):
        super().__init__()

    def get_block_config(self) -> Type[PDFReaderConfig]:
        return PDFReaderConfig

    def execute(self, *args, **kwargs) -> PDFReaderOutputs:
        """
        Loads the PDF, extracts raw text, and performs structured financial data parsing.
        """
        inputs = self._extract_inputs(*args, **kwargs)
        file_path = inputs.file_path

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Target PDF file not found at: {file_path}")

        extracted_text = ""
        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            for page in reader.pages:
                text_page = page.extract_text()
                if text_page:
                    extracted_text += text_page + "\n"
        except Exception as e:
            # Safe fallback if PDF is encrypted or empty
            extracted_text = f"[Extraction Error: {e}]"

        # Perform lexical regex parsing to extract structured variables
        # We search for financial tables or position metrics inside the raw text.
        # Format example inside PDF text: "Security: TSLA, Price: 220.5, Quantity: 100"
        prices_list = []
        positions_list = []
        
        # Regex search patterns
        price_pattern = re.compile(
            r"(?:security|symbol|asset|ticker):\s*([A-Z0-9]+).*?(?:price):\s*([\d\.]+)", 
            re.IGNORECASE
        )
        position_pattern = re.compile(
            r"(?:security|symbol|asset|ticker):\s*([A-Z0-9]+).*?(?:quantity|qty):\s*(\d+)", 
            re.IGNORECASE
        )

        for line in extracted_text.split("\n"):
            # Price extraction match
            price_match = price_pattern.search(line)
            if price_match:
                symbol = price_match.group(1).upper()
                price_val = float(price_match.group(2))
                prices_list.append({"symbol": symbol, "price": price_val})

            # Position extraction match
            position_match = position_pattern.search(line)
            if position_match:
                symbol = position_match.group(1).upper()
                qty_val = int(position_match.group(2))
                positions_list.append({"symbol": symbol, "quantity": qty_val})

        # Return standardized structured data dictionary along with raw text
        parsed_structure = {
            "prices": prices_list,
            "positions": positions_list,
            "metadata": {
                "file_name": os.path.basename(file_path),
                "file_size_bytes": os.path.getsize(file_path),
                "total_pages": len(reader.pages) if 'reader' in locals() else 0
            }
        }

        return PDFReaderOutputs(
            text=extracted_text,
            parsed_data=parsed_structure
        )

    def get_block_name(self) -> str:
        return "PDF Reader"

    def get_block_description(self) -> str:
        return (
            "\\textbf{Ingests and parses unstructured PDF files.} "
            "Extracts raw text streams and parses key-value metrics, portfolio prices, and security details. "
            "Maps unstructured documents to structured dictionaries compatible with downstream analytical calculation blocks."
        )

    def get_block_inputs(self) -> Type[PDFReaderInputs]:
        return PDFReaderInputs

    def get_block_outputs(self) -> Type[PDFReaderOutputs]:
        return PDFReaderOutputs
