from datetime import datetime, timezone
from sqlalchemy import select
from backend.database import AsyncSessionLocal
from backend.models import ReportGroup, ReportTopic

async def send_report(bot, topic_key: str, text: str, *, photo=None):
    async with AsyncSessionLocal() as session:
        group = await session.scalar(select(ReportGroup).where(ReportGroup.is_active.is_(True)).order_by(ReportGroup.id.desc()))
        if group is None:
            return False
        topic = await session.scalar(select(ReportTopic).where(ReportTopic.group_id == group.id, ReportTopic.topic_key == topic_key))
    if topic is None or topic.message_thread_id is None:
        return False
    try:
        if photo:
            await bot.send_photo(chat_id=group.chat_id, photo=photo, caption=text, message_thread_id=topic.message_thread_id)
        else:
            await bot.send_message(chat_id=group.chat_id, text=text, message_thread_id=topic.message_thread_id)
        return True
    except Exception:
        return False

async def report_event(bot, topic_key: str, title: str, **fields):
    lines = [f"📊 {title}", f"🕒 {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"]
    lines.extend(f"{key}: {value}" for key, value in fields.items())
    return await send_report(bot, topic_key, "\n".join(lines))

async def backup_panel_config(bot, panel):
    return await report_event(
        bot, "panels", "پشتیبان تنظیمات پنل VPN",
        **{
            "نام پنل": panel.name,
            "آدرس": panel.panel_url,
            "نسخه": panel.version or "نامشخص",
            "وضعیت": "فعال" if panel.is_enabled else "غیرفعال",
            "اتصال": "متصل" if panel.is_connected else "قطع",
        },
    )
