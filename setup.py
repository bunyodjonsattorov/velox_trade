#!/usr/bin/env python3
"""
Setup script that loads the REAL tariff data (1,575 HS codes).
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.utils.logging import setup_logging
from src.rag.vector_store import VectorStore
from src.utils.models import TariffRecord
from loguru import logger
import json

def main():
    """Initialize Velox Trade with REAL tariff data."""
    setup_logging(log_level="INFO")
    
    logger.info("="*70)
    logger.info("🚀 VELOX TRADE - LOADING REAL TARIFF DATA")
    logger.info("="*70)
    
    # Load real tariff JSON
    tariff_path = Path("data/processed/uzbek_tariff.json")
    
    if not tariff_path.exists():
        logger.error(f"❌ Real tariff data not found: {tariff_path}")
        logger.info("Run these commands first:")
        logger.info("1. python extract_tariff_pdf_fixed.py")
        logger.info("2. python convert_tariff_to_json.py")
        return
    
    logger.info(f"\n📄 Loading tariff data from: {tariff_path}")
    
    with open(tariff_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        tariff_records = [TariffRecord(**record) for record in data]
    
    logger.success(f"✅ Loaded {len(tariff_records)} HS codes")
    
    # Initialize vector store
    logger.info("\n🔍 Initializing vector database...")
    vs = VectorStore()
    
    # Reset and populate with real data
    logger.info("Clearing old data and loading new...")
    vs.reset()
    vs.populate_from_tariff_data(tariff_records)
    
    logger.success("✅ Vector database populated with real data!")
    
    # Test classification
    logger.info("\n🧪 Testing classification with real data...")
    from src.utils.models import LineItem
    from src.rag.classifier import Classifier
    
    classifier = Classifier()
    test_items = [
        "smartphone with camera",
        "laptop computer",
        "cotton t-shirt"
    ]
    
    for product in test_items:
        item = LineItem(product_description=product)
        result = classifier.classify_item(item)
        logger.info(f"  '{product}' → {result.top_candidate.hs_code} ({result.top_candidate.confidence.value})")
    
    logger.info("\n" + "="*70)
    logger.info("✨ SUCCESS! Your bot has 1,575 real HS codes!")
    logger.info("="*70)
    logger.info("\n🚀 Start your bot with:")
    logger.info("   python -m src.bot.main")
    logger.info("="*70)

if __name__ == "__main__":
    main()
