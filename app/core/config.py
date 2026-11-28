from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    app_name: str = "multilingual-cs-agent"
    env: str = "dev"

    dashscope_api_key: str = ""
    llm_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    llm_model_chat: str = "qwen3.7-flash"
    llm_model_router: str = "qwen3.7-flash"
    llm_enable_thinking: bool = False
    llm_timeout_s: float = 30.0
    # 按百炼控制台实际单价填写；未填时成本字段会偏低，README 需注明口径
    llm_price_in_cny_per_1k: float = 0.0
    llm_price_out_cny_per_1k: float = 0.0
    llm_router_max_tokens: int = 400
    llm_answer_max_tokens: int = 900

    embed_provider: str = "bailian"
    embed_model: str = "text-embedding-v3"
    embed_dim: int = 1024

    vector_store: str = "local"
    data_dir: Path = Path("./data")
    qdrant_path: Path = Path("./data/qdrant")
    chroma_dir: Path = Path("./data/chroma")
    kb_dir: Path = Path("../project2-data/data")
    eval_dir: Path = Path("../project2-data/data/eval")

    lang_mode: str = "AUTO"
    prompt_version: str = "v2"

    jwt_secret: str = "dev-only-change-me"
    jwt_ttl_minutes: int = 720
    admin_username: str = "admin"
    admin_password: str = "admin123"
    agent_username: str = "agent"
    agent_password: str = "agent123"
    database_url: str = "sqlite:///./data/app.db"

    mock_erp: bool = True

    retrieval_top_k: int = 5
    bm25_weight: float = 0.4


@lru_cache
def get_settings() -> Settings:
    return Settings()