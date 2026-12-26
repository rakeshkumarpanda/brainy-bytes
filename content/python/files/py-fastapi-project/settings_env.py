# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
# Example "settings_env" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Settings for every place the app runs, read from the environment with pydantic-settings.
# pip install pydantic-settings
import os
import tempfile
from functools import lru_cache

from pydantic import BaseModel, Field, PostgresDsn, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class PoolSettings(BaseModel):
    size: int = Field(5, ge=1, le=100)
    timeout: float = 30.0


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="BOOKSHOP_", env_file=".env", env_nested_delimiter="__",
                                      extra="ignore")
    app_name: str = "Bookshop"
    environment: str = "dev"
    debug: bool = False
    database_url: PostgresDsn = "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop"
    secret_key: SecretStr                                 # no default: the app must not start without it
    cors_origins: list[str] = []
    pool: PoolSettings = PoolSettings()


folder = tempfile.mkdtemp()
os.chdir(folder)
with open(".env", "w") as f:                              # a developer's local file, never committed to git
    f.write("BOOKSHOP_SECRET_KEY=dev-only-secret\nBOOKSHOP_DEBUG=true\nBOOKSHOP_POOL__SIZE=2\n")

# 1. Only the .env file
s = Settings()
print("1.", s.environment, "debug", s.debug, "pool", s.pool.size, "| secret shows as", s.secret_key)
print("   the real secret is only given on purpose:", s.secret_key.get_secret_value())

# 2. Real environment variables win over .env (this is how a server or a container sets them)
os.environ.update({"BOOKSHOP_ENVIRONMENT": "prod", "BOOKSHOP_DEBUG": "false", "BOOKSHOP_POOL__SIZE": "20",
                   "BOOKSHOP_CORS_ORIGINS": '["https://shop.example.com"]',
                   "BOOKSHOP_DATABASE_URL": "postgresql+asyncpg://app:pw@db.internal:5432/shop"})
s = Settings()
print("2.", s.environment, "debug", s.debug, "pool", s.pool.size, "cors", s.cors_origins)
print("   database host", s.database_url.hosts()[0]["host"], "| password visible in repr(s):", ":pw@" in repr(s))

# 3. Arguments win over everything (handy in tests)
print("3.", Settings(environment="test", pool={"size": 1}).pool.size)

# 4. A wrong value stops the app at start up, not at the first request
os.environ["BOOKSHOP_POOL__SIZE"] = "lots"
os.environ["BOOKSHOP_DATABASE_URL"] = "mysql://db/shop"
try:
    Settings()
except ValidationError as error:
    for e in error.errors():
        print("4.", ".".join(map(str, e["loc"])), "->", e["msg"][:70])
os.environ["BOOKSHOP_POOL__SIZE"] = "20"
del os.environ["BOOKSHOP_DATABASE_URL"]


# 5. Read once, share everywhere: FastAPI code uses Depends(get_settings)
@lru_cache
def get_settings() -> Settings:
    return Settings()


print("5. same object each time:", get_settings() is get_settings(), "| reads so far:", get_settings.cache_info().misses)
