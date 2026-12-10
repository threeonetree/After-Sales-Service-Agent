"""Explicitly opt-in clients; offline modes never import model.factory."""

import os

import yaml
from dotenv import load_dotenv

from evals.benchmark.assets import ROOT
from utils.model_errors import require_dashscope_api_key


def chat_client():
    from langchain_openai import ChatOpenAI
    load_dotenv(ROOT / ".env", override=False)
    config = yaml.safe_load((ROOT / "config/rag.yml").read_text(encoding="utf-8"))
    return ChatOpenAI(model=config["chat_model_name"], api_key=require_dashscope_api_key(),
                      base_url=os.getenv("DASHSCOPE_BASE_URL", "").strip() or "https://dashscope.aliyuncs.com/compatible-mode/v1",
                      extra_body={"enable_thinking": False}, temperature=0, max_retries=0,
                      max_completion_tokens=1600, timeout=60)


def embedding_client():
    from langchain_community.embeddings import DashScopeEmbeddings
    load_dotenv(ROOT / ".env", override=False)
    require_dashscope_api_key()
    config = yaml.safe_load((ROOT / "config/rag.yml").read_text(encoding="utf-8"))
    return DashScopeEmbeddings(model=config["embedding_model_name"])
