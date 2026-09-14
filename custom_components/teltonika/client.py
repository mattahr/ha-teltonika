"""Thin async client for the app's HTTP API: snapshot and the change stream."""

import asyncio
from collections.abc import Callable
import json

from aiohttp import ClientError, ClientSession, ClientTimeout


class TeltonikaError(Exception):
    """Base error."""


class TeltonikaAuthError(TeltonikaError):
    """The token was rejected."""


class TeltonikaConnectionError(TeltonikaError):
    """The app could not be reached or answered with an error."""


class TeltonikaClient:
    def __init__(self, session: ClientSession, url: str, token: str) -> None:
        self.session = session
        self.url = url.rstrip("/")
        self.token = token

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    async def get_snapshot(self) -> dict:
        return await self._get("/api/snapshot")

    async def stream(self, on_event: Callable[[dict], None]) -> None:
        """Consume /api/stream until the connection drops; on_event gets each change event's data."""
        try:
            async with self.session.get(f"{self.url}/api/stream", headers=self.headers,
                                        timeout=ClientTimeout(total=None, sock_connect=15, sock_read=90)) as response:
                if response.status == 401:
                    raise TeltonikaAuthError("Token rejected")
                if response.status >= 400:
                    raise TeltonikaConnectionError(f"HTTP {response.status}")
                async for raw in response.content:
                    line = raw.decode("utf-8", "replace").strip()
                    if line.startswith("data:"):
                        try:
                            on_event(json.loads(line[5:]))
                        except ValueError:
                            continue
        except (ClientError, asyncio.TimeoutError) as exc:
            raise TeltonikaConnectionError(str(exc)) from exc
        raise TeltonikaConnectionError("Stream ended")

    async def _get(self, path: str) -> dict:
        try:
            async with self.session.get(f"{self.url}{path}", headers=self.headers,
                                        timeout=ClientTimeout(total=15)) as response:
                if response.status == 401:
                    raise TeltonikaAuthError("Token rejected")
                if response.status >= 400:
                    raise TeltonikaConnectionError(f"HTTP {response.status}")
                return await response.json()
        except (ClientError, asyncio.TimeoutError, ValueError) as exc:
            raise TeltonikaConnectionError(str(exc)) from exc
