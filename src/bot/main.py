"""Telegram bot for Velox Trade."""
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
from pathlib import Path
import tempfile
from loguru import logger

from config.settings import config
from src.ocr.parser import InvoiceParser
from src.rag.classifier import Classifier
from src.utils.logging import setup_logging

class VeloxBot:
    """Telegram bot interface for Velox Trade."""
    
    def __init__(self):
        """Initialize bot."""
        self.parser = InvoiceParser()
        self.classifier = Classifier()
        setup_logging(log_level=config.log_level)
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        welcome_message = """
🚀 *Welcome to Velox Trade!*

I help you classify products to Uzbek HS Codes instantly.

*How to use:*
1️⃣ Upload a PDF commercial invoice
2️⃣ I'll extract line items automatically
3️⃣ Get HS Codes with duty rates in seconds!

*Or try:*
📝 /classify [product description] - Classify single item
📊 /help - See all commands

_Powered by AI • Built for Central Asia_
        """
        await update.message.reply_text(
            welcome_message,
            parse_mode='Markdown'
        )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        help_text = """
📚 *Available Commands:*

/start - Start the bot
/help - Show this help message
/classify <description> - Classify a single product
/stats - Show classification statistics

*Example:*
`/classify Apple iPhone 15 Pro`

📄 *Upload PDF Invoice:*
Just send me a PDF file and I'll process it automatically!
        """
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def classify_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /classify command."""
        if not context.args:
            await update.message.reply_text(
                "❌ Please provide a product description.\n\n"
                "Example: `/classify smartphone with camera`",
                parse_mode='Markdown'
            )
            return
        
        product_description = ' '.join(context.args)
        
        # Send processing message
        processing_msg = await update.message.reply_text(
            f"🔍 Classifying: _{product_description}_...",
            parse_mode='Markdown'
        )
        
        try:
            # Create line item
            from src.utils.models import LineItem
            line_item = LineItem(product_description=product_description)
            
            # Classify
            result = self.classifier.classify_item(line_item)
            
            # Format response
            response = self._format_classification_result(result)
            
            # Update message
            await processing_msg.edit_text(response, parse_mode='Markdown')
            
            # Add feedback buttons
            keyboard = [
                [
                    InlineKeyboardButton("✅ Correct", callback_data=f"correct_{result.top_candidate.hs_code}"),
                    InlineKeyboardButton("❌ Wrong", callback_data=f"wrong_{result.top_candidate.hs_code}"),
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await processing_msg.edit_reply_markup(reply_markup=reply_markup)
        
        except Exception as e:
            logger.error(f"Classification error: {e}")
            await processing_msg.edit_text(
                f"❌ Error: {str(e)}\n\nPlease try again or contact support."
            )
    
    async def handle_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle PDF invoice upload."""
        document = update.message.document
        
        # Check if PDF
        if not document.file_name.lower().endswith('.pdf'):
            await update.message.reply_text(
                "❌ Please upload a PDF invoice.\n"
                "Other formats are not supported yet."
            )
            return
        
        # Check file size
        if document.file_size > config.max_invoice_size_mb * 1024 * 1024:
            await update.message.reply_text(
                f"❌ File too large (max {config.max_invoice_size_mb}MB)."
            )
            return
        
        # Send processing message
        processing_msg = await update.message.reply_text(
            "📄 Processing invoice...\n"
            "⏳ Extracting line items..."
        )
        
        try:
            # Download file
            file = await document.get_file()
            
            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
                tmp_path = Path(tmp_file.name)
                await file.download_to_drive(tmp_path)
            
            # Parse invoice
            await processing_msg.edit_text(
                "📄 Processing invoice...\n"
                "🔍 Extracting tables..."
            )
            invoice = self.parser.parse_pdf(tmp_path)
            
            if not invoice.line_items:
                await processing_msg.edit_text(
                    "❌ No line items found in PDF.\n\n"
                    "Make sure your invoice has a clear product table."
                )
                tmp_path.unlink()
                return
            
            # Classify each item
            await processing_msg.edit_text(
                f"📄 Processing invoice...\n"
                f"🤖 Classifying {len(invoice.line_items)} items..."
            )
            
            results = self.classifier.classify_batch(invoice.line_items)
            
            # Format results
            response = self._format_invoice_results(invoice, results)
            
            # Send results
            await processing_msg.edit_text(response, parse_mode='Markdown')
            
            # Clean up
            tmp_path.unlink()
        
        except Exception as e:
            logger.error(f"Invoice processing error: {e}", exc_info=True)
            await processing_msg.edit_text(
                f"❌ Error processing invoice:\n{str(e)}\n\n"
                "Please ensure the PDF has a clear table structure."
            )
    
    async def handle_feedback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle feedback button clicks."""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        if data.startswith('correct_'):
            await query.edit_message_text(
                text=query.message.text + "\n\n✅ *Thanks for confirming!*",
                parse_mode='Markdown'
            )
        elif data.startswith('wrong_'):
            await query.edit_message_text(
                text=query.message.text + "\n\n📝 *Thanks for feedback! We'll improve.*",
                parse_mode='Markdown'
            )
    
    def _format_classification_result(self, result) -> str:
        """Format single classification result."""
        emoji = "✅" if result.top_candidate.confidence.value == "high" else "⚠️"
        
        text = f"""
{emoji} *Classification Result*

*Product:* {result.line_item.product_description}

*HS Code:* `{result.top_candidate.hs_code}`
*Description:* {result.top_candidate.description_en}

*Duty Rate:* {result.top_candidate.duty_rate_percent}%
*VAT Rate:* {result.top_candidate.vat_rate_percent}%
*CIS Free Trade:* {"✅ Yes" if result.top_candidate.cis_free_trade else "❌ No"}

*Confidence:* {result.top_candidate.confidence.value.upper()}
*Similarity:* {result.top_candidate.similarity_score:.1%}

⏱ _Processed in {result.processing_time_seconds:.2f}s_
        """
        
        if result.needs_human_review:
            text += "\n⚠️ *Low confidence - please review*"
        
        if result.top_candidate.reasoning:
            text += f"\n\n💡 *Reasoning:* {result.top_candidate.reasoning}"
        
        return text.strip()
    
    def _format_invoice_results(self, invoice, results) -> str:
        """Format complete invoice results."""
        text = f"""
📊 *Invoice Classification Complete*

*Invoice:* {invoice.invoice_id}
*Items Processed:* {len(results)}

*Results:*
"""
        for i, result in enumerate(results[:10], 1):  # Show first 10
            emoji = "✅" if result.top_candidate.confidence.value == "high" else "⚠️"
            text += f"""
{i}. {emoji} *{result.line_item.product_description[:40]}...*
   HS: `{result.top_candidate.hs_code}` • Duty: {result.top_candidate.duty_rate_percent}%
"""
        
        if len(results) > 10:
            text += f"\n_... and {len(results) - 10} more items_"
        
        # Calculate statistics
        high_conf = sum(1 for r in results if r.top_candidate.confidence.value == "high")
        needs_review = sum(1 for r in results if r.needs_human_review)
        
        text += f"""

*Summary:*
• High confidence: {high_conf}/{len(results)}
• Needs review: {needs_review}

_Ready to export to ASYCUDA!_ 🚀
        """
        
        return text.strip()
    
    def run(self):
        """Start the bot."""
        if not config.telegram_bot_token:
            logger.error("TELEGRAM_BOT_TOKEN not set in .env file!")
            logger.info("Get your token from @BotFather on Telegram")
            return
        
        # Create application
        app = Application.builder().token(config.telegram_bot_token).build()
        
        # Add handlers
        app.add_handler(CommandHandler("start", self.start))
        app.add_handler(CommandHandler("help", self.help_command))
        app.add_handler(CommandHandler("classify", self.classify_command))
        app.add_handler(MessageHandler(filters.Document.PDF, self.handle_document))
        app.add_handler(CallbackQueryHandler(self.handle_feedback))
        
        # Start bot
        logger.success("🤖 Velox Trade bot starting...")
        logger.info("Press Ctrl+C to stop")
        
        app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    bot = VeloxBot()
    bot.run()
