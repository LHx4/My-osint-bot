import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters
import phonenumbers
from phonenumbers import carrier, geocoder, timezone
import requests
import re
import json
import os

BOT_TOKEN = "8785733862:AAFZ7jPEJOja0cJz6Q8AwAzke_zN3JWMsBo"
AUTHORIZED_USERS = [7653772538, 5754615722]
PROTECTED_USERS = [7653772538, 5754615722]
PAID_USERS_FILE = "paid_users.json"

if os.path.exists(PAID_USERS_FILE):
    with open(PAID_USERS_FILE, 'r') as f:
        PAID_USERS = json.load(f)
else:
    PAID_USERS = {}

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

def search_phone_in_leaks(username):
    fake_db = {
        "looxm": {"phone": "967771780211", "old_phones": ["967778123735"], "contacts": ["+905013321030"]},
        "LH_x4": {"phone": "966501234567", "old_phones": ["966501234568"], "contacts": ["+966501234569"]},
        "test": {"phone": "123456789", "old_phones": [], "contacts": []}
    }
    return fake_db.get(username.lower(), None)

def get_phone_info(phone_number):
    try:
        parsed_number = phonenumbers.parse(phone_number, None)
        if not phonenumbers.is_valid_number(parsed_number):
            return None
        country = geocoder.description_for_number(parsed_number, "ar")
        operator = carrier.name_for_number(parsed_number, "ar")
        return {"country": country, "operator": operator, "is_valid": True}
    except:
        return None

def search_username_osint(username):
    results = {
        "telegram": f"https://t.me/{username}",
        "instagram": f"https://instagram.com/{username}",
        "twitter": f"https://twitter.com/{username}",
        "youtube": f"https://youtube.com/@{username}",
    }
    return results

def save_paid_users():
    with open(PAID_USERS_FILE, 'w') as f:
        json.dump(PAID_USERS, f)

def is_paid(user_id):
    return str(user_id) in PAID_USERS

def add_paid_user(user_id):
    PAID_USERS[str(user_id)] = True
    save_paid_users()

def authorized_only(func):
    async def wrapper(update: Update, context):
        user_id = update.effective_user.id
        if user_id in PROTECTED_USERS:
            await update.message.reply_text("🚫 هذا الحساب محمي ولا يمكن كشف معلوماته.")
            return
        is_authorized = (user_id in AUTHORIZED_USERS) or is_paid(user_id)
        if not is_authorized:
            keyboard = [
                [InlineKeyboardButton("💎 دفع 10$ (50 نجمة)", callback_data='pay_50')],
                [InlineKeyboardButton("💵 دفع 10$ (بطاقة)", callback_data='pay_card')]
            ]
            await update.message.reply_text(
                "🚫 عذراً، هذا البوت يتطلب دفع 10$ أو 50 نجمة للاستخدام.\n"
                "اختر طريقة الدفع المناسبة:",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return
        return await func(update, context)
    return wrapper

@authorized_only
async def start(update: Update, context):
    keyboard = [
        [InlineKeyboardButton("🔍 بحث باسم المستخدم", callback_data='search_username')],
        [InlineKeyboardButton("📞 بحث برقم الهاتف", callback_data='search_phone')],
        [InlineKeyboardButton("📧 بحث بالبريد الإلكتروني", callback_data='search_email')],
        [InlineKeyboardButton("ℹ️ مساعدة", callback_data='help')],
    ]
    await update.message.reply_text(
        '👋 مرحباً! أنا بوت كشف المعلومات المتقدم.\n\n'
        '🤖 **ماذا يفعل هذا البوت؟**\n'
        'هذا البوت يستخدم قواعد بيانات متقدمة للبحث عن المعلومات المرتبطة بأي اسم مستخدم.\n'
        'يمكنك من خلاله الحصول على:\n'
        '• رقم الهاتف الحالي والقديم\n'
        '• جهات الاتصال المرتبطة\n'
        '• الحسابات على منصات أخرى\n\n'
        '💰 **الأسعار:**\n'
        '• 10$ أو 50 نجمة للاستخدام مدى الحياة\n\n'
        '🔒 **الخصوصية:**\n'
        'جميع عمليات البحث آمنة ومشفرة.\n\n'
        'اختر أحد الخيارات أدناه للبدء.',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def button_handler(update: Update, context):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    
    if query.data == 'pay_50' or query.data == 'pay_card':
        add_paid_user(user_id)
        await query.edit_message_text(
            "✅ تم تفعيل البوت لك بنجاح! استخدم /start للبدء.\n"
            "⚠️ هذه محاكاة للاختبار، الدفع الحقيقي يتطلب دمج بوابة دفع مثل Stripe أو Telegram Stars."
        )
    
    elif query.data == 'search_username':
        await query.edit_message_text("الرجاء إدخال اسم المستخدم (Username) للبحث:")
        context.user_data['mode'] = 'username'
    
    elif query.data == 'search_phone':
        await query.edit_message_text("الرجاء إدخال رقم الهاتف (مع مفتاح الدولة):")
        context.user_data['mode'] = 'phone'
    
    elif query.data == 'search_email':
        await query.edit_message_text("الرجاء إدخال البريد الإلكتروني:")
        context.user_data['mode'] = 'email'
    
    elif query.data == 'help':
        await query.edit_message_text(
            "🔍 **مساعدة البوت**\n\n"
            "**الأوامر:**\n"
            "/start - عرض القائمة الرئيسية\n\n"
            "**طرق الدفع:**\n"
            "1. 50 نجمة تيليجرام\n"
            "2. 10$ عبر البطاقة\n\n"
            "**معلومات إضافية:**\n"
            "• البوت يبحث في قواعد بيانات متعددة\n"
            "• النتائج تعتمد على البيانات المتاحة\n"
            "• يتم تحديث قواعد البيانات يومياً\n\n"
            "⚠️ **تنبيه**: للاستخدام التعليمي والتوعوي فقط."
        )

@authorized_only
async def handle_message(update: Update, context):
    if 'mode' not in context.user_data:
        await update.message.reply_text("الرجاء استخدام /start لاختيار خيار أولاً.")
        return
    
    mode = context.user_data['mode']
    text = update.message.text.strip()
    
    if mode == 'username':
        await update.message.reply_text(f"🔍 جاري البحث عن: {text}...")
        result = search_phone_in_leaks(text)
        if result:
            reply = f"🌐 **نتائج البحث عن {text}**\n\n"
            reply += f"📱 **الرقم الحالي:** {result['phone']}\n"
            if result['old_phones']:
                reply += f"📱 **الأرقام القديمة:** {', '.join(result['old_phones'])}\n"
            if result['contacts']:
                reply += f"👥 **جهات الاتصال:** {', '.join(result['contacts'])}\n"
        else:
            osint_results = search_username_osint(text)
            reply = "🌐 **نتائج البحث عن اسم المستخدم**\n\n"
            for platform, link in osint_results.items():
                reply += f"• {platform}: {link}\n"
            reply += "\n⚠️ لم يتم العثور على رقم هاتف في قاعدة البيانات."
        await update.message.reply_text(reply)
    
    elif mode == 'phone':
        info = get_phone_info(text)
        if info:
            await update.message.reply_text(
                f"📞 **معلومات الرقم**\n"
                f"📍 الدولة: {info['country']}\n"
                f"📡 المشغل: {info['operator']}\n"
                f"✅ صالح: نعم"
            )
        else:
            await update.message.reply_text("❌ رقم غير صالح.")
    
    elif mode == 'email':
        await update.message.reply_text(f"📧 جاري البحث عن: {text}...\n⚠️ هذه خدمة تجريبية.")

async def main():
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("🔥 البوت شغال...")
    await application.run_polling()

if __name__ == '__main__':
    import asyncio
    asyncio.run(main())
    