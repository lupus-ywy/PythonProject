# check_chroma.py

import chromadb
from app.config import settings  # 导入你的配置

# 1. 连接到你的 ChromaDB 服务
#    确保这里的 host 和 port 与你在 settings.py 中配置的完全一致
client = chromadb.HttpClient(
    host=settings.chroma_host,
    port=settings.chroma_port
)

# 2. 获取你正在使用的 Collection
#    确保 collection_name 也与 settings.py 中一致
collection_name = settings.collection_name
collection = client.get_collection(name=collection_name)

print(f"--- 正在查看 Collection: '{collection_name}' ---")

# 3. 获取集合中的基本信息
count = collection.count()
print(f"集合中的文档总数: {count}")

if count == 0:
    print("集合是空的，没有数据可显示。")
else:
    # 4. 获取并打印所有文档的内容
    #    - get() 方法可以获取集合中的所有数据
    #    - include=['documents', 'metadatas', 'embeddings'] 表示你想要获取文档内容、元数据和向量
    #    - 通常我们只关心 documents 和 metadatas
    results = collection.get(
        include=['documents', 'metadatas']
    )

    print("\n--- 集合中的文档内容 ---")
    # results 是一个字典，我们遍历它
    for i, doc in enumerate(results['documents']):
        metadata = results['metadatas'][i]
        print(f"\n--- 文档 {i + 1} ---")
        print(f"ID: {results['ids'][i]}")
        print(f"元数据 (Metadata): {metadata}")
        print(f"文档内容 (Document): {doc}")

print("\n--- 检查完成 ---")