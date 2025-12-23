#!/usr/bin/env python3
"""
Convert extracted Uzbek tariff data to bot-ready JSON format.
"""
import sys
from pathlib import Path
import pandas as pd
import json
from loguru import logger

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.utils.models import TariffRecord
from src.utils.logging import setup_logging

def convert_to_bot_format():
    """Convert Excel/CSV to JSON format for the bot."""
    setup_logging(log_level="INFO")
    
    logger.info("="*70)
    logger.info("🔄 CONVERTING TARIFF DATA TO BOT FORMAT")
    logger.info("="*70)
    
    # Load extracted data
    csv_path = Path("data/raw/uzbek_tariff_extracted.csv")
    
    if not csv_path.exists():
        logger.error(f"❌ File not found: {csv_path}")
        logger.info("Run: python extract_tariff_pdf_fixed.py first")
        return
    
    logger.info(f"Loading: {csv_path}")
    df = pd.read_csv(csv_path, encoding='utf-8-sig')
    
    logger.info(f"Loaded {len(df)} records")
    
    # Convert to TariffRecord objects
    tariff_records = []
    for _, row in df.iterrows():
        try:
            record = TariffRecord(
                hs_code=str(row['hs_code']),
                description_en="", # Empty for now - can add translation later
                description_ru="", # Empty for now
                description_uz=str(row['description_uz']),
                duty_rate_percent=float(row['duty_rate_percent']),
                vat_rate_percent=float(row['vat_rate_percent']),
                measurement_unit="",  # Not in extracted data
                cis_free_trade=False,  # Can be added later
                source_url="lex.uz PQ-3818"
            )
            tariff_records.append(record)
        except Exception as e:
            logger.warning(f"Skipping row: {e}")
            continue
    
    # Save to JSON
    output_path = Path("data/processed/uzbek_tariff.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(
            [record.dict() for record in tariff_records],
            f,
            indent=2,
            ensure_ascii=False,
            default=str
        )
    
    logger.success(f"✅ Saved {len(tariff_records)} records to: {output_path}")
    
    logger.info("\n" + "="*70)
    logger.info("✨ NEXT STEP:")
    logger.info("="*70)
    logger.info("Run: python setup.py")
    logger.info("This will populate your bot's vector database with all HS codes!")
    logger.info("="*70)
    
    return tariff_records

if __name__ == "__main__":
    convert_to_bot_format()
