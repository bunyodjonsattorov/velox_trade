"""HS Code classification engine using RAG + LLM."""
import time
from typing import List, Optional
from loguru import logger
from openai import OpenAI

from config.settings import config
from src.utils.models import (
    LineItem, 
    ClassificationResult, 
    HSCodeCandidate,
    ConfidenceLevel
)
from src.rag.vector_store import VectorStore

class Classifier:
    """HS Code classification using Hybrid RAG + LLM approach."""
    
    def __init__(self):
        """Initialize classifier."""
        self.vector_store = VectorStore()
        self.client = OpenAI(api_key=config.openai_api_key)
        self.min_confidence = config.min_confidence_threshold
        self.top_k = config.top_k_results
    
    def classify_item(self, line_item: LineItem) -> ClassificationResult:
        """
        Classify a single line item to HS Code.
        
        Args:
            line_item: LineItem to classify
            
        Returns:
            ClassificationResult with top candidate and alternatives
        """
        start_time = time.time()
        
        logger.info(f"Classifying: '{line_item.product_description}'")
        
        # Step 1: Vector search to get candidates
        candidates = self.vector_store.search(
            query=line_item.product_description,
            top_k=self.top_k
        )
        
        if not candidates:
            logger.warning("No candidates found in vector search")
            return ClassificationResult(
                line_item=line_item,
                top_candidate=HSCodeCandidate(
                    hs_code="0000.00.00",
                    description_en="No match found",
                    similarity_score=0.0,
                    confidence=ConfidenceLevel.LOW
                ),
                all_candidates=[],
                processing_time_seconds=time.time() - start_time,
                needs_human_review=True
            )
        
        top_candidate = candidates[0]
        top_score = top_candidate.similarity_score
        second_score = candidates[1].similarity_score if len(candidates) > 1 else 0.0
        
        # Step 2: Determine if LLM validation is needed
        needs_llm = False
        if top_score < 0.85:
            needs_llm = True
        elif (top_score - second_score) < 0.15:
            needs_llm = True  # Ambiguous - multiple similar candidates
        
        # Step 3: LLM validation (if needed and API key available)
        if needs_llm and config.openai_api_key:
            logger.info("Running LLM validation...")
            top_candidate = self._llm_validate(line_item, candidates)
        
        # Step 4: Determine if human review is needed
        needs_human_review = (top_candidate.confidence == ConfidenceLevel.LOW)
        
        result = ClassificationResult(
            line_item=line_item,
            top_candidate=top_candidate,
            all_candidates=candidates,
            processing_time_seconds=time.time() - start_time,
            needs_human_review=needs_human_review
        )
        
        logger.success(
            f"✅ Classified as HS {top_candidate.hs_code} "
            f"({top_candidate.confidence.value}, score: {top_candidate.similarity_score:.2%})"
        )
        
        return result
    
    def _llm_validate(
        self, 
        line_item: LineItem, 
        candidates: List[HSCodeCandidate]
    ) -> HSCodeCandidate:
        """
        Use LLM to select the best HS Code from candidates.
        
        Args:
            line_item: The product to classify
            candidates: Top K candidates from vector search
            
        Returns:
            Best HSCodeCandidate with reasoning
        """
        # Format candidates for prompt
        candidates_text = "\n".join([
            f"{i+1}. HS Code: {c.hs_code}\n   Description: {c.description_en}\n   Similarity: {c.similarity_score:.2%}"
            for i, c in enumerate(candidates[:3])  # Only send top 3 to LLM
        ])
        
        prompt = f"""You are an expert customs classification specialist for Uzbekistan.

Product to classify: "{line_item.product_description}"

Top candidates from database:
{candidates_text}

Task: Select the MOST ACCURATE HS Code for this product. Consider:
1. Product function and purpose
2. Material composition (if mentioned)
3. Uzbek National Tariff classification rules

Respond in this EXACT format:
HS_CODE: [10-digit code]
REASONING: [One sentence explaining why this is correct]
CONFIDENCE: [high/medium/low]"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",  # or "gpt-4-turbo" or "gpt-4"
                max_tokens=300,
                temperature=0.0,  # Deterministic
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = response.choices[0].message.content
            
            # Parse response
            selected_hs_code = None
            reasoning = ""
            llm_confidence = ConfidenceLevel.MEDIUM
            
            for line in response_text.split('\n'):
                if line.startswith('HS_CODE:'):
                    selected_hs_code = line.split(':', 1)[1].strip()
                elif line.startswith('REASONING:'):
                    reasoning = line.split(':', 1)[1].strip()
                elif line.startswith('CONFIDENCE:'):
                    conf_str = line.split(':', 1)[1].strip().lower()
                    if 'high' in conf_str:
                        llm_confidence = ConfidenceLevel.HIGH
                    elif 'low' in conf_str:
                        llm_confidence = ConfidenceLevel.LOW
            
            # Find the matching candidate
            for candidate in candidates:
                if candidate.hs_code == selected_hs_code:
                    candidate.reasoning = reasoning
                    candidate.confidence = llm_confidence
                    return candidate
            
            # If no match, return top candidate with LLM reasoning
            candidates[0].reasoning = reasoning
            candidates[0].confidence = llm_confidence
            return candidates[0]
        
        except Exception as e:
            logger.error(f"LLM validation failed: {e}")
            return candidates[0]  # Fallback to vector search result
    
    def classify_batch(self, line_items: List[LineItem]) -> List[ClassificationResult]:
        """Classify multiple line items."""
        results = []
        for item in line_items:
            result = self.classify_item(item)
            results.append(result)
        return results

if __name__ == "__main__":
    from src.utils.logging import setup_logging
    setup_logging()
    
    # Test classification
    classifier = Classifier()
    
    test_items = [
        LineItem(product_description="Apple iPhone 15 Pro Max 256GB"),
        LineItem(product_description="Men's cotton jeans blue color"),
        LineItem(product_description="Dell laptop computer 15 inch"),
    ]
    
    logger.info("\n" + "="*60)
    logger.info("TESTING CLASSIFIER")
    logger.info("="*60)
    
    for item in test_items:
        logger.info(f"\n{'='*60}")
        result = classifier.classify_item(item)
        
        logger.info(f"\nProduct: {item.product_description}")
        logger.info(f"HS Code: {result.top_candidate.hs_code}")
        logger.info(f"Confidence: {result.top_candidate.confidence.value}")
        logger.info(f"Duty Rate: {result.top_candidate.duty_rate_percent}%")
        logger.info(f"CIS Free Trade: {result.top_candidate.cis_free_trade}")
        if result.top_candidate.reasoning:
            logger.info(f"Reasoning: {result.top_candidate.reasoning}")
        logger.info(f"Processing Time: {result.processing_time_seconds:.2f}s")
        logger.info(f"Needs Review: {result.needs_human_review}")
