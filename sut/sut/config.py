"""Injectable bottlenecks. Every knob defaults to "off"; set via SUT_<NAME> env vars."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SUT_", extra="ignore")

    artificial_latency_ms: int = Field(0, ge=0)  # fixed added latency (non-blocking)
    error_rate: float = Field(0.0, ge=0.0, le=1.0)  # probability of an injected 500
    cpu_burn_ms: int = Field(0, ge=0)  # busy loop per request (blocks the event loop)
    db_pool_size: int = Field(0, ge=0)  # simulated connection pool; 0 = unlimited
    db_query_ms: int = Field(5, ge=0)  # time each request holds a pool slot
    memory_leak_kb_per_req: int = Field(0, ge=0)  # retained per request
