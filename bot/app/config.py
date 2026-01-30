from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    """Bot configuration settings."""
    
    telegram_bot_token: str
    agent_url: str = "http://agent:8080"
    agent_ws_url: str = "ws://agent:8081"
    agent_api_key: str = ""
    allowed_user_ids: str = ""  # Comma-separated list of Telegram user IDs
    
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra='ignore')
    
    @property
    def allowed_users_list(self) -> List[int]:
        """Parse allowed user IDs from comma-separated string."""
        if not self.allowed_user_ids:
            return []
        return [int(uid.strip()) for uid in self.allowed_user_ids.split(',') if uid.strip()]


settings = Settings()
