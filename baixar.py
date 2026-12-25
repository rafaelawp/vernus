import re
import urllib.request
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent
CSV_PATH = ROOT_DIR / "dicionario_libras.csv"
IMAGES_DIR = ROOT_DIR / "imagens_libras"
VIDEOS_DIR = ROOT_DIR / "videos_libras"
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "Chrome/120.0 Safari/537.36"
)


def _nome_seguro(valor):
  return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(valor)).strip(" .")


def baixar_arquivo(url, destino):
  if not isinstance(url, str) or not url.strip():
    return False
  if destino.is_file() and destino.stat().st_size > 0:
    return True

  requisicao = urllib.request.Request(
      url.strip(), headers={"User-Agent": USER_AGENT}
  )
  try:
    with urllib.request.urlopen(requisicao, timeout=30) as resposta:
      conteudo = resposta.read()
    if not conteudo:
      return False
    destino.write_bytes(conteudo)
    return True
  except Exception as erro:
    print(f"Erro ao baixar {destino.name}: {erro}")
    return False


def baixar_midias(dicionario):
  IMAGES_DIR.mkdir(parents=True, exist_ok=True)
  VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
  baixados = {"imagens": 0, "videos": 0}

  for _, linha in dicionario.iterrows():
    nome = _nome_seguro(linha.get("word", ""))
    if not nome:
      continue

    if baixar_arquivo(
        linha.get("hand_image_link"), IMAGES_DIR / f"{nome}.jpg"
    ):
      baixados["imagens"] += 1
    if baixar_arquivo(
        linha.get("video_link"), VIDEOS_DIR / f"{nome}.mp4"
    ):
      baixados["videos"] += 1

  return baixados


def main():
  try:
    dicionario = pd.read_csv(CSV_PATH, delimiter=",")
    resultado = baixar_midias(dicionario)
    print(
        f"Mídias verificadas: {resultado['imagens']} imagem(ns), "
        f"{resultado['videos']} vídeo(s)."
    )
  except Exception as erro:
    print(f"Erro ao carregar o dicionário: {erro}")


if __name__ == "__main__":
  main()
