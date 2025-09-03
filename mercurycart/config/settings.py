from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    ua_pool: str = Field(default="", validation_alias="MERCURY_UA_POOL")
    rate_limit_per_sec: float = Field(default=1.5, validation_alias="MERCURY_RATE_LIMIT_PER_SEC")
    request_timeout: int = Field(default=15, validation_alias="MERCURY_REQUEST_TIMEOUT")
    default_currency: str = Field(default="USD", validation_alias="MERCURY_DEFAULT_CURRENCY")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
