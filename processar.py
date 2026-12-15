#!/usr/bin/env python3
"""
Baixa as fotos do site da Convertr (Pietro B2B) listadas em manifesto.csv,
guarda em originais/SKU/ e grava a versão comprimida em comprimidas/SKU/.

Modos:
    python processar.py medir                  # só mede o peso total (não baixa nada)
    python processar.py processar --lote 1     # baixa e comprime o lote 1
    python processar.py processar --lote todos # todos os lotes

Cada lote tem até 25 SKUs, na ordem do manifesto.
Fotos já baixadas ou já comprimidas são puladas (pode rodar de novo sem duplicar).
Vídeos (.mp4) são guardados só em originais/ e não são comprimidos.
Regras de compressão: as mesmas do compress.py (JPG, até 200 KB, largura máxima de 1080 px).
Comprimidas antigas mais largas que 1080 px são refeitas automaticamente.
"""

import argparse
import csv
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from compress import LARGURA_MAX, comprimir, preparar

RAIZ = Path(__file__).resolve().parent
MANIFESTO = RAIZ / "manifesto.csv"
RELATORIOS = RAIZ / "relatorios"
SKUS_POR_LOTE = 25
LIMITE_BYTES = 200 * 1024
VIDEO = {".mp4", ".mov", ".webm"}
AGENTE = {"User-Agent": "Mozilla/5.0 (pietro-b2b-compressao)"}
PARALELO = 12


def ler_manifesto():
    with MANIFESTO.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def lotes(linhas):
    skus = list(dict.fromkeys(l["sku"] for l in linhas))
    grupos = [skus[i:i + SKUS_POR_LOTE] for i in range(0, len(skus), SKUS_POR_LOTE)]
    return grupos


def pedir(url, metodo="GET", tentativas=3):
    for t in range(tentativas):
        try:
            req = urllib.request.Request(url, headers=AGENTE, method=metodo)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.headers, (r.read() if metodo == "GET" else b"")
        except Exception as e:  # noqa: BLE001
            if t == tentativas - 1:
                raise e
            time.sleep(2 * (t + 1))


def tamanho(url):
    """Peso do arquivo sem baixar: HEAD; se o servidor recusar, pede só 1 byte."""
    try:
        h, _ = pedir(url, "HEAD", tentativas=2)
        if h.get("Content-Length"):
            return int(h["Content-Length"])
    except Exception:  # noqa: BLE001
        pass
    req = urllib.request.Request(url, headers={**AGENTE, "Range": "bytes=0-0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        cr = r.headers.get("Content-Range", "")
        if "/" in cr:
            return int(cr.rsplit("/", 1)[1])
        return int(r.headers.get("Content-Length") or 0)


def medir(linhas):
    total, falhas, feitos = 0, [], 0

    def um(l):
        try:
            return l, tamanho(l["url"]), None
        except Exception as e:  # noqa: BLE001
            return l, 0, str(e)

    with ThreadPoolExecutor(PARALELO) as ex:
        for l, t, erro in ex.map(um, linhas):
            feitos += 1
            total += t
            if erro:
                falhas.append((l["original"], erro))
            if feitos % 200 == 0:
                print(f"{feitos}/{len(linhas)} medidos", flush=True)
    RELATORIOS.mkdir(exist_ok=True)
    mb = total / 1024 / 1024
    texto = [
        "# Medição do peso das originais",
        "",
        f"- Arquivos no manifesto: {len(linhas)}",
        f"- Peso total das originais: {mb:,.0f} MB",
        f"- Média por arquivo: {mb / max(len(linhas) - len(falhas), 1):,.2f} MB",
        f"- Links que não responderam: {len(falhas)}",
        f"- Lotes: {len(lotes(linhas))} (até {SKUS_POR_LOTE} SKUs cada)",
        "",
    ]
    texto += [f"- {o}: {e}" for o, e in falhas]
    (RELATORIOS / "medicao.md").write_text("\n".join(texto) + "\n", encoding="utf-8")
    print("\n".join(texto))


def processar(linhas, lote):
    grupos = lotes(linhas)
    if lote == "todos":
        escolhidos = {s for g in grupos for s in g}
        nome = "todos"
    else:
        n = int(lote)
        if not 1 <= n <= len(grupos):
            print(f"Lote inválido. Existem {len(grupos)} lotes.")
            return 1
        escolhidos = set(grupos[n - 1])
        nome = f"{n:02d}"

    ok, pulados, acima, falhas, videos = 0, 0, [], [], 0
    escolhidas = [l for l in linhas if l["sku"] in escolhidos]

    def baixar(l):
        orig = RAIZ / l["original"]
        if orig.exists():
            return l, None
        try:
            _, dados = pedir(l["url"])
            orig.parent.mkdir(parents=True, exist_ok=True)
            orig.write_bytes(dados)
            return l, None
        except Exception as e:  # noqa: BLE001
            return l, str(e)

    baixadas = []
    with ThreadPoolExecutor(PARALELO) as ex:
        for i, (l, erro) in enumerate(ex.map(baixar, escolhidas), 1):
            if erro:
                falhas.append(f"{l['original']}: {erro}")
            else:
                baixadas.append(l)
            if i % 100 == 0:
                print(f"{i}/{len(escolhidas)} baixadas", flush=True)

    for l in baixadas:
        orig = RAIZ / l["original"]
        comp = RAIZ / l["comprimida"]
        try:
            if orig.suffix.lower() in VIDEO:
                videos += 1
                continue
            if comp.exists():
                with Image.open(comp) as atual:
                    larga = atual.width > LARGURA_MAX
                if not larga:
                    pulados += 1
                    continue
            img = preparar(orig, nitidez=True)
            q, dados, coube = comprimir(img, LIMITE_BYTES)
            comp.parent.mkdir(parents=True, exist_ok=True)
            comp.write_bytes(dados)
            ok += 1
            if not coube:
                acima.append(f"{l['comprimida']} ({len(dados) // 1024} KB)")
        except Exception as e:  # noqa: BLE001
            falhas.append(f"{l['original']}: {e}")

    RELATORIOS.mkdir(exist_ok=True)
    texto = [
        f"# Relatório do lote {nome}",
        "",
        f"- SKUs no lote: {len(escolhidos)}",
        f"- Comprimidas agora: {ok}",
        f"- Já existiam (puladas): {pulados}",
        f"- Vídeos guardados sem compressão: {videos}",
        f"- Acima de 200 KB: {len(acima)}",
        f"- Falhas: {len(falhas)}",
        "",
    ]
    if acima:
        texto += ["## Acima de 200 KB", ""] + [f"- {a}" for a in acima] + [""]
    if falhas:
        texto += ["## Falhas", ""] + [f"- {f}" for f in falhas] + [""]
    (RELATORIOS / f"lote-{nome}.md").write_text("\n".join(texto), encoding="utf-8")
    print("\n".join(texto))
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("modo", choices=["medir", "processar"])
    p.add_argument("--lote", default="1")
    a = p.parse_args()
    linhas = ler_manifesto()
    if a.modo == "medir":
        medir(linhas)
        return 0
    return processar(linhas, a.lote)


if __name__ == "__main__":
    sys.exit(main())
