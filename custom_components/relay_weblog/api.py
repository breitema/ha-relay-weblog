"""WebLog 250 HTTP client; verified against the WebLog browser JavaScript."""
import asyncio
import hashlib
import hmac
import json
import secrets
import time
from urllib.parse import urlsplit
import aiohttp


class WebLogError(Exception):
    """WebLog communication or authentication error."""


class WebLogClient:
    def __init__(self, session: aiohttp.ClientSession, host: str, password: str):
        self.session = session
        self.base = host.rstrip("/")
        self.password = password
        self.token = None
        self.secret = None
        self._lock = asyncio.Lock()

    async def _request(self, method: str, path: str, params=None, body=None):
        timestamp = str(int(time.time()))
        # AngularJS interceptor signs config.url, not config.params.
        message = path + timestamp
        raw_body = None
        if body is not None:
            raw_body = json.dumps(body, separators=(",", ":"), ensure_ascii=False)
            if method != "PUT":
                message += raw_body
        headers = {"Accept": "application/json, text/plain, */*", "X-MICRO-TIME": timestamp}
        if raw_body is not None:
            headers["Content-Type"] = "application/json;charset=utf-8"
        if self.token:
            headers["X-SESSION-TOKEN"] = self.token
        if self.secret:
            headers["X-HMAC-HASH"] = hmac.new(self.secret.encode(), message.encode(), hashlib.sha512).hexdigest()
        try:
            async with self.session.request(method, self.base + path, params=params, data=raw_body, headers=headers, timeout=aiohttp.ClientTimeout(total=25)) as resp:
                if resp.status >= 400:
                    raise WebLogError(f"HTTP {resp.status} for {path}")
                return await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as exc:
            raise WebLogError(str(exc)) from exc

    async def login(self):
        hashed = hashlib.sha512(self.password.encode()).hexdigest()
        self.secret = hashlib.sha512(hashed.encode()).hexdigest()
        self.token = None
        try:
            result = await self._request("POST", "/api/v1/auth/ops/login", body={"payload": secrets.token_hex(16), "password": hashed})
            token = result["STOKEN"]
        except (KeyError, TypeError) as exc:
            raise WebLogError("Login response missing STOKEN") from exc
        self.token = token
        self.secret = hashlib.sha512((self.secret + token).encode()).hexdigest()

    async def get(self, path, params=None):
        async with self._lock:
            if not self.token:
                await self.login()
            try:
                return await self._request("GET", path, params=params)
            except WebLogError as exc:
                if "HTTP 401" not in str(exc):
                    raise
                await self.login()
                return await self._request("GET", path, params=params)

    async def read_meter(self, meter_uid: int):
        result = await self.get("/api/v1/domain/meterlist/read_values", params={"meter_uid": meter_uid})
        values = result.get("MeterValues")
        if not isinstance(values, list) or len(values) < 17:
            raise WebLogError("Unexpected MeterValues response")
        return values

    async def get_meter(self, meter_uid: int):
        return await self.get("/api/v1/domain/meterlist/get_meter", params={"meter_uid": meter_uid})

    async def get_meters(self):
        result = await self.get("/api/v1/domain/meterlist")
        meters = result.get("meters") if isinstance(result, dict) else None
        if not isinstance(meters, list):
            raise WebLogError("Unexpected meter list response")
        seen_uids = set()
        for meter in meters:
            if not isinstance(meter, dict):
                raise WebLogError("Unexpected meter list response")
            raw_meter_uid = meter.get("UID")
            try:
                meter_uid = int(raw_meter_uid)
            except (TypeError, ValueError) as exc:
                raise WebLogError("Meter list entry is missing a valid UID") from exc
            if meter_uid < 1 or str(meter_uid) != str(raw_meter_uid).strip():
                raise WebLogError("Meter list entry is missing a valid UID")
            if meter_uid in seen_uids:
                raise WebLogError("Meter list contains duplicate UIDs")
            seen_uids.add(meter_uid)
        return meters
