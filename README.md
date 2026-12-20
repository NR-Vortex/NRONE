<div align="center">

# 🤖 NR ONE VPN

### A Telegram bot for selling VPN services, with automated VLESS service management.

<a href="https://t.me/Nr_onev"><img src="https://img.shields.io/badge/TELEGRAM-CHANNEL-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white" alt="Telegram Channel"></a>
<a href="https://t.me/NRONESEC"><img src="https://img.shields.io/badge/TELEGRAM-GROUP-229ED9?style=for-the-badge&logo=telegram&logoColor=white" alt="Telegram Group"></a>
<a href="https://github.com/NR-Vortex/NRONE#readme"><img src="https://img.shields.io/badge/📖-DOCUMENTATION-38BDF8?style=for-the-badge" alt="Documentation"></a>

<br>

<a href="https://github.com/NR-Vortex/NRONE/stargazers"><img src="https://img.shields.io/github/stars/NR-Vortex/NRONE?style=flat-square&label=stars&color=f5c518" alt="Stars"></a>
<a href="https://github.com/NR-Vortex/NRONE/network/members"><img src="https://img.shields.io/github/forks/NR-Vortex/NRONE?style=flat-square&label=forks" alt="Forks"></a>
<a href="https://github.com/NR-Vortex/NRONE/issues"><img src="https://img.shields.io/github/issues/NR-Vortex/NRONE?style=flat-square&label=issues" alt="Issues"></a>
<a href="https://github.com/NR-Vortex/NRONE/releases"><img src="https://img.shields.io/github/v/release/NR-Vortex/NRONE?style=flat-square&label=release" alt="Release"></a>
<a href="https://github.com/NR-Vortex/NRONE"><img src="https://img.shields.io/badge/license-not--specified-lightgrey?style=flat-square" alt="License not specified"></a>

<br>

</div>

---

## ✨ Overview

**NR ONE VPN** یک ربات تلگرام برای فروش و مدیریت سرویس‌های VPN است که توسط **NR-Vortex** توسعه داده می‌شود.

[GitHub Stars](https://github.com/NR-Vortex/NRONE/stargazers) · [GitHub Forks](https://github.com/NR-Vortex/NRONE/network/members) · [GitHub Issues](https://github.com/NR-Vortex/NRONE/issues) · [Latest Release](https://github.com/NR-Vortex/NRONE/releases)

[![GitHub Stars](https://img.shields.io/github/stars/NR-Vortex/NRONE?style=flat-square&color=f5c518)](https://github.com/NR-Vortex/NRONE/stargazers)
[![GitHub Forks](https://img.shields.io/github/forks/NR-Vortex/NRONE?style=flat-square)](https://github.com/NR-Vortex/NRONE/network/members)
[![GitHub Issues](https://img.shields.io/github/issues/NR-Vortex/NRONE?style=flat-square)](https://github.com/NR-Vortex/NRONE/issues)
[![Latest Release](https://img.shields.io/github/v/release/NR-Vortex/NRONE?style=flat-square&label=release)](https://github.com/NR-Vortex/NRONE/releases)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Telegram Channel](https://img.shields.io/badge/Telegram-Channel-2CA5E0?style=flat-square&logo=telegram&logoColor=white)](https://t.me/Nr_onev)
[![Telegram Group](https://img.shields.io/badge/Telegram-Group-229ED9?style=flat-square&logo=telegram&logoColor=white)](https://t.me/NRONESEC)
[![Sanaei 3x-ui](https://img.shields.io/badge/Panel-Sanaei%203x--ui-263238?style=flat-square)](https://github.com/MHSanaei/3x-ui)
[![VLESS](https://img.shields.io/badge/Protocol-VLESS-7B1FA2?style=flat-square)](https://www.v2fly.org/)

سامانه‌ی **NR ONE VPN / NR TEAM** یک ربات تلگرام برای فروش، مدیریت و پشتیبانی سرویس‌های VPN است. هسته پروژه با Python و معماری Async ساخته شده و از SQLite، SQLAlchemy Async، aiogram و FastAPI استفاده می‌کند.

NR ONE VPN فروش سرویس‌های VPN را در تلگرام مدیریت می‌کند: از ساخت محصول و ثبت سفارش تا پرداخت، بررسی رسید، مدیریت کیف پول، اتصال پنل و تحویل سرویس.

## 📚 Contents

- [Overview](#-overview)
- [Documentation](#-documentation)
- [Supported Panels](#-supported-panels)
- [Payment Gateways](#-payment-gateways)
- [Features](#-features)
- [Supported Panels](#۵-اتصال-sanaei-3x-ui)
- [Payment and Wallet](#جریان-کار-کاربر)
- [Features](#۴-امکانات-پنل-مدیریت)
- [Installation](#نصب-سریع-از-همینجا-شروع-کنید)
- [Command Line](#دستورات-مدیریت-سرور)
- [Mini App](#۹-mini-app-مدیریتی)
- [Backup and Recovery](#۱۰-پشتیبانگیری-و-بازیابی)
- [Troubleshooting](#۱۱-عیبیابی-سریع)
- [Changelog](https://github.com/NR-Vortex/NRONE/blob/master/CHANGELOG.md)
- [Releases](https://github.com/NR-Vortex/NRONE/releases)

## 📖 Documentation

راهنمای نصب، ساختار پروژه، تنظیمات، مدیریت پنل، پرداخت، گزارش‌ها و عیب‌یابی در همین README قرار دارد. راه‌اندازی از بخش [Installation](#نصب-سریع-از-همینجا-شروع-کنید) شروع می‌شود.

| بخش | توضیح |
|---|---|
| شروع | نصب سرور، ساخت `.env` و اجرای systemd |
| ساختار | پوشه‌های `backend`، `bot`، `deploy` و `miniapp` |
| پنل‌ها | ثبت Sanaei، انتخاب Inbound و تست اتصال |
| فروشگاه | محصولات، دسته‌ها، حجم، مدت و قیمت |
| پرداخت | روش پرداخت، رسید، تأیید مدیر و کیف پول |
| مدیریت | کاربران، پشتیبانی، پیام همگانی و گزارش‌ها |
| نگهداری | آپدیت، بکاپ، لاگ و عیب‌یابی |

## 🧩 Supported Panels

در نسخه پایه، اتصال هدف پروژه **Sanaei 3x-ui نسخه 3.0.0 به بالا** است. پروتکل هدف **VLESS** است و اطلاعات پنل از داخل مدیریت ربات ثبت می‌شود.

## 💳 Payment Gateways

- کارت‌به‌کارت دستی با ارسال تصویر رسید و تأیید مدیر
- روش‌های پرداخت قابل تعریف از داخل بخش امور مالی
- کیف پول کاربر و شارژ دستی توسط مدیر
- کد هدیه با مبلغ و تاریخ اعتبار
- گزارش وضعیت پرداخت و تراکنش‌ها

## ⚙️ Features

### Sales

- ساخت محصول با قیمت، حجم، تعداد کاربر و مدت اعتبار
- اتصال محصول به پنل و Inbound مشخص
- پیش‌فاکتور، انتخاب روش پرداخت و ارسال رسید
- تحویل کانفیگ و QR پس از تأیید پرداخت

### Customers

- حساب کاربری و کیف پول
- خرید سرویس و مشاهده وضعیت سفارش
- عضویت اجباری کانال و گروه
- تیکت پشتیبانی و ارتباط مستقیم

### Administration

- مدیریت کاربران و مدیران
- مدیریت محصولات، پنل‌ها، Inboundها و پرداخت‌ها
- پیام همگانی با متن، عکس، ویدیو و فایل
- گروه گزارش با Topicهای تفکیک‌شده
- کد هدیه، گزارش مالی و بکاپ دیتابیس

> این مستند وضعیت واقعی کد موجود را توضیح می‌دهد. اتصال نهایی ساخت Client در همه بیلدهای Sanaei باید روی همان پنل مقصد تست شود، چون Endpointهای Forkهای 3x-ui یکسان نیستند.

---

## 🚀 Installation — نصب سریع

**نسخه فعلی: `0.1.0` — نسخه پایه نصب و اجرای سرور**

این روش برای سرور Ubuntu/Debian است و ساده‌ترین راه اجرای ربات می‌باشد:

```bash
sudo apt update && sudo apt install -y curl
curl -fsSL https://raw.githubusercontent.com/NR-Vortex/NRONE/master/deploy/install.sh -o /tmp/nrone-install.sh
sudo bash /tmp/nrone-install.sh
```

نصب‌کننده در چند مرحله از شما می‌گیرد:

1. آدرس مخزن پروژه؛ مقدار پیش‌فرض درست است.
2. توکن ربات از BotFather.
3. Chat ID مالک ربات؛ این شناسه مدیر اصلی می‌شود.
4. دامنه Mini App؛ در صورت آماده بودن دامنه وارد کنید، وگرنه خالی بگذارید.

بعد از نصب، دیتابیس SQLite، پوشه‌های داده، محیط Python و سرویس دائمی `nrone` خودکار ساخته می‌شوند.

```bash
sudo systemctl status nrone
sudo journalctl -u nrone -f
```

بعد از ورود به ربات، پنل VPN، روش پرداخت، محصولات، گروه گزارش و پشتیبانی را از داخل مدیریت تنظیم کنید.

### بعد از نصب چه کار کنیم؟

1. در تلگرام `/start` را اجرا کنید.
2. با `/admin` وارد پنل مدیریت شوید.
3. از **تنظیم پنل VPN** دامنه، پورت، نام کاربری و رمز پنل را ثبت کنید.
4. اتصال پنل و لیست Inboundها را بررسی کنید.
5. از **مدیریت محصولات** دسته، حجم، قیمت، مدت و Inbound را انتخاب کنید.
6. در **امور مالی** روش پرداخت را بسازید.
7. در **گروه گزارش‌ها** گروه گزارش و Topicها را تنظیم کنید.
8. یک خرید آزمایشی با مبلغ کم انجام دهید و مسیر رسید، تأیید و تحویل کانفیگ را تست کنید.

## 💻 Command Line — دستورات مدیریت سرور

بعد از نصب، دستور `nrone` در دسترس است:

```bash
nrone status    # وضعیت سرویس
nrone restart   # راه‌اندازی مجدد
nrone update    # دریافت نسخه جدید
nrone backup    # بکاپ SQLite و تنظیمات
nrone logs      # نمایش زنده لاگ‌ها
nrone help      # راهنمای دستورات
nrone version   # نسخه نصب‌شده
```

دستور نصب مستقیم:

```bash
curl -fsSL https://raw.githubusercontent.com/NR-Vortex/NRONE/master/deploy/install.sh -o /tmp/nrone-install.sh && sudo bash /tmp/nrone-install.sh
```

---

## ۱. مشخصات فنی

- **Telegram Bot:** Python و aiogram 3 برای منوها، FSM، پرداخت و ارتباط کاربر
- **دیتابیس:** SQLite با SQLAlchemy Async برای کاربران، محصولات، سفارش‌ها و گزارش‌ها
- **API:** aiohttp و FastAPI برای اتصال پنل و Mini App
- **پنل VPN:** Sanaei 3x-ui برای Inbound و Clientهای VLESS
- **اجرا:** systemd برای restart خودکار و مدیریت لاگ
- **رابط وب:** Mini App مدیریتی روی دامنه HTTPS

## ۲. معماری پروژه

```text
NRONE/
├── backend/
│   ├── database.py           # Engine، Session و init_db
│   ├── config.py             # تنظیمات محیطی
│   ├── security.py           # رمزنگاری اطلاعات حساس
│   ├── models/               # مدل‌های SQLAlchemy
│   └── services/             # پرداخت، کیف پول، اشتراک و XUI
├── bot/
│   ├── bot.py                # نقطه ورود و ثبت Routerها
│   ├── handlers/             # جریان‌های کاربری و مدیریت
│   ├── keyboards/            # کیبوردهای Inline
│   └── services/             # Force Join و Reporting
├── assets/                   # تصاویر و فایل‌های رابط کاربری
├── deploy/                   # نصب، update و systemd
├── miniapp/                  # رابط Mini App
└── data/                     # SQLite؛ خارج از Git
```

## ۳. جریان کار کاربر

```text
/start
  │
  ├─ ثبت/به‌روزرسانی User
  ├─ بررسی عضویت اجباری
  └─ نمایش منوی اصلی
       │
       ├─ انتخاب دسته محصول
       ├─ نمایش محصولات فعال
       ├─ انتخاب محصول و تعداد
       ├─ ثبت نام کاربری و پیش‌فاکتور
       ├─ انتخاب روش پرداخت
       ├─ ارسال رسید یا پرداخت
       └─ تأیید مدیر → ساخت سرویس → ارسال کانفیگ و QR
```

### مسیر تأیید پرداخت

| مرحله | وضعیت سفارش | عملیات |
|---|---|---|
| ساخت پیش‌فاکتور | `pending` | مبلغ و محصول ذخیره می‌شود |
| انتخاب پرداخت | `pending` | روش پرداخت به سفارش متصل می‌شود |
| ارسال رسید | `proof_submitted` | فایل رسید و مشخصات کاربر ذخیره می‌شود |
| تأیید مدیر | `approved` | فقط یک‌بار مجاز است |
| ساخت سرویس | `provisioning` | پنل و Inbound انتخاب‌شده فراخوانی می‌شود |
| تحویل | `active` | کانفیگ و QR برای کاربر ارسال می‌شود |
| رد | `rejected` | پیام رد برای کاربر ارسال می‌شود |

## ۴. امکانات پنل مدیریت

- **کاربران:** جست‌وجو با Chat ID، پرونده کاربر، مسدود/آزاد و افزایش یا کسر موجودی
- **محصولات:** دسته‌بندی، ساخت، ویرایش، حذف، فعال/غیرفعال، قیمت، حجم، مدت و Inbound
- **پنل VPN:** ثبت دامنه و پورت، رمزنگاری رمز، تست اتصال و مشاهده Inbound
- **امور مالی:** روش‌های پرداخت، رسیدها، تراکنش‌ها، گزارش دوره‌ای و کیف پول
- **کد هدیه:** کد ۶ رقمی، مبلغ، تاریخ اعتبار، سقف مصرف و فعال/غیرفعال
- **پشتیبانی:** آیدی پشتیبان، ثبت تیکت، پاسخ و بستن تیکت
- **پیام همگانی:** متن، عکس، ویدیو، فایل و فوروارد با تأیید مدیر
- **عضویت اجباری:** کانال/گروه، Chat ID، لینک و وضعیت عضویت
- **گزارش‌ها:** اتصال گروه، ساخت Topic و تفکیک رویدادها
- **بازی:** تاس روزانه و جایزه قابل تنظیم

## ۵. اتصال Sanaei 3x-ui

مدیر از داخل ربات اطلاعات پنل را وارد می‌کند:

| ورودی | توضیح |
|---|---|
| نام پنل | نام قابل تشخیص در مدیریت |
| URL | دامنه، پورت و مسیر پایه پنل |
| Username | نام کاربری API/پنل |
| Password | در دیتابیس به‌صورت Fernet ذخیره می‌شود |
| Version | فقط نسخه 3.0.0 به بالا پذیرفته می‌شود |
| Inbound | محصول به Inbound انتخاب‌شده متصل می‌شود |

پروتکل هدف VLESS است. قبل از استفاده تجاری باید این موارد روی پنل مقصد تست شوند:

1. Login و Cookie/Session
2. دریافت Inboundها
3. ساخت Client با UUID مستقل
4. حجم و تاریخ انقضا
5. ساخت لینک VLESS
6. ساخت QR
7. تمدید، غیرفعال‌سازی و حذف Client

## جزئیات فنی نصب و اجرای سرویس

### نصب سریع

```bash
sudo apt update && sudo apt install -y curl
curl -fsSL https://raw.githubusercontent.com/NR-Vortex/NRONE/master/deploy/install.sh -o /tmp/nrone-install.sh
sudo bash /tmp/nrone-install.sh
```

### اطلاعاتی که نصب‌کننده می‌گیرد

| ورودی | اجباری | کاربرد |
|---|---:|---|
| Repository URL | خیر | پیش‌فرض مخزن رسمی NRONE |
| `BOT_TOKEN` | بله | اجرای ربات تلگرام |
| `OWNER_CHAT_ID` | بله | مالک و مدیر اصلی |
| `MINIAPP_DOMAIN` | خیر | دامنه HTTPS Mini App |

### کاری که نصب‌کننده انجام می‌دهد

```text
apt packages
   ↓
clone/update repository
   ↓
create Python venv
   ↓
install dependencies
   ↓
create .env with mode 600
   ↓
create data/ and SQLite tables
   ↓
install nrone.service
   ↓
enable + start systemd
```

### کنترل سرویس

```bash
sudo systemctl status nrone
sudo systemctl restart nrone
sudo systemctl stop nrone
sudo journalctl -u nrone -f
```

## ۷. تنظیمات محیطی

فایل `.env` فقط روی سرور ایجاد می‌شود و نباید در Git commit شود:

```env
APP_NAME=NR TEAM
APP_VERSION=1.0.0
DEBUG=false
DATABASE_URL=sqlite+aiosqlite:///./data/bot.db
BOT_TOKEN=123456:REPLACE_ME
ADMIN_IDS=123456789
OWNER_CHAT_ID=123456789
MINIAPP_DOMAIN=https://admin.example.com
PANEL_ENCRYPTION_KEY=REPLACE_WITH_FERNET_KEY
```

ساخت کلید Fernet:

```bash
./.venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## ۸. به‌روزرسانی نسخه

به‌روزرسانی دستی:

```bash
sudo bash /opt/nrone/deploy/update.sh
```

این اسکریپت سرویس را متوقف می‌کند، با `git pull --ff-only` نسخه را می‌گیرد، وابستگی‌ها را نصب و سرویس را دوباره اجرا می‌کند.

### روند پیشنهادی آپدیت داخل ربات

```text
مالک دکمه آپدیت را می‌زند
        ↓
تأیید نهایی + هشدار خاموشی
        ↓
backup دیتابیس و .env
        ↓
stop service
        ↓
pull + install + migration
        ↓
start + health check
        ↓
گزارش موفق/ناموفق به مالک
```

> اجرای خودکار آپدیت فقط باید برای `OWNER_CHAT_ID` فعال باشد و قبل از production حتماً روی سرور آزمایشی تست شود.

## ۹. Mini App مدیریتی

Mini App باید روی HTTPS سرو شود و دامنه آن در `.env` ثبت شود:

```env
MINIAPP_DOMAIN=https://admin.example.com
```

برای production لازم است:

1. دامنه به IP سرور اشاره کند.
2. Nginx یا reverse proxy نصب شود.
3. SSL با Let's Encrypt فعال شود.
4. فقط داده‌های مجاز کاربر از طریق Telegram WebApp validation پذیرفته شود.
5. توکن Bot و Session در Frontend قرار نگیرد.

## ۱۰. پشتیبان‌گیری و بازیابی

```bash
sudo systemctl stop nrone
sudo cp /opt/nrone/data/bot.db /opt/nrone/data/bot.db.backup
sudo cp /opt/nrone/.env /opt/nrone/.env.backup
sudo systemctl start nrone
```

حداقل روزانه از `data/bot.db`، `.env` و تنظیمات reverse proxy نسخه پشتیبان بگیرید.

## ۱۱. عیب‌یابی سریع

| خطا | بررسی |
|---|---|
| ربات اجرا نمی‌شود | `journalctl -u nrone -n 100` و مقدار `BOT_TOKEN` |
| دیتابیس ساخته نمی‌شود | مجوز نوشتن مسیر `data/` و صحت `DATABASE_URL` |
| پنل وصل نمی‌شود | URL، مسیر پایه، SSL، نسخه پنل و دسترسی API |
| Inboundها خالی‌اند | Login موفق و Endpoint بیلد Sanaei بررسی شود |
| Mini App باز نمی‌شود | HTTPS، دامنه، Nginx و مقدار `MINIAPP_DOMAIN` |
| کاربر پیام نمی‌گیرد | Bot بلاک نباشد و `User.is_active` بررسی شود |

## ۱۲. لینک‌ها

| مورد | لینک |
|---|---|
| مخزن | [NR-Vortex/NRONE](https://github.com/NR-Vortex/NRONE) |
| نصب مستقیم | [install.sh](https://raw.githubusercontent.com/NR-Vortex/NRONE/master/deploy/install.sh) |
| آپدیت | [update.sh](https://raw.githubusercontent.com/NR-Vortex/NRONE/master/deploy/update.sh) |
| سرویس systemd | [nrone.service](https://github.com/NR-Vortex/NRONE/blob/master/deploy/nrone.service) |
| سازنده | [NR-Vortex](https://github.com/NR-Vortex) |

## ۱۳. چک‌لیست production

- [ ] `.env` و دیتابیس در GitHub نیستند.
- [ ] توکن قبلی در صورت افشا revoke شده است.
- [ ] `PANEL_ENCRYPTION_KEY` تنظیم و backup شده است.
- [ ] Chat ID مالک درست است.
- [ ] پنل Sanaei با Endpointهای همان بیلد تست شده است.
- [ ] دامنه Mini App با HTTPS فعال است.
- [ ] backup روزانه SQLite فعال است.
- [ ] مسیر تأیید پرداخت و جلوگیری از تأیید تکراری تست شده است.
- [ ] ساخت، تمدید و ابطال Client روی پنل آزمایشی بررسی شده است.
