"""Configuration management for Velox Trade."""
import os
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config(BaseModel):
    """Application configuration."""
    
    # API Keys
    openai_api_key: str = Field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    telegram_bot_token: str = Field(default_factory=lambda: os.getenv("TELEGRAM_BOT_TOKEN", ""))
    
    # Database
    database_url: str = Field(default_factory=lambda: os.getenv("DATABASE_URL", "postgresql://localhost:5432/velox_trade"))
    
    # ChromaDB
    chroma_persist_dir: Path = Field(default_factory=lambda: Path(os.getenv("CHROMA_PERSIST_DIR", "./data/chromadb")))
    
    # Application
    environment: str = Field(default_factory=lambda: os.getenv("ENVIRONMENT", "development"))
    log_level: str = Field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    max_invoice_size_mb: int = Field(default_factory=lambda: int(os.getenv("MAX_INVOICE_SIZE_MB", "50")))
    
    # OCR
    tesseract_lang: str = Field(default_factory=lambda: os.getenv("TESSERACT_LANG", "eng+rus+chi_sim"))
    paddle_ocr_enabled: bool = Field(default_factory=lambda: os.getenv("PADDLE_OCR_ENABLED", "true").lower() == "true")
    
    # Classification
    min_confidence_threshold: float = Field(default_factory=lambda: float(os.getenv("MIN_CONFIDENCE_THRESHOLD", "0.70")))
    top_k_results: int = Field(default_factory=lambda: int(os.getenv("TOP_K_RESULTS", "5")))
    
    # Paths
    project_root: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent)
    data_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent / "data")
    raw_data_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent / "data" / "raw")
    processed_data_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent / "data" / "processed")
    
    class Config:
        arbitrary_types_allowed = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Create directories if they don't exist
        self.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        self.processed_data_dir.mkdir(parents=True, exist_ok=True)

# Global config instance
config = Config()
