from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: str = "gemini"  # gemini | openai

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_embedding_model: str = "models/text-embedding-004"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    chroma_persist_dir: str = "./data/chroma"
    upload_dir: str = "./data/uploads"
    chunk_size: int = 1000
    chunk_overlap: int = 200

    hybrid_vector_weight: float = 0.6
    hybrid_bm25_weight: float = 0.4
    retrieval_k: int = 6

    enable_ocr: bool = True
    ocr_min_text_length: int = 50

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"


settings = Settings()
