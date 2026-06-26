from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    admin_login: str = "admin"
    admin_password: str = "admin123"
    secret_key: str = "change-me"
    mmdb_license_key: str = ""
    database_url: str = "sqlite://db.sqlite3"

    class Config:
        env_file = ".env"


settings = Settings()
