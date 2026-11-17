"""Gera o notebook de demonstração para o Google Colab (usado por preparar_hf.py).

O notebook não depende do GitHub: baixa o código da demo (app.py + pedidojson/) da pasta `demo/` do repositório do
modelo no Hugging Face e abre a mesma interface Gradio do app, com link público.
"""
from __future__ import annotations

import json


def _md(texto: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": texto.strip("\n").splitlines(keepends=True)}


def _code(texto: str) -> dict:
    return {
        "cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
        "source": texto.strip("\n").splitlines(keepends=True),
    }


def notebook(repo_modelo: str, versoes: dict[str, str]) -> str:
    pip = " ".join(f"{k}=={v}" for k, v in versoes.items())
    celulas = [
        _md(f"""
# PedidoJSON PT-BR — demo no Colab

Cardápio + pedido em texto livre (pt-BR) → JSON validado, usando só produtos do cardápio.
Modelo: [`{repo_modelo}`](https://huggingface.co/{repo_modelo}) (Qwen2.5-1.5B-Instruct + LoRA) com guardrails.

**Como rodar (cerca de 3 minutos na primeira vez):**

1. Menu **Ambiente de execução → Alterar o tipo de ambiente de execução → GPU T4** → Salvar.
2. Menu **Ambiente de execução → Executar tudo**.
3. A interface aparece no fim da página e também num link público `*.gradio.live`. Os 3 exemplos já vêm processados.

Na T4 o modelo roda em float16 (a T4 não tem bfloat16 nativo); a avaliação do model card usou bfloat16 numa RTX 3060,
então uma saída ou outra pode diferir.
"""),
        _code(f"""
# 1. Dependências (versões iguais às do projeto)
%pip install -q {pip}
"""),
        _code(f"""
# 2. Baixa o código da demo do repositório do modelo no Hugging Face
import os, sys
import torch
from huggingface_hub import snapshot_download

REPO = "{repo_modelo}"
print("GPU:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "nenhuma: vai rodar em CPU, bem mais lento")
pasta = snapshot_download(REPO, allow_patterns=["demo/*"])
sys.path.insert(0, os.path.join(pasta, "demo"))
os.environ["ADAPTADOR"] = REPO
"""),
        _code("""
# 3. Carrega o modelo e abre a interface (link público válido por 72 h)
import app
app.demo.launch(share=True)
"""),
        _md("""
## Sem interface

A função `app.extrair(cardapio, pedido)` devolve o JSON e as notas do pós-processamento (correções dos guardrails,
nova tentativa, tempo). Cardápio: um produto por linha, tamanhos entre parênteses.
"""),
        _code("""
cardapio = \"\"\"X-Burguer
X-Salada
Batata Frita (P, M, G)
Coca-Cola Lata
Guaraná Lata\"\"\"
pedido = "boa noite, dois x salada sem tomate, uma fritas média e um suco de laranja"

resultado, notas = app.extrair(cardapio, pedido)
print(notas)
resultado
"""),
    ]
    nb = {
        "cells": celulas,
        "metadata": {
            "accelerator": "GPU",
            "colab": {"provenance": [], "gpuType": "T4"},
            "kernelspec": {"display_name": "Python 3", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 0,
    }
    return json.dumps(nb, ensure_ascii=False, indent=1) + "\n"
