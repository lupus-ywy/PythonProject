from __future__ import annotations

from functools import lru_cache
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from app.config import settings

# ===================== 核心：配置Python全局代理 =====================
import os
import requests
# 替换为你的代理地址（无密码直接写http://ip:端口）
PROXY_URL = "http://192.168.187.117:7897"
# 有账号密码则写：PROXY_URL = "http://用户名:密码@你的代理IP:代理端口"

# 配置requests库代理（huggingface_hub基于requests）
os.environ['HTTP_PROXY'] = PROXY_URL
os.environ['HTTPS_PROXY'] = PROXY_URL
os.environ['NO_PROXY'] = 'localhost,127.0.0.1'

# 强制huggingface_hub使用代理
from huggingface_hub import configure_http_backend
def proxy_backend():
    session = requests.Session()
    session.proxies = {
        "http": PROXY_URL,
        "https": PROXY_URL,
    }
    return session
configure_http_backend(proxy_backend)
# ================================================================

@lru_cache(maxsize=1)
def _load_reranker():
    model_name = settings.audio_rerank_model
    # 保留原加载逻辑，无需额外修改
    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(model_name)
    model.eval()
    return tok, model

def rerank_scores(query: str, texts: list[str]) -> list[float]:
    if not texts:
        return []

    tok, model = _load_reranker()
    bs = int(getattr(settings, "audio_rerank_batch_size", 16))
    out: list[float] = []

    with torch.no_grad():
        for i in range(0, len(texts), bs):
            chunk = texts[i : i + bs]
            enc = tok(
                [query] * len(chunk),
                chunk,
                padding=True,
                truncation=True,
                max_length=int(getattr(settings, "audio_rerank_max_len", 512)),
                return_tensors="pt",
            )
            logits = model(**enc).logits

            if logits.dim() == 2 and logits.size(-1) >= 1:
                s = logits[:, 0]
            else:
                s = logits.view(-1)

            out.extend([float(x) for x in s.cpu().tolist()])
    return out

# 你的测试代码
text=[
    "今天的午饭是红烧排骨",
    "我走路见到了一百块钱",
    "今天是晴天，天气真不错"
]
print(rerank_scores("今天天气不错", text))