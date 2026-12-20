# 🚀 NR ONE VPN | NR TEAM

![NR ONE VPN](assets/images/multi_location.webp.png)

> 🤖 ربات فروش خودکار VPN، مدیریت سرویس، پرداخت و پنل‌های VLESS در تلگرام

| مشخصات | مقدار |
|---|---|
| 👨‍💻 سازنده | [NR-Vortex](https://github.com/NR-Vortex) |
| 🏷 نام محصول | NR ONE VPN / NR TEAM |
| 🐍 Backend | Python · aiogram · FastAPI |
| 💾 دیتابیس | SQLite + SQLAlchemy Async |
| 🌐 پروتکل | VLESS |
| 🖥 پنل | Sanaei 3x-ui نسخه 3.0.0 به بالا |
| 📦 مجوز | برای استفاده تجاری، شرایط پروژه را بررسی کنید |

## ✨ امکانات اصلی

| بخش | امکانات |
|---|---|
| 🛒 فروشگاه | آی‌پی ثابت، مولتی‌لوکیشن، پروکسی، محصول فعال/غیرفعال، حجم و مدت اعتبار |
| 💳 پرداخت | روش‌های پرداخت، کارت‌به‌کارت، رسید تصویری، تأیید یا رد مدیر |
| 💰 کیف پول | افزایش موجودی، کسر موجودی، تراکنش‌ها و گزارش مالی |
| 🎁 کد هدیه | ساخت کد ۶ رقمی حروفی/عددی، مبلغ، تاریخ شروع و پایان، مصرف امن |
| 👥 کاربران | جست‌وجو، مسدودسازی، فعال‌سازی، شارژ دستی و پرونده کامل کاربر |
| 🎫 پشتیبانی | ثبت تیکت، پاسخ مدیر، پیام مستقیم و بستن تیکت |
| 📢 پیام همگانی | متن، عکس، ویدیو، فایل و فوروارد برای کاربران ثبت‌شده |
| 🔐 عضویت اجباری | کانال و گروه، Chat ID، لینک، فعال/غیرفعال و بررسی هنگام ورود |
| 📊 گزارش‌ها | گروه گزارش، تاپیک‌های فارسی، خرید، پرداخت، کیف پول، پشتیبانی و خطاها |
| 🎲 سرگرمی | بازی تاس با جایزه و محدودیت روزانه |
| 🧩 Mini App | دامنه HTTPS قابل تنظیم برای پنل مدیریتی وب |

## 🖥 پشتیبانی پنل VPN

NR ONE برای اتصال مدیریتی به پنل‌های **Sanaei 3x-ui نسخه 3.0.0+** طراحی شده است. مدیر می‌تواند از داخل ربات پنل را ثبت کند، نسخه و اتصال را بررسی کند، Inboundها را ببیند و محصول را به Inbound مناسب متصل کند.

| قابلیت پنل | وضعیت زیرساخت |
|---|---|
| ثبت دامنه و پورت پنل | ✅ |
| نام کاربری و رمز رمزنگاری‌شده | ✅ |
| تشخیص نسخه حداقل 3.0.0 | ✅ |
| نمایش Inboundهای موجود | ✅ |
| اتصال محصول به Inbound | ✅ |
| ساخت سرویس VLESS | 🧩 نیازمند تست API همان بیلد پنل |

> ⚠️ Endpointهای Sanaei ممکن است در بیلدهای مختلف متفاوت باشند؛ قبل از فروش واقعی، اتصال API و ساخت سرویس را روی پنل مقصد تست کنید.

## 📥 نصب مستقیم روی سرور

### نصب خودکار لینوکس

| مرحله | دستور |
|---|---|
| 1️⃣ دریافت نصب‌کننده | `curl -fsSL https://raw.githubusercontent.com/NR-Vortex/NRONE/master/deploy/install.sh -o /tmp/nrone-install.sh` |
| 2️⃣ اجرای نصب | `sudo bash /tmp/nrone-install.sh` |
| 3️⃣ وضعیت ربات | `sudo systemctl status nrone` |
| 4️⃣ مشاهده لاگ | `sudo journalctl -u nrone -f` |

نصب‌کننده به‌صورت مرحله‌ای توکن ربات، Chat ID مالک و دامنه Mini App را می‌گیرد؛ سپس Python، محیط مجازی، SQLite و سرویس دائمی را نصب می‌کند.

## 🧰 اسکریپت‌های سرور

| فایل | کاربرد | لینک |
|---|---|---|
| `deploy/install.sh` | نصب کامل روی Ubuntu/Debian | [مشاهده](deploy/install.sh) |
| `deploy/update.sh` | دریافت نسخه جدید و راه‌اندازی مجدد | [مشاهده](deploy/update.sh) |
| `deploy/nrone.service` | سرویس systemd | [مشاهده](deploy/nrone.service) |

## 🔄 آپدیت نسخه

برای آپدیت دستی:

```bash
sudo bash /opt/nrone/deploy/update.sh
```

در نسخه نهایی پنل مدیریت، مالک می‌تواند اعلان نسخه جدید را دریافت کند و پس از تأیید، سرویس برای چند دقیقه متوقف، کد جدید دریافت، وابستگی‌ها نصب و سرویس مجدداً فعال شود.

## 🔐 امنیت و تنظیمات

اطلاعات حساس در GitHub قرار نمی‌گیرد. فایل `.env` فقط روی سرور ساخته می‌شود:

```env
BOT_TOKEN=توکن_ربات
ADMIN_IDS=123456789
OWNER_CHAT_ID=123456789
MINIAPP_DOMAIN=https://admin.example.com
PANEL_ENCRYPTION_KEY=کلید_Fernet
```

ساخت کلید رمزنگاری:

```bash
./.venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## 🌐 Mini App مدیریتی

Mini App باید روی HTTPS سرو شود. مقدار دامنه در `MINIAPP_DOMAIN` قرار می‌گیرد و برای استفاده واقعی باید reverse proxy مانند Nginx و گواهی TLS تنظیم شود.

## 🔗 لینک‌ها

- 📦 [مخزن اصلی NRONE](https://github.com/NR-Vortex/NRONE)
- 🛠 [نصب‌کننده مستقیم](https://raw.githubusercontent.com/NR-Vortex/NRONE/master/deploy/install.sh)
- 🔄 [اسکریپت آپدیت](https://raw.githubusercontent.com/NR-Vortex/NRONE/master/deploy/update.sh)
- 👨‍💻 [صفحه سازنده](https://github.com/NR-Vortex)

## 💙 حمایت و توسعه

این پروژه برای مدیریت متمرکز فروش VPN، کاهش خطای انسانی و ارائه تجربه ساده به مشتریان طراحی شده است. برای توسعه، Issue یا Pull Request در GitHub ایجاد کنید.
