"""ChromaDB vector store for HS Code semantic search."""
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions
from typing import List, Dict, Optional
import json
from pathlib import Path
from loguru import logger

from config.settings import config
from src.utils.models import TariffRecord, HSCodeCandidate, ConfidenceLevel

class VectorStore:
    """Vector database for HS Code classification using ChromaDB."""
    
    def __init__(self, collection_name: str = "uzbek_tariff"):
        """Initialize ChromaDB client and collection."""
        self.persist_dir = config.chroma_persist_dir
        
        # Create ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Use sentence-transformers for embeddings
        self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="paraphrase-multilingual-MiniLM-L12-v2"  # Supports EN/RU/ZH
        )
        
        # Get or create collection
        try:
            self.collection = self.client.get_collection(
                name=collection_name,
                embedding_function=self.embedding_function
            )
            logger.info(f"Loaded existing collection: {collection_name}")
        except:
            self.collection = self.client.create_collection(
                name=collection_name,
                embedding_function=self.embedding_function,
                metadata={"description": "Uzbek National Tariff HS Codes"}
            )
            logger.info(f"Created new collection: {collection_name}")
    
    def populate_from_tariff_data(self, tariff_records: List[TariffRecord], batch_size: int = 100):
        """
        Populate vector store with tariff data.
        
        Args:
            tariff_records: List of TariffRecord objects
            batch_size: Number of records to process at once
        """
        logger.info(f"Populating vector store with {len(tariff_records)} records...")
        
        documents = []
        metadatas = []
        ids = []
        
        for record in tariff_records:
            # Create searchable text combining multiple languages
            doc_text = f"{record.description_en}"
            if record.description_ru:
                doc_text += f" {record.description_ru}"
            
            documents.append(doc_text)
            
            # Store metadata
            metadatas.append({
                "hs_code": record.hs_code,
                "description_en": record.description_en or "",
                "description_ru": record.description_ru or "",
                "duty_rate": str(record.duty_rate_percent),
                "vat_rate": str(record.vat_rate_percent),
                "cis_free_trade": str(record.cis_free_trade),
                "measurement_unit": record.measurement_unit or "",
                "prohibited": str(record.prohibited),
                "restricted": str(record.restricted)
            })
            
            ids.append(f"hs_{record.hs_code.replace('.', '_')}")
        
        # Add to collection in batches
        for i in range(0, len(documents), batch_size):
            batch_end = min(i + batch_size, len(documents))
            self.collection.add(
                documents=documents[i:batch_end],
                metadatas=metadatas[i:batch_end],
                ids=ids[i:batch_end]
            )
            logger.debug(f"Added batch {i//batch_size + 1}/{(len(documents)-1)//batch_size + 1}")
        
        logger.success(f"✅ Populated {len(documents)} HS Codes into vector store")
    
    def search(self, query: str, top_k: int = 5) -> List[HSCodeCandidate]:
        """
        Search for matching HS Codes using semantic similarity.
        
        Args:
            query: Product description to classify
            top_k: Number of results to return
            
        Returns:
            List of HSCodeCandidate objects with similarity scores
        """
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        candidates = []
        
        if results['distances'] and len(results['distances'][0]) > 0:
            for i in range(len(results['ids'][0])):
                metadata = results['metadatas'][0][i]
                distance = results['distances'][0][i]
                
                # Convert distance to similarity (lower distance = higher similarity)
                # For cosine distance: similarity = 1 - distance
                similarity_score = max(0.0, 1.0 - distance)
                
                # Determine confidence level
                if similarity_score >= 0.85:
                    confidence = ConfidenceLevel.HIGH
                elif similarity_score >= 0.70:
                    confidence = ConfidenceLevel.MEDIUM
                else:
                    confidence = ConfidenceLevel.LOW
                
                candidate = HSCodeCandidate(
                    hs_code=metadata['hs_code'],
                    description_en=metadata.get('description_en'),
                    description_ru=metadata.get('description_ru'),
                    duty_rate_percent=float(metadata.get('duty_rate', 0)),
                    vat_rate_percent=float(metadata.get('vat_rate', 12.0)),
                    cis_free_trade=metadata.get('cis_free_trade', 'False') == 'True',
                    similarity_score=similarity_score,
                    confidence=confidence
                )
                
                candidates.append(candidate)
        
        return candidates
    
    def reset(self):
        """Reset the collection (delete all data)."""
        logger.warning("Resetting vector store...")
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.create_collection(
            name=self.collection.name,
            embedding_function=self.embedding_function
        )
        logger.success("✅ Vector store reset")

if __name__ == "__main__":
    from src.utils.logging import setup_logging
    setup_logging()
    
    # Initialize vector store
    vs = VectorStore()
    
    # Load sample tariff data
    sample_data_path = config.processed_data_dir / "uzbek_tariff_sample.json"
    
    if sample_data_path.exists():
        with open(sample_data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            tariff_records = [TariffRecord(**record) for record in data]
        
        # Populate vector store
        vs.populate_from_tariff_data(tariff_records)
        
        # Test search
        logger.info("\n" + "="*60)
        logger.info("TESTING VECTOR SEARCH:")
        logger.info("="*60)
        
        test_queries = [
            "mobile phone with camera",
            "cotton pants for men",
            "laptop computer",
            "car spare parts"
        ]
        
        for query in test_queries:
            logger.info(f"\nQuery: '{query}'")
            results = vs.search(query, top_k=3)
            for i, candidate in enumerate(results, 1):
                logger.info(f"  {i}. HS {candidate.hs_code} ({candidate.confidence.value})")
                logger.info(f"     Similarity: {candidate.similarity_score:.2%}")
                logger.info(f"     {candidate.description_en}")
    else:
        logger.error(f"Sample data not found at {sample_data_path}")
        logger.info("Run: python -m src.data.scraper first")
