# NR ONE VPN

ربات فروش خودکار VPN با نام تجاری **NR TEAM**؛ ساخته‌شده با Python، aiogram، SQLAlchemy Async و SQLite.

![NR ONE VPN](assets/images/multi_location.webp.png)

## امکانات

- فروش محصولات آی‌پی ثابت، مولتی‌لوکیشن و پروکسی
- مدیریت کاربران، محصولات، پرداخت‌ها، کیف پول و کد هدیه
- رسید پرداخت با تأیید/رد مدیر
- مدیریت پنل‌های Sanaei/3x-ui و انتخاب Inbound
- ساخت QR و کانفیگ VLESS پس از تأیید خرید
- عضویت اجباری، تیکت پشتیبانی و پیام همگانی
- گروه گزارش‌ها با تاپیک‌های جداگانه
- نصب و به‌روزرسانی با systemd
- Mini App مدیریتی با دامنه HTTPS قابل تنظیم

## نصب سریع روی سرور لینوکس

```bash
sudo apt update && sudo apt install -y curl
curl -fsSL https://raw.githubusercontent.com/NR-Vortex/NRONE/master/deploy/install.sh -o /tmp/nrone-install.sh
sudo bash /tmp/nrone-install.sh
```

نصب‌کننده توکن ربات، Chat ID مالک و دامنه Mini App را می‌گیرد، دیتابیس SQLite را می‌سازد، وابستگی‌ها را نصب و سرویس `systemd` را فعال می‌کند.

```bash
sudo systemctl status nrone
sudo journalctl -u nrone -f
```

## تنظیمات و امنیت

فایل `.env` فقط روی سرور ساخته می‌شود و commit نمی‌شود. اطلاعات پنل VPN از داخل مدیریت ربات ثبت می‌شود. برای رمزنگاری رمز پنل:

```bash
./.venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

خروجی را در `PANEL_ENCRYPTION_KEY` قرار دهید. توکن، کلید، `.env` و دیتابیس را هرگز عمومی نکنید.

## به‌روزرسانی

به‌روزرسانی دستی:

```bash
sudo bash /opt/nrone/deploy/update.sh
```

برای به‌روزرسانی داخل ربات، فقط مالک می‌تواند دکمه آپدیت را بزند. سرویس متوقف، کد جدید دریافت، وابستگی‌ها نصب و سرویس دوباره اجرا می‌شود؛ سپس نتیجه برای مالک ارسال می‌شود.

## دامنه Mini App

Mini App باید روی دامنه HTTPS سرو شود:

```env
MINIAPP_DOMAIN=https://admin.example.com
```

برای دامنه واقعی، reverse proxy مانند Nginx و گواهی TLS لازم است.
