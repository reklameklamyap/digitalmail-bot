# DigitalMailBot

Telegram botu ile mail şablonları kullanarak profesyonel e-postalar gönderme uygulaması.

## Özellikler

- 📧 Mail şablonları ile profesyonel e-posta gönderme
- 🎨 HTML şablon desteği
- 🔄 Dinamik değişken desteği
- 📋 Çoklu şablon ve varyant yönetimi
- 🤖 Telegram bot arayüzü

## Kurulum

### 1. Gereksinimler

- Python 3.8+
- Telegram Bot Token (BotFather'dan alın)
- SMTP sunucu bilgileri (Gmail, Outlook, vb.)

### 2. Bağımlılıkları Yükle

```bash
pip install -r requirements.txt
```

### 3. Yapılandırma

`.env.example` dosyasını `.env` olarak kopyalayın ve düzenleyin:

```bash
cp .env.example .env
```

`.env` dosyasını düzenleyin:

```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password_here
SMTP_USE_TLS=True
TEMPLATES_PATH=../mail-templates/templates.json
```

### 4. Telegram Bot Token Alma

1. Telegram'da [@BotFather](https://t.me/BotFather) ile konuşun
2. `/newbot` komutunu gönderin
3. Bot adını ve kullanıcı adını belirleyin
4. Verilen token'ı `.env` dosyasına ekleyin

### 5. Gmail App Password (Gmail kullanıyorsanız)

1. Google Hesabınızda 2FA'yı etkinleştirin
2. [App Passwords](https://myaccount.google.com/apppasswords) sayfasına gidin
3. Yeni bir app password oluşturun
4. Bu şifreyi `.env` dosyasındaki `SMTP_PASSWORD` alanına ekleyin

## Kullanım

### Botu Başlatma

```bash
python bot.py
```

### Telegram'da Kullanım

1. Botunuzu Telegram'da bulun ve `/start` komutunu gönderin
2. `/send` komutu ile mail göndermeye başlayın
3. Bir şablon seçin
4. Bir varyant seçin
5. Alıcı e-posta adresini girin
6. Gerekli değişkenleri doldurun (varsa)
7. Maili onaylayın

### Komutlar

- `/start` - Botu başlat
- `/help` - Yardım menüsü
- `/templates` - Tüm şablonları listele
- `/send` - Mail göndermeye başla
- `/cancel` - İşlemi iptal et

## Şablon Yapısı

Şablonlar `templates.json` dosyasında saklanır. Her şablon:

- `id`: Benzersiz şablon ID'si
- `name`: Şablon adı
- `category`: Şablon kategorisi
- `from`: Gönderen e-posta adresi
- `subject`: Mail konusu (değişkenler içerebilir)
- `variables`: Gerekli değişken listesi
- `variants`: Şablon varyantları

### Değişken Kullanımı

Şablonlarda değişkenler `{{variable_name}}` formatında kullanılır.

Örnek:
```json
{
  "subject": "Müşteri Danışmanı - {{support_name}}",
  "variables": ["support_name"]
}
```

## Proje Yapısı

```
digitalmail-bot/
├── bot.py                 # Ana bot kodu
├── template_manager.py    # Şablon yönetimi
├── mail_sender.py        # Mail gönderme modülü
├── requirements.txt      # Python bağımlılıkları
├── .env.example          # Örnek yapılandırma
└── README.md            # Bu dosya
```

## Lisans

Bu proje özel kullanım içindir.

## Destek

Sorunlar için GitHub Issues kullanabilirsiniz.

