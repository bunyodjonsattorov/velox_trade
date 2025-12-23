#!/usr/bin/env python3
"""Quick accuracy test - run this after loading new tariff data."""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))

from src.rag.classifier import Classifier
from src.utils.models import LineItem
from src.utils.logging import setup_logging

def main():
    setup_logging(log_level="WARNING")  # Suppress debug logs
    
    # Load test data
    test_path = Path("data/test/test_products.csv")
    if not test_path.exists():
        print("❌ Test data not found")
        return
    
    df = pd.read_csv(test_path)
    classifier = Classifier()
    
    print("="*80)
    print("🧪 ACCURACY TEST")
    print("="*80)
    
    correct = 0
    total = len(df)
    
    for idx, row in df.iterrows():
        item = LineItem(product_description=row['product_description'])
        result = classifier.classify_item(item)
        
        predicted = result.top_candidate.hs_code
        expected = row['expected_hs_code']
        is_correct = predicted == expected
        
        if is_correct:
            correct += 1
            status = '✅'
        else:
            status = '❌'
        
        conf = result.top_candidate.confidence.value
        sim = f"{result.top_candidate.similarity_score:.0%}"
        
        print(f"{status} {row['product_description']:30} | Expected: {expected} | Got: {predicted} | {conf} ({sim})")
    
    accuracy = (correct / total) * 100
    print("="*80)
    print(f"ACCURACY: {correct}/{total} = {accuracy:.1f}%")
    
    if accuracy >= 70:
        print("🎉 Good! Above 70% threshold")
    elif accuracy >= 50:
        print("⚠️  Needs improvement (50-70%)")
    else:
        print("❌ Poor accuracy (<50%) - check tariff data")
    
    print("="*80)

if __name__ == "__main__":
    main()
