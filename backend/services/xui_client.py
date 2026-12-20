import aiohttp
from urllib.parse import urlsplit, urlunsplit
from packaging.version import Version, InvalidVersion


class XUIConnectionError(Exception):
    pass


class XUIClient:
    MINIMUM_VERSION = Version("3.0.0")

    def __init__(self, address: str, username: str, password: str, login_path: str = "/login"):
        parsed = urlsplit(address.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("آدرس پنل باید URL معتبر http یا https باشد.")
        base_path = parsed.path.rstrip("/")
        self.address = urlunsplit((parsed.scheme, parsed.netloc, base_path, "", ""))
        self.username = username
        self.password = password
        self.login_path = "/" + login_path.strip("/")
        self.session = None

    def endpoint(self, path: str) -> str:
        return f"{self.address}/{path.lstrip('/')}"

    async def connect(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=15),
            cookie_jar=aiohttp.CookieJar(),
        )
        try:
            async with self.session.post(
                self.endpoint(self.login_path),
                data={"username": self.username, "password": self.password},
                ssl=True,
            ) as response:
                if response.status != 200:
                    raise XUIConnectionError("ورود به پنل ناموفق بود.")
                data = await response.json(content_type=None)
                if data.get("success") is False:
                    raise XUIConnectionError("نام کاربری یا رمز عبور صحیح نیست.")
            return True
        except Exception as exc:
            await self.close()
            if isinstance(exc, XUIConnectionError):
                raise
            raise XUIConnectionError("ارتباط با API پنل برقرار نشد.") from exc

    async def get_version(self):
        raise NotImplementedError("Endpoint دریافت نسخه باید مطابق بیلد Sanaei مشخص شود.")

    async def check_version(self):
        version = await self.get_version()
        try:
            parsed = Version(str(version).strip().lstrip("vV"))
        except InvalidVersion as exc:
            raise XUIConnectionError("نسخه پنل قابل تشخیص نیست.") from exc
        if parsed < self.MINIMUM_VERSION:
            raise XUIConnectionError(f"نسخه {version} پشتیبانی نمی‌شود؛ حداقل 3.0.0 است.")
        return str(version)

    async def get_inbounds(self):
        if not self.session:
            raise XUIConnectionError("ابتدا باید به پنل متصل شوید.")
        try:
            async with self.session.get(self.endpoint("panel/api/inbounds/list"), ssl=True) as response:
                data = await response.json(content_type=None)
                if response.status != 200 or data.get("success") is False:
                    raise XUIConnectionError("دریافت اینباندها از پنل ناموفق بود.")
                return data.get("obj") or []
        except XUIConnectionError:
            raise
        except Exception as exc:
            raise XUIConnectionError("ارتباط با API اینباندهای پنل برقرار نشد.") from exc

    async def create_vless_inbound(self, remark: str, port: int, network: str = "tcp"):
        if not self.session:
            raise XUIConnectionError("ابتدا باید به پنل متصل شوید.")
        payload = {
            "up": 0, "down": 0, "total": 0, "remark": remark,
            "enable": True, "expiryTime": 0, "listen": "",
            "port": port, "protocol": "vless", "settings": '{"clients":[],"decryption":"none","fallbacks":[]}',
            "streamSettings": f'{{"network":"{network}","security":"none","tcpSettings":{{"acceptProxyProtocol":false,"header":{{"type":"none"}}}}}}',
            "sniffing": '{"enabled":true,"destOverride":["http","tls","quic"]}',
        }
        try:
            async with self.session.post(self.endpoint("panel/api/inbounds/add"), data=payload, ssl=True) as response:
                data = await response.json(content_type=None)
                if response.status != 200 or data.get("success") is False:
                    raise XUIConnectionError(data.get("msg") or "ساخت اینباند توسط پنل ناموفق بود.")
                return data
        except XUIConnectionError:
            raise
        except Exception as exc:
            raise XUIConnectionError("ارتباط با API ساخت اینباند برقرار نشد.") from exc

    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()
