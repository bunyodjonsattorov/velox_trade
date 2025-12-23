"""PDF parsing and OCR module."""
import camelot
import pdfplumber
from typing import List, Optional, Dict, Any
from pathlib import Path
from loguru import logger
import pytesseract
from PIL import Image
import io

from src.utils.models import LineItem, Invoice

class InvoiceParser:
    """Extract line items from PDF invoices."""
    
    def __init__(self):
        """Initialize parser."""
        pass
    
    def parse_pdf(self, pdf_path: Path) -> Invoice:
        """
        Parse PDF invoice and extract line items.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Invoice object with extracted line items
        """
        logger.info(f"Parsing invoice: {pdf_path.name}")
        
        # Try structured table extraction first (Camelot)
        line_items = self._extract_with_camelot(pdf_path)
        
        # Fallback to pdfplumber if Camelot fails
        if not line_items:
            logger.warning("Camelot extraction failed, trying pdfplumber...")
            line_items = self._extract_with_pdfplumber(pdf_path)
        
        # Create invoice object
        invoice = Invoice(
            invoice_id=pdf_path.stem,
            line_items=line_items,
            raw_file_path=str(pdf_path)
        )
        
        logger.success(f"✅ Extracted {len(line_items)} line items")
        return invoice
    
    def _extract_with_camelot(self, pdf_path: Path) -> List[LineItem]:
        """Extract tables using Camelot (best for ruled tables)."""
        line_items = []
        
        try:
            # Read tables from PDF
            tables = camelot.read_pdf(
                str(pdf_path),
                flavor='lattice',  # For tables with borders
                pages='all'
            )
            
            logger.info(f"Found {len(tables)} tables in PDF")
            
            for table_idx, table in enumerate(tables):
                df = table.df
                logger.debug(f"Table {table_idx + 1} shape: {df.shape}")
                
                # Skip if table is too small
                if df.shape[0] < 2:
                    continue
                
                # Heuristic: Look for columns that might contain product descriptions
                # This is a PLACEHOLDER - you need to customize based on real invoice formats
                for idx, row in df.iterrows():
                    if idx == 0:  # Skip header row
                        continue
                    
                    # Extract data (adjust column indices based on your actual invoices)
                    try:
                        item = LineItem(
                            product_description=str(row.get(1, '')).strip(),  # Column 1 often has description
                            quantity=self._safe_float(row.get(2, '')),
                            unit_price=self._safe_float(row.get(3, '')),
                            total_price=self._safe_float(row.get(4, '')),
                            raw_text=' | '.join([str(v) for v in row.values if str(v).strip()])
                        )
                        
                        # Only add if description is non-empty
                        if item.product_description and len(item.product_description) > 3:
                            line_items.append(item)
                    except Exception as e:
                        logger.debug(f"Skipping row {idx}: {e}")
                        continue
        
        except Exception as e:
            logger.error(f"Camelot extraction failed: {e}")
        
        return line_items
    
    def _extract_with_pdfplumber(self, pdf_path: Path) -> List[LineItem]:
        """Extract tables using pdfplumber (fallback method)."""
        line_items = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    # Extract tables
                    tables = page.extract_tables()
                    
                    for table in tables:
                        if not table or len(table) < 2:
                            continue
                        
                        # Skip header
                        for row in table[1:]:
                            if not row or len(row) < 2:
                                continue
                            
                            try:
                                item = LineItem(
                                    product_description=str(row[0] if len(row) > 0 else '').strip(),
                                    quantity=self._safe_float(row[1] if len(row) > 1 else ''),
                                    unit_price=self._safe_float(row[2] if len(row) > 2 else ''),
                                    total_price=self._safe_float(row[3] if len(row) > 3 else ''),
                                    raw_text=' | '.join([str(v) for v in row if v])
                                )
                                
                                if item.product_description and len(item.product_description) > 3:
                                    line_items.append(item)
                            except Exception as e:
                                logger.debug(f"Skipping row: {e}")
                                continue
        
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {e}")
        
        return line_items
    
    def _safe_float(self, value: Any) -> Optional[float]:
        """Safely convert value to float."""
        if not value or value == '':
            return None
        
        try:
            # Remove common formatting characters
            cleaned = str(value).replace(',', '').replace('$', '').replace('€', '').strip()
            return float(cleaned)
        except:
            return None

if __name__ == "__main__":
    from src.utils.logging import setup_logging
    setup_logging()
    
    parser = InvoiceParser()
    
    logger.info("\n" + "="*60)
    logger.info("INVOICE PARSER TEST")
    logger.info("="*60)
    logger.info("\nTo test this module:")
    logger.info("1. Place a sample PDF invoice in data/raw/")
    logger.info("2. Run: parser.parse_pdf(Path('data/raw/sample_invoice.pdf'))")
    logger.info("\n" + "="*60)
