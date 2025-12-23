#!/usr/bin/env python3
"""
Extract tariff data from Uzbek customs decree PDF (FIXED VERSION).
Handles the actual 7-column table structure found in the PDF.
"""
import sys
import re
from pathlib import Path
import pdfplumber
import pandas as pd
from loguru import logger

# Add project root  to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.utils.logging import setup_logging

def extract_tariff_from_pdf(pdf_path: Path) -> pd.DataFrame:
    """
    Extract tariff data from PDF.
    
    Actual table format (7 columns):
    - Column 0-1: Empty or row numbers
    - Column 2: HS Code (TIF TN kodi)
    - Column 3: Product name (Tovarlar nomi)
    - Column 4: Duty rate (Boj stavkasi)
    - Column 5-6: Additional columns
    """
    logger.info(f"Processing PDF: {pdf_path.name}")
    
    all_records = []
    
    with pdfplumber.open(pdf_path) as pdf:
        logger.info(f"Total pages: {len(pdf.pages)}")
        
        for page_num, page in enumerate(pdf.pages, 1):
            if page_num % 20 == 0:
                logger.info(f"Processing page {page_num}/{len(pdf.pages)}...")
            
            # Extract tables from page
            tables = page.extract_tables()
            
            for table in tables:
                if not table or len(table) < 2:
                    continue
                
                # Process each row
                for row in table:
                    if not row or len(row) < 5:
                        continue
                    
                    try:
                        # Extract from correct columns (0-indexed)
                        hs_code_raw = str(row[2]) if len(row) > 2 and row[2] else ""
                        description_raw = str(row[3]) if len(row) > 3 and row[3] else ""
                        duty_rate_raw = str(row[4]) if len(row) > 4 and row[4] else ""
                        
                        # Clean HS code
                        hs_code = hs_code_raw.strip()
                        if not hs_code or hs_code == 'None':
                            continue
                        
                        # Skip headers
                        if any(header in hs_code.lower() for header in ['код', 'kodi', 'tn', 'тиф']):
                            continue
                        
                        # Validate HS code (should start with digits)
                        if not re.match(r'^\d', hs_code):
                            continue
                        
                        # Clean HS code more aggressively
                        # Handle multiple codes on same line (e.g., "0902100009,\n0902300009")
                        hs_codes = []
                        for code in hs_code.split(','):
                            clean_code = re.sub(r'[^\d]', '', code.strip())
                            if clean_code and len(clean_code) >= 4:
                                # Format as standard HS code with dots
                                if len(clean_code) >= 10:
                                    formatted = f"{clean_code[:4]}.{clean_code[4:6]}.{clean_code[6:8]}"
                                elif len(clean_code) >= 6:
                                    formatted = f"{clean_code[:4]}.{clean_code[4:6]}.00"
                                else:
                                    formatted = f"{clean_code[:4]}.00.00"
                                hs_codes.append(formatted)
                        
                        if not hs_codes:
                            continue
                        
                        # Clean description
                        description = description_raw.strip().replace('\n', ' ')
                        if not description or description == 'None' or len(description) < 5:
                            continue
                        
                        # Parse duty rate
                        duty_percent = 0.0
                        duty_text = duty_rate_raw.strip()
                        
                        if duty_text and duty_text != 'None':
                            # Look for percentage
                            percent_match = re.search(r'(\d+(?:\.\d+)?)\s*%', duty_text)
                            if percent_match:
                                duty_percent = float(percent_match.group(1))
                            # Look for simple number (assume percentage)
                            elif re.match(r'^\d+$', duty_text):
                                duty_percent = float(duty_text)
                        
                        # Add record for each HS code
                        for hs in hs_codes:
                            all_records.append({
                                'hs_code': hs,
                                'description_uz': description,
                                'duty_rate_percent': duty_percent,
                                'vat_rate_percent': 12.0,
                                'source_page': page_num
                            })
                        
                    except Exception as e:
                        logger.debug(f"Skipping row on page {page_num}: {e}")
                        continue
    
    # Create DataFrame
    df = pd.DataFrame(all_records)
    
    # Remove duplicates (keep first occurrence)
    df = df.drop_duplicates(subset=['hs_code'], keep='first')
    
    # Sort by HS code
    df = df.sort_values('hs_code').reset_index(drop=True)
    
    logger.success(f"✅ Extracted {len(df)} unique HS codes")
    
    return df

def main():
    setup_logging(log_level="INFO")
    
    logger.info("="*70)
    logger.info("🇺🇿 UZBEK TARIFF PDF EXTRACTION (FIXED)")
    logger.info("="*70)
    
    # Find the PDF file
    raw_dir = Path("data/raw")
    pdf_files = list(raw_dir.glob("PQ-3818*.pdf"))
    
    if not pdf_files:
        logger.error("❌ Tariff PDF not found in data/raw/")
        return
    
    pdf_path = pdf_files[0]
    logger.info(f"\n📄 Processing: {pdf_path.name [:80]}...")
    
    # Extract data
    df = extract_tariff_from_pdf(pdf_path)
    
    if df.empty:
        logger.error("❌ No data extracted")
        return
    
    # Save to Excel
    excel_path = Path("data/raw/uzbek_tariff_extracted.xlsx")
    df.to_excel(excel_path, index=False, sheet_name="Tariff")
    logger.success(f"✅ Saved to: {excel_path}")
    
    # Save to CSV
    csv_path = Path("data/raw/uzbek_tariff_extracted.csv")
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    logger.success(f"✅ Saved to: {csv_path}")
    
    # Preview
    logger.info("\n" + "="*70)
    logger.info("📊 PREVIEW (first 20 records):")
    logger.info("="*70)
    print(df.head(20).to_string(index=False))
    
    # Statistics
    logger.info("\n" + "="*70)
    logger.info("📊 STATISTICS:")
    logger.info("="*70)
    logger.info(f"Total HS codes: {len(df)}")
    logger.info(f"Average duty rate: {df['duty_rate_percent'].mean():.1f}%")
    logger.info(f"Max duty rate: {df['duty_rate_percent'].max():.1f}%")
    logger.info(f"Zero duty items: {(df['duty_rate_percent'] == 0).sum()}")
    logger.info(f"Duty 5%: {(df['duty_rate_percent'] == 5).sum()}")
    logger.info(f"Duty 10%: {(df['duty_rate_percent'] == 10).sum()}")
    logger.info(f"Duty 15%: {(df['duty_rate_percent'] == 15).sum()}")
    logger.info(f"Duty 20%: {(df['duty_rate_percent'] == 20).sum()}")
    logger.info(f"Duty 30%: {(df['duty_rate_percent'] == 30).sum()}")
    
    logger.info("\n" + "="*70)
    logger.info("✨ SUCCESS! Next steps:")
    logger.info("="*70)
    logger.info("1. Review: data/raw/uzbek_tariff_extracted.xlsx")
    logger.info("2. (Optional) Translate to English/Russian")
    logger.info("3. Convert to bot format: see conversion script")
    logger.info("="*70)

if __name__ == "__main__":
    main()
