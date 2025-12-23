# 🚀 Velox Trade - AI HS Code Classifier

**Automated HS Code classification for Uzbek customs using AI**

Velox Trade is an AI-powered Telegram bot that automatically classifies products to their correct HS (Harmonized System) codes, calculates duty rates, and processes commercial invoices for Uzbekistan customs clearance.

---

## ✨ Features

- 📱 **Telegram Bot** - Easy access via mobile
- 🤖 **AI Classification** - GPT-4o + semantic vector search  
- 📄 **PDF Processing** - Automatic invoice parsing
- 🇺🇿 **Uzbek Tariff** - 1,575 official HS codes loaded
- ⚡ **Fast** - 2-3 seconds per classification
- 💰 **Duty Calculation** - Automatic rate calculation

---

## 🚀 Quick Start

### **1. Installation**

```bash
# Clone and setup
cd velox-trade
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### **2. Configuration**

```bash
# Copy environment template
cp .env.example .env

# Add your API keys to .env:
# - OPENAI_API_KEY (from platform.openai.com)
# - TELEGRAM_BOT_TOKEN (from @BotFather)
```

### **3. Load Tariff Data**

```bash
# Load 1,575 real Uzbek HS codes into database
python setup.py
```

### **4. Start Bot**

```bash
# Run Telegram bot
python -m src.bot.main
```

**That's it!** Your bot is live. Find it on Telegram and start classifying! 🎉

---

## 📊 Data Pipeline

### **Extract tariff from official PDF:**
```bash
python extract_tariff.py
# Processes official Uzbek customs decree (PQ-3818)
# Extracts 1,575 HS codes with duty rates
# Saves to data/raw/uzbek_tariff_extracted.xlsx
```

### **Convert to bot format:**
```bash
python convert_tariff.py
# Converts Excel → JSON
# Saves to data/processed/uzbek_tariff.json
```

### **Load into bot:**
```bash
python setup.py
# Populates ChromaDB vector database
# Creates embeddings for semantic search
```

---

## 🧪 Testing

### **Run accuracy tests:**
```bash
# Test with Uzbek product names
python tests/test_accuracy_uz.py

# Test with English product names  
python tests/test_accuracy_en.py
```

### **Manual testing:**
Open Telegram, message your bot:
```
/start
/help
/classify smartfon
```

Or upload a PDF invoice for automatic classification.

---

## 📁 Project Structure

```
velox-trade/
├── setup.py              # 🔧 Load tariff data
├── extract_tariff.py     # 📊 Extract from PDF
├── convert_tariff.py     # 🔄 Convert to JSON
│
├── config/
│   └── settings.py       # ⚙️  Configuration
│
├── src/
│   ├── bot/
│   │   └── main.py       # 🤖 Telegram bot
│   ├── ocr/
│   │   └── parser.py     # 📄 PDF parsing
│   ├── rag/
│   │   ├── classifier.py # 🧠 AI classification
│   │   └── vector_store.py # 🔍 Vector search
│   ├── data/
│   │   └── scraper.py    # 🌐 Data scraping
│   └── utils/
│       ├── models.py     # 📦 Data models
│       └── logging.py    # 📝 Logging
│
├── tests/
│   ├── test_accuracy_uz.py  # 🧪 Uzbek tests
│   └── test_accuracy_en.py  # 🧪 English tests
│
└── data/
    ├── raw/              # PDF files, Excel
    ├── processed/        # JSON tariff data
    ├── chromadb/         # Vector database
    └── test/             # Test datasets
```

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **LLM** | OpenAI GPT-4o |
| **Vector DB** | ChromaDB |
| **Embeddings** | Sentence-Transformers (multilingual) |
| **Bot Framework** | python-telegram-bot |
| **OCR** | Camelot + pdfplumber |
| **Data Models** | Pydantic |
| **Logging** | Loguru |

---

## 📖 Usage

### **Via Telegram Bot:**

**Commands:**
- `/start` - Welcome message
- `/help` - Usage instructions
- `/classify <product>` - Classify a product

**PDF Upload:**
1. Click 📎 attachment
2. Select invoice PDF
3. Get automatic classification

**Feedback:**
- Click ✅ if correct
- Click ❌ if wrong

### **Via Python API:**

```python
from src.rag.classifier import Classifier
from src.utils.models import LineItem

classifier = Classifier()
item = LineItem(product_description="smartphone")
result = classifier.classify_item(item)

print(f"HS Code: {result.top_candidate.hs_code}")
print(f"Confidence: {result.top_candidate.confidence.value}")
print(f"Duty Rate: {result.top_candidate.duty_rate_percent}%")
```

---

## 🎯 Tariff Data

**Current Database:**
- **1,575** unique HS codes
- **Source:** Presidential Decree PQ-3818 (Lex.uz)
- **Coverage:** All major import categories
- **Language:** Uzbek descriptions
- **Duty Rates:** 0% to 30%
- **VAT:** 12% standard rate

**Add more data:**
1. Download official tariff Excel/PDF
2. Place in `data/raw/`
3. Run `python extract_tariff.py`
4. Run `python convert_tariff.py`
5. Run `python setup.py`

---

## 🔑 Environment Variables

Required in `.env`:

```bash
# OpenAI API
OPENAI_API_KEY=sk-...

# Telegram Bot
TELEGRAM_BOT_TOKEN=1234567890:ABC...

# Optional
DATABASE_URL=postgresql://localhost/velox
ENVIRONMENT=development
LOG_LEVEL=INFO
```

---

## 📊 Performance

- **Classification Speed:** 2-3 seconds
- **Accuracy (target):** 75-85%
- **Database Size:** 1,575 HS codes
- **Languages:** Uzbek, Russian, English
- **Max Invoice Size:** 100 line items

---

## 🚧 Development Status

**✅ MVP Complete:**
- Telegram bot functional
- 1,575 real HS codes loaded
- PDF parsing working
- AI classification operational

**🔨 In Progress:**
- Accuracy improvements
- Multilingual support
- User feedback loop
- Analytics dashboard

**📋 Roadmap:**
- Web interface
- API access
- Batch processing
- Enterprise features

---

## 📝 License

MIT License - see LICENSE file

---

## 👥 Contributing

Contributions welcome! Please:
1. Fork the repo
2. Create feature branch
3. Submit pull request

---

## 🆘 Support

- **Issues:** GitHub Issues
- **Docs:** See `/docs` folder
- **Email:** support@velox-trade.uz

---

## 🎉 Acknowledgments

- Uzbekistan State Customs Committee (tariff data)
- OpenAI (GPT-4o API)
- ChromaDB team
- python-telegram-bot community

---

**Built with ❤️ for Uzbek customs brokers and importers**
