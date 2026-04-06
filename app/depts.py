from langchain_community.embeddings import DashScopeEmbeddings
from langchain_community.llms import Tongyi
from app.config import settings
from app.rag.vectorstore import get_vectorstore, get_audio_vectorstore


def get_llm():
    return Tongyi(
        model=settings.model_name,
        dashscope_api_key=settings.qwen_api_key,
        temperature=0.2,
        streaming=True,  # 支持流式输出
    )


def get_embeddings():
    return DashScopeEmbeddings(
        model=settings.embedding_model_name,
        dashscope_api_key=settings.qwen_api_key
    )


def get_vs():
    return get_vectorstore(get_embeddings())

def get_audio_vs():
    return get_audio_vectorstore(get_embeddings())

if __name__ == '__main__':
    print('--------------')
    print(get_llm())
    print('--------------')
    print(get_vs())
    print('--------------')