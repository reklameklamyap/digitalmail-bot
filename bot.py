"""
DigitalMailBot - Telegram Bot
Mail şablonları ile mail gönderme botu
"""
import os
import logging
import asyncio
from typing import Dict, Optional
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    ConversationHandler,
    filters
)

from template_manager import TemplateManager
from mail_sender import MailSender

# .env dosyasını yükle
load_dotenv()

# Logging ayarları
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conversation states
SELECTING_TEMPLATE, SELECTING_VARIANT, ENTERING_EMAIL, ENTERING_VARIABLES, CONFIRMING = range(5)

# Global değişkenler
template_manager: Optional[TemplateManager] = None
mail_sender: Optional[MailSender] = None
user_data: Dict[int, Dict] = {}


def get_template_keyboard(templates):
    """Şablon seçim klavyesi"""
    keyboard = []
    for template in templates:
        name = template.get('name', f"Şablon {template.get('id')}")
        keyboard.append([
            InlineKeyboardButton(
                name,
                callback_data=f"template_{template.get('id')}"
            )
        ])
    keyboard.append([InlineKeyboardButton("❌ İptal", callback_data="cancel")])
    return InlineKeyboardMarkup(keyboard)


def get_variant_keyboard(variants):
    """Varyant seçim klavyesi"""
    keyboard = []
    for variant in variants:
        name = variant.get('variant_name', f"Varyant {variant.get('variant_id')}")
        keyboard.append([
            InlineKeyboardButton(
                name,
                callback_data=f"variant_{variant.get('variant_id')}"
            )
        ])
    keyboard.append([
        InlineKeyboardButton("◀️ Geri", callback_data="back_to_templates"),
        InlineKeyboardButton("❌ İptal", callback_data="cancel")
    ])
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot başlatma komutu"""
    user = update.effective_user
    welcome_text = f"""
👋 Merhaba {user.first_name}!

📧 DigitalMailBot'a hoş geldiniz!

Bu bot ile mail şablonlarını kullanarak profesyonel e-postalar gönderebilirsiniz.

📋 Komutlar:
/start - Botu başlat
/templates - Şablonları listele
/send - Mail göndermeye başla
/help - Yardım

Başlamak için /send komutunu kullanın.
"""
    await update.message.reply_text(welcome_text)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Yardım komutu"""
    help_text = """
📖 DigitalMailBot Kullanım Kılavuzu

1️⃣ /send komutu ile mail göndermeye başlayın
2️⃣ Bir şablon seçin
3️⃣ Bir varyant seçin
4️⃣ Alıcı e-posta adresini girin
5️⃣ Gerekli değişkenleri doldurun
6️⃣ Maili onaylayın ve gönderin

📝 Notlar:
- Şablonlar templates.json dosyasından yüklenir
- Her şablonun farklı varyantları olabilir
- Değişkenler {{variable_name}} formatında kullanılır

❓ Sorun mu yaşıyorsunuz? /start ile baştan başlayın.
"""
    await update.message.reply_text(help_text)


async def list_templates(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Şablonları listele"""
    templates = template_manager.get_all_templates()
    
    if not templates:
        await update.message.reply_text("❌ Henüz şablon bulunmuyor.")
        return
    
    text = f"📋 Toplam {len(templates)} şablon bulundu:\n\n"
    for template in templates:
        text += f"• {template.get('name')} (ID: {template.get('id')})\n"
        text += f"  Kategori: {template.get('category', 'N/A')}\n"
        text += f"  Varyant sayısı: {len(template.get('variants', []))}\n\n"
    
    await update.message.reply_text(text)


async def send_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Mail gönderme işlemini başlat"""
    templates = template_manager.get_all_templates()
    
    if not templates:
        await update.message.reply_text("❌ Henüz şablon bulunmuyor.")
        return ConversationHandler.END
    
    user_id = update.effective_user.id
    user_data[user_id] = {}
    
    keyboard = get_template_keyboard(templates)
    await update.message.reply_text(
        "📧 Mail göndermek için bir şablon seçin:",
        reply_markup=keyboard
    )
    
    return SELECTING_TEMPLATE


async def template_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Şablon seçildi"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "cancel":
        await query.edit_message_text("❌ İşlem iptal edildi.")
        return ConversationHandler.END
    
    if query.data == "back_to_templates":
        templates = template_manager.get_all_templates()
        keyboard = get_template_keyboard(templates)
        await query.edit_message_text(
            "📧 Mail göndermek için bir şablon seçin:",
            reply_markup=keyboard
        )
        return SELECTING_TEMPLATE
    
    template_id = int(query.data.split("_")[1])
    template = template_manager.get_template_by_id(template_id)
    
    if not template:
        await query.edit_message_text("❌ Şablon bulunamadı.")
        return ConversationHandler.END
    
    user_id = update.effective_user.id
    user_data[user_id]['template_id'] = template_id
    user_data[user_id]['template'] = template
    
    variants = template_manager.get_variants(template_id)
    if not variants:
        await query.edit_message_text("❌ Bu şablon için varyant bulunamadı.")
        return ConversationHandler.END
    
    keyboard = get_variant_keyboard(variants)
    await query.edit_message_text(
        f"📝 Şablon: {template.get('name')}\n\nBir varyant seçin:",
        reply_markup=keyboard
    )
    
    return SELECTING_VARIANT


async def variant_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Varyant seçildi"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "cancel":
        await query.edit_message_text("❌ İşlem iptal edildi.")
        return ConversationHandler.END
    
    if query.data == "back_to_templates":
        templates = template_manager.get_all_templates()
        keyboard = get_template_keyboard(templates)
        await query.edit_message_text(
            "📧 Mail göndermek için bir şablon seçin:",
            reply_markup=keyboard
        )
        return SELECTING_TEMPLATE
    
    variant_id = int(query.data.split("_")[1])
    user_id = update.effective_user.id
    template_id = user_data[user_id]['template_id']
    
    variant = template_manager.get_variant_by_id(template_id, variant_id)
    if not variant:
        await query.edit_message_text("❌ Varyant bulunamadı.")
        return ConversationHandler.END
    
    user_data[user_id]['variant_id'] = variant_id
    user_data[user_id]['variant'] = variant
    
    template = user_data[user_id]['template']
    variables = template.get('variables', [])
    user_data[user_id]['variables'] = {}
    user_data[user_id]['variables_needed'] = variables
    
    if variables:
        vars_text = "\n".join([f"• {v}" for v in variables])
        await query.edit_message_text(
            f"📝 Şablon: {template.get('name')}\n"
            f"📄 Varyant: {variant.get('variant_name')}\n\n"
            f"📋 Gerekli değişkenler:\n{vars_text}\n\n"
            f"Lütfen alıcı e-posta adresini girin:"
        )
        return ENTERING_EMAIL
    else:
        await query.edit_message_text(
            f"📝 Şablon: {template.get('name')}\n"
            f"📄 Varyant: {variant.get('variant_name')}\n\n"
            f"Lütfen alıcı e-posta adresini girin:"
        )
        return ENTERING_EMAIL


async def email_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """E-posta adresi alındı"""
    email = update.message.text.strip()
    
    # Basit e-posta validasyonu
    if "@" not in email or "." not in email.split("@")[1]:
        await update.message.reply_text(
            "❌ Geçersiz e-posta adresi. Lütfen tekrar girin:"
        )
        return ENTERING_EMAIL
    
    user_id = update.effective_user.id
    user_data[user_id]['email'] = email
    
    variables = user_data[user_id].get('variables_needed', [])
    
    if variables:
        vars_text = "\n".join([f"• {v}" for v in variables])
        await update.message.reply_text(
            f"✅ E-posta: {email}\n\n"
            f"📋 Şimdi değişkenleri girin:\n{vars_text}\n\n"
            f"Her değişkeni şu formatta girin:\n"
            f"<değişken_adı>=<değer>\n\n"
            f"Örnek: support_name=Ahmet Yılmaz\n\n"
            f"Tüm değişkenleri tek tek girin (her satırda bir tane):"
        )
        return ENTERING_VARIABLES
    else:
        # Değişken yoksa direkt onay
        await confirm_and_send(update, context)
        return ConversationHandler.END


async def variables_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Değişkenler alındı"""
    text = update.message.text.strip()
    user_id = update.effective_user.id
    
    # Değişken formatı: variable_name=value
    if "=" in text:
        parts = text.split("=", 1)
        var_name = parts[0].strip()
        var_value = parts[1].strip()
        
        if var_name in user_data[user_id].get('variables_needed', []):
            user_data[user_id]['variables'][var_name] = var_value
            
            remaining = [
                v for v in user_data[user_id]['variables_needed']
                if v not in user_data[user_id]['variables']
            ]
            
            if remaining:
                vars_text = "\n".join([f"• {v}" for v in remaining])
                await update.message.reply_text(
                    f"✅ {var_name} = {var_value}\n\n"
                    f"📋 Kalan değişkenler:\n{vars_text}\n\n"
                    f"Bir sonraki değişkeni girin:"
                )
                return ENTERING_VARIABLES
            else:
                # Tüm değişkenler tamamlandı
                await confirm_and_send(update, context)
                return ConversationHandler.END
        else:
            await update.message.reply_text(
                f"❌ '{var_name}' gerekli bir değişken değil. Lütfen doğru değişkeni girin:"
            )
            return ENTERING_VARIABLES
    else:
        await update.message.reply_text(
            "❌ Geçersiz format. Lütfen şu formatta girin:\n"
            "<değişken_adı>=<değer>\n\n"
            "Örnek: support_name=Ahmet Yılmaz"
        )
        return ENTERING_VARIABLES


async def confirm_and_send(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maili onayla ve gönder"""
    user_id = update.effective_user.id
    data = user_data[user_id]
    
    template = data['template']
    variant = data['variant']
    email = data['email']
    variables = data.get('variables', {})
    
    # Şablonu render et
    html_content = template_manager.render_template(
        data['template_id'],
        data['variant_id'],
        variables
    )
    
    if not html_content:
        await update.message.reply_text("❌ Şablon render edilemedi.")
        return
    
    # Mail bilgilerini göster
    from_email = template.get('from', 'noreply@example.com')
    subject = template.get('subject', 'Mail')
    
    # Subject'teki değişkenleri de değiştir
    for key, value in variables.items():
        subject = subject.replace(f'{{{{{key}}}}}', str(value))
    
    info_text = f"""
📧 Mail Özeti:

📝 Şablon: {template.get('name')}
📄 Varyant: {variant.get('variant_name')}
📮 Alıcı: {email}
📨 Gönderen: {from_email}
📌 Konu: {subject}

Mail gönderiliyor...
"""
    await update.message.reply_text(info_text)
    
    # Mail gönder
    success = await mail_sender.send_template_email(
        to_email=email,
        template_from=from_email,
        subject=subject,
        html_content=html_content
    )
    
    if success:
        await update.message.reply_text("✅ Mail başarıyla gönderildi!")
    else:
        await update.message.reply_text("❌ Mail gönderilirken bir hata oluştu.")
    
    # Kullanıcı verilerini temizle
    if user_id in user_data:
        del user_data[user_id]


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """İşlemi iptal et"""
    user_id = update.effective_user.id
    if user_id in user_data:
        del user_data[user_id]
    
    await update.message.reply_text("❌ İşlem iptal edildi.")
    return ConversationHandler.END


def main():
    """Ana fonksiyon"""
    global template_manager, mail_sender
    
    # Ortam değişkenlerini al
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    templates_path = os.getenv('TEMPLATES_PATH', '../mail-templates/templates.json')
    
    smtp_host = os.getenv('SMTP_HOST', 'localhost')
    smtp_port = int(os.getenv('SMTP_PORT', '25'))
    smtp_user = os.getenv('SMTP_USER')
    smtp_password = os.getenv('SMTP_PASSWORD')
    smtp_use_tls = os.getenv('SMTP_USE_TLS', 'False').lower() == 'true'
    
    # Kontroller
    if not bot_token:
        logger.error("TELEGRAM_BOT_TOKEN bulunamadı!")
        return
    
    # Port 25 genellikle authentication gerektirmez
    # if not smtp_user or not smtp_password:
        # logger.warning("SMTP bilgileri eksik! Mail gönderme çalışmayabilir.")
    
    # Modülleri başlat
    template_manager = TemplateManager(templates_path)
    mail_sender = MailSender(
        smtp_host=smtp_host,
        smtp_port=smtp_port,
        smtp_user=smtp_user,
        smtp_password=smtp_password,
        use_tls=smtp_use_tls
    )
    
    # Bot uygulamasını oluştur
    application = Application.builder().token(bot_token).build()
    
    # Conversation handler
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('send', send_start)],
        states={
            SELECTING_TEMPLATE: [CallbackQueryHandler(template_selected)],
            SELECTING_VARIANT: [CallbackQueryHandler(variant_selected)],
            ENTERING_EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, email_received)],
            ENTERING_VARIABLES: [MessageHandler(filters.TEXT & ~filters.COMMAND, variables_received)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    # Handler'ları ekle
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('help', help_command))
    application.add_handler(CommandHandler('templates', list_templates))
    application.add_handler(conv_handler)
    
    # Botu başlat
    logger.info("Bot başlatılıyor...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()

