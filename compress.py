#!/usr/bin/env python3
"""
Compressão de imagens para o site de atacado da Pietro Moda Fitness (Pietro B2B).

Regras:
- Saída sempre em JPG.
- Cada arquivo com no máximo 200 KB (ajustável com --max-kb).
- Dimensões em pixels nunca mudam.
- Leve ajuste de nitidez antes da compressão (desligável com --sem-nitidez).
- Metadados (EXIF) removidos; a orientação da foto é aplicada antes.

Uso:
    pip install pillow
    python compress.py PASTA_ENTRADA PASTA_SAIDA
    python compress.py PASTA_ENTRADA PASTA_SAIDA --max-kb 200 --sem-nitidez

As imagens originais nunca são alteradas. Subpastas são mantidas na saída.
"""

import argparse
import io
import sys
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

EXTENSOES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
QUALIDADE_MAX = 95
QUALIDADE_MIN = 40


def preparar(caminho: Path, nitidez: bool) -> Image.Image:
    img = Image.open(caminho)
    img = ImageOps.exif_transpose(img)  # aplica a orientação da câmera
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        fundo = Image.new("RGB", img.size, (255, 255, 255))
        fundo.paste(img, mask=img.split()[-1])
        img = fundo
    elif img.mode != "RGB":
        img = img.convert("RGB")
    if nitidez:
        img = img.filter(ImageFilter.UnsharpMask(radius=1.0, percent=60, threshold=2))
    return img


def salvar_jpg(img: Image.Image, qualidade: int) -> bytes:
    buf = io.BytesIO()
    img.save(
        buf,
        format="JPEG",
        quality=qualidade,
        optimize=True,
        progressive=True,
        subsampling="4:2:0" if qualidade < 90 else "4:4:4",
    )
    return buf.getvalue()


def comprimir(img: Image.Image, limite_bytes: int):
    """Maior qualidade que cabe no limite (busca binária)."""
    melhor = None
    baixo, alto = QUALIDADE_MIN, QUALIDADE_MAX
    while baixo <= alto:
        q = (baixo + alto) // 2
        dados = salvar_jpg(img, q)
        if len(dados) <= limite_bytes:
            melhor = (q, dados)
            baixo = q + 1
        else:
            alto = q - 1
    if melhor is None:
        return QUALIDADE_MIN, salvar_jpg(img, QUALIDADE_MIN), False
    return melhor[0], melhor[1], True


def main() -> int:
    p = argparse.ArgumentParser(description="Comprime imagens para JPG de até 200 KB sem mudar as dimensões.")
    p.add_argument("entrada", type=Path)
    p.add_argument("saida", type=Path)
    p.add_argument("--max-kb", type=int, default=200)
    p.add_argument("--sem-nitidez", action="store_true")
    a = p.parse_args()

    if not a.entrada.is_dir():
        print(f"Pasta de entrada não encontrada: {a.entrada}")
        return 1

    limite = a.max_kb * 1024
    arquivos = sorted(f for f in a.entrada.rglob("*") if f.suffix.lower() in EXTENSOES)
    if not arquivos:
        print("Nenhuma imagem encontrada.")
        return 1

    ok, acima, erros = 0, [], []
    for f in arquivos:
        destino = a.saida / f.relative_to(a.entrada).with_suffix(".jpg")
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            img = preparar(f, nitidez=not a.sem_nitidez)
            q, dados, coube = comprimir(img, limite)
            destino.write_bytes(dados)
            kb = len(dados) / 1024
            status = "ok" if coube else "ACIMA DO LIMITE"
            print(f"{status:16} {f.relative_to(a.entrada)}  {img.width}x{img.height}  q{q}  {kb:.0f} KB")
            if coube:
                ok += 1
            else:
                acima.append(f.name)
        except Exception as e:  # noqa: BLE001
            erros.append(f"{f.name}: {e}")
            print(f"ERRO             {f.relative_to(a.entrada)}  {e}")

    print(f"\nResumo: {ok} ok, {len(acima)} acima do limite, {len(erros)} com erro, de {len(arquivos)} imagens.")
    if acima:
        print("Acima do limite mesmo na qualidade mínima (revisar ou reduzir dimensões com autorização):")
        for n in acima:
            print(f"  - {n}")
    return 0 if not erros else 2


if __name__ == "__main__":
    sys.exit(main())
