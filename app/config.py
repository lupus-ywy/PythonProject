from pydantic import BaseModel
from dotenv import load_dotenv
import os

load_dotenv()


class Settings(BaseModel):
    qwen_api_key: str = os.getenv("QWEN_API_KEY", "")
    model_name: str = os.getenv("MODEL_NAME", "qwen-max")
    embedding_model_name: str = os.getenv("EMBEDDING_MODEL_NAME", "text-embedding-v1")

    qwen_base_url: str = os.getenv("QWEN_BASE_URL",
                                   "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation")
    embedding_base_url: str = os.getenv("EMBEDDING_BASE_URL",
                                        "https://dashscope.aliyuncs.com/api/v1/services/embeddings")

    chroma_dir: str = os.getenv("CHROMA_DIR", "./data/chroma")
    chroma_host: str = os.getenv("CHROMA_HOST", "localhost")
    chroma_port: int = int(os.getenv("CHROMA_PORT", "8000"))
    collection_name: str = os.getenv("COLLECTION_NAME", "knowledge_base")
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "800"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "120"))


settings = Settings()
