"""Configuração da Alice (compatível com execução local e nuvem)."""
import json
import os

import sys
PASTA = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
ARQUIVO = os.path.join(PASTA, "config.json")

PROVEDORES = {
    "groq": {
        "nome": "Groq (muito rápido)",
        "base_url": "https://api.groq.com/openai/v1",
    },
    "openrouter": {
        "nome": "OpenRouter (vários modelos / reserva)",
        "base_url": "https://openrouter.ai/api/v1",
    },
    "openai": {
        "nome": "OpenAI",
        "base_url": "https://api.openai.com/openai/v1",
    },
    "gemini": {
        "nome": "Gemini (compatível OpenAI)",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
    },
    "custom": {
        "nome": "Personalizado (OpenAI-compatible)",
        "base_url": "",
    },
}

PADRAO = {
    "provedor": "openrouter",
    "base_url": "https://openrouter.ai/api/v1",
    "chave": "",
    "modelo": "",
    "fallback_ativo": False,
    "fallback_provedor": "openrouter",
    "fallback_base_url": "https://openrouter.ai/api/v1",
    "fallback_chave": "",
    "fallback_modelo": "",
}


def carregar():
    dados = dict(PADRAO)
    try:
        with open(ARQUIVO, encoding="utf-8") as f:
            salvo = json.load(f)
        if isinstance(salvo, dict):
            dados.update(salvo)
    except (OSError, ValueError):
        pass
    # Variáveis de ambiente têm prioridade na nuvem (Render / Railway / Fly.io)
    if os.environ.get("ALICE_API_KEY"):
        dados["chave"] = os.environ["ALICE_API_KEY"].strip()
    if os.environ.get("ALICE_BASE_URL"):
        dados["base_url"] = os.environ["ALICE_BASE_URL"].strip()
    if os.environ.get("ALICE_MODEL"):
        dados["modelo"] = os.environ["ALICE_MODEL"].strip()
    if os.environ.get("ALICE_PROVIDER"):
        dados["provedor"] = os.environ["ALICE_PROVIDER"].strip()
    return dados


def salvar(dados):
    limpo = dict(PADRAO)
    limpo.update(dados)
    with open(ARQUIVO, "w", encoding="utf-8") as f:
        json.dump(limpo, f, ensure_ascii=False, indent=2)
