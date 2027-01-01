"""A tiny shop API with faults that can be switched on, used as a target for Surge."""

import asyncio
import itertools
import random
import time
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, status

from sut.config import Config


class Bottlenecks:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.pool = asyncio.Semaphore(cfg.db_pool_size) if cfg.db_pool_size else None
        self.leak: list[bytearray] = []

    async def __call__(self) -> AsyncIterator[None]:
        """FastAPI dependency: applies every enabled failure mode around a request."""
        cfg = self.cfg
        if cfg.artificial_latency_ms:
            await asyncio.sleep(cfg.artificial_latency_ms / 1000)
        if cfg.cpu_burn_ms:
            # Deliberately blocks the event loop: this is what CPU-bound work does
            # to a single-process async server.
            deadline = time.perf_counter() + cfg.cpu_burn_ms / 1000
            while time.perf_counter() < deadline:
                pass
        if cfg.memory_leak_kb_per_req:
            self.leak.append(bytearray(cfg.memory_leak_kb_per_req * 1024))
        if self.pool is not None:
            async with self.pool:
                await self._query_then_maybe_fail()
                yield
        else:
            await self._query_then_maybe_fail()
            yield

    async def _query_then_maybe_fail(self) -> None:
        if self.cfg.db_query_ms:
            await asyncio.sleep(self.cfg.db_query_ms / 1000)
        if self.cfg.error_rate and random.random() < self.cfg.error_rate:
            raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "injected failure")


def create_app(cfg: Config | None = None) -> FastAPI:
    cfg = cfg or Config()
    bottlenecks = Bottlenecks(cfg)
    cart_ids = itertools.count(1)

    app = FastAPI(title="Surge SUT")
    app.state.config = cfg

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    api = APIRouter(prefix="/api", dependencies=[Depends(bottlenecks)])

    @api.get("/products")
    async def list_products(page: int = 1) -> dict[str, Any]:
        page = max(page, 1)
        items = [
            {"id": i, "name": f"product-{i}", "price_cents": 999 + i}
            for i in range((page - 1) * 10 + 1, page * 10 + 1)
        ]
        return {"page": page, "items": items}

    @api.post("/cart", status_code=status.HTTP_201_CREATED)
    async def create_cart() -> dict[str, str]:
        return {"id": str(next(cart_ids))}

    @api.post("/checkout/{cart_id}")
    async def checkout(cart_id: str) -> dict[str, str]:
        return {"cart_id": cart_id, "status": "confirmed"}

    app.include_router(api)
    return app


app = create_app()
