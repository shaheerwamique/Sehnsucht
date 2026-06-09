from pydantic import Field, ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", extra="ignore")

    mode: str = Field("development", validation_alias="APP_MODE")
    embedding_model: str = Field("all-MiniLM-L6-v2", validation_alias="EMBEDDING_MODEL")
    ticket_similarity_threshold: float = Field(0.8, validation_alias="TICKET_SIMILARITY_THRESHOLD")
    new_issue_threshold: float = Field(0.5, validation_alias="NEW_ISSUE_THRESHOLD")
    faiss_index_path: str = Field("./vector_store/faiss_index.pkl", validation_alias="FAISS_INDEX_PATH")
    tavily_api_key: str | None = Field(None, validation_alias="TAVILY_API_KEY")
    openai_api_key: str | None = Field(None, validation_alias="OPENAI_API_KEY")
    openai_model: str = Field("gpt-4o-mini", validation_alias="OPENAI_MODEL")


settings = Settings()
