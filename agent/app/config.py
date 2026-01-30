from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Agent configuration settings."""
    
    agent_api_key: str
    agent_host: str = "0.0.0.0"
    agent_port: int = 8080
    ws_port: int = 8081
    
    # Monitoring settings
    monitor_interval: int = 60
    cpu_threshold: float = 80.0
    memory_threshold: float = 80.0
    log_error_patterns: str = "ERROR,FATAL,Exception,Traceback"
    
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)
    
    @property
    def error_patterns_list(self) -> list[str]:
        """Parse error patterns from comma-separated string."""
        return [p.strip() for p in self.log_error_patterns.split(',') if p.strip()]


settings = Settings()

