import importlib
import re
from pathlib import Path
import pandas as pd

try:
  spacy = importlib.import_module("spacy")

  try:
    _NLP = spacy.load("pt_core_news_sm")
  except Exception:
    _NLP = None
except ImportError:
  _NLP = None

ROOT_DIR = Path(__file__).resolve().parent
CSV_PATH = ROOT_DIR / "dicionario_libras.csv"
IMAGES_DIR = ROOT_DIR / "imagens_libras"
VIDEOS_DIR = ROOT_DIR / "videos_libras"

#REGEX!!!
def extrair_palavras(texto):
  return re.findall(r"[A-Za-zÀ-ÿ0-9]+(?:['’][A-Za-zÀ-ÿ]+)?", texto or "")


def normalizar_palavra(palavra):
  return re.sub(
      r"^[^\wÀ-ÿ]+|[^\wÀ-ÿ]+$", "", palavra or "", flags=re.UNICODE
  ).lower()

#lematização
def lematizar(palavra):
  limpa = normalizar_palavra(palavra)
  if not limpa:
    return ""
  if _NLP is not None:
    doc = _NLP(limpa)
    for token in doc:
      if token.lemma_:
        return token.lemma_.lower()
  return limpa

#csv
def carregar_dicionario(csv_path=CSV_PATH):
  return pd.read_csv(csv_path, delimiter=",")

#busca - trocar por ollama
def buscar_palavra(palavra, dicionario):
  """Busca correspondência exata, lematizada ou variante numerada (ex: palavra2)."""
  if dicionario is None or dicionario.empty:
    return None

  limpa = normalizar_palavra(palavra)
  if not limpa:
    return None

  # buscar
  resultado = dicionario[dicionario["word"].astype(str).str.lower() == limpa]
  if not resultado.empty:
    return resultado.iloc[0]

  # 2. lematizar
  palavra_lematizada = lematizar(limpa)
  if palavra_lematizada and palavra_lematizada != limpa:
    resultado_lema = dicionario[
        dicionario["word"].astype(str).str.lower() == palavra_lematizada
    ]
    if not resultado_lema.empty:
      return resultado_lema.iloc[0]

  # 3. variantes
  regex = re.compile(f"^{re.escape(limpa)}\\d+$", re.IGNORECASE)
  variantes = dicionario[
      dicionario["word"].astype(str).str.match(regex, na=False)
  ]
  if not variantes.empty:
    return variantes.iloc[0]

  return None


def buscar_candidatos(palavra, dicionario):
  """Retorna os sentidos da palavra, incluindo variantes numeradas."""
  if dicionario is None:
    return pd.DataFrame(columns=["word"])
  if dicionario.empty:
    return dicionario.iloc[0:0]

  limpa = normalizar_palavra(palavra)
  if not limpa:
    return dicionario.iloc[0:0]

  palavras_csv = dicionario["word"].astype(str).str.lower()
  base = re.sub(r"\d+$", "", limpa)
  return dicionario[palavras_csv.str.match(
      rf"^{re.escape(base)}\d*$", na=False
  )]


def caminho_imagem_sinal(palavra_dicionario):
  """Retorna o Path da imagem local se existir, ou None."""
  if not palavra_dicionario:
    return None
  caminho = IMAGES_DIR / f"{palavra_dicionario}.jpg"
  return caminho if caminho.is_file() else None


def caminho_video_sinal(palavra_dicionario):
  """Retorna o vídeo local do sinal se existir, ou None."""
  if not palavra_dicionario:
    return None
  caminho = VIDEOS_DIR / f"{palavra_dicionario}.mp4"
  return caminho if caminho.is_file() else None


def montar_fila_exibicao(texto, dicionario, seletor_sentido=None):
  """Cria a sequência de passos (palavra, lema ou soletração letra por letra)."""
  fila = []
  for token in extrair_palavras(texto):
    limpa = normalizar_palavra(token)
    if not limpa:
      continue

    candidatos = buscar_candidatos(limpa, dicionario)
    resultado = None
    if not candidatos.empty:
      exatos = candidatos[
          candidatos["word"].astype(str).str.lower() == limpa
      ]
      if not exatos.empty:
        resultado = exatos.iloc[0]
      elif seletor_sentido is not None and len(candidatos) > 1:
        resultado = seletor_sentido(token, candidatos, texto)
      if resultado is None:
        resultado = candidatos.iloc[0]

    if resultado is not None:
      palavra_ref = str(resultado["word"])
      fila.append({
          "titulo": f"Sinal: {palavra_ref}",
          "texto": str(resultado["interpretation"]),
          "imagem_path": caminho_imagem_sinal(palavra_ref),
          "arquivo_esperado": f"{palavra_ref}.jpg",
          "video_path": caminho_video_sinal(palavra_ref),
          "video_esperado": f"{palavra_ref}.mp4",
          "delay": 2000,
      })
      continue

    palavra_lematizada = lematizar(limpa)
    resultado_lema = buscar_palavra(palavra_lematizada, dicionario)
    if resultado_lema is not None:
      palavra_ref = str(resultado_lema["word"])
      fila.append({
          "titulo": f"Sinal (lema: {palavra_lematizada}): {palavra_ref}",
          "texto": str(resultado_lema["interpretation"]),
          "imagem_path": caminho_imagem_sinal(palavra_ref),
          "arquivo_esperado": f"{palavra_ref}.jpg",
          "video_path": caminho_video_sinal(palavra_ref),
          "video_esperado": f"{palavra_ref}.mp4",
          "delay": 2000,
      })
      continue

    # datilografia
    fila.append({
        "titulo": f"Soletrando: {token.upper()}",
        "texto": (
            f"Palavra '{token}' não encontrada. Exibindo letra por letra..."
        ),
        "imagem_path": None,
        "arquivo_esperado": None,
        "delay": 1500,
    })

    for letra in limpa:
      resultado_letra = buscar_palavra(letra, dicionario)
      if resultado_letra is not None:
        palavra_ref = str(resultado_letra["word"])
        fila.append({
            "titulo": f"Letra: {letra.upper()}",
            "texto": f"Datilologia da letra '{letra.upper()}'.",
            "imagem_path": caminho_imagem_sinal(palavra_ref),
            "arquivo_esperado": f"{palavra_ref}.jpg",
            "video_path": caminho_video_sinal(palavra_ref),
            "video_esperado": f"{palavra_ref}.mp4",
            "delay": 1000,
        })
      else:
        fila.append({
            "titulo": f"Letra: {letra.upper()}",
            "texto": f"Letra '{letra}' não encontrada no dicionário.",
            "imagem_path": None,
            "arquivo_esperado": None,
            "video_path": None,
            "video_esperado": None,
            "delay": 1000,
        })

  return fila