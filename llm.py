import os
import re
import shutil
import subprocess


def modelo_ollama_disponivel():
  """Retorna o modelo local escolhido ou None quando Ollama não está pronto."""
  executavel = shutil.which("ollama")
  if executavel is None:
    return None

  try:
    resultado = subprocess.run(
        [executavel, "list"], capture_output=True, text=True,
        check=True, timeout=5,
    )
  except (OSError, subprocess.SubprocessError):
    return None

  modelos = [
      linha.split()[0]
      for linha in resultado.stdout.splitlines()[1:]
      if linha.split()
  ]
  preferido = os.environ.get("OLLAMA_MODEL")
  if preferido in modelos:
    return preferido
  return modelos[0] if modelos else None


def selecionar_sentido_ollama(token, candidatos, contexto, modelo):
  """Escolhe uma linha candidata usando a frase e suas definições."""
  if not modelo or len(candidatos) < 2:
    return None

  opcoes = []
  for indice, (_, linha) in enumerate(candidatos.iterrows(), start=1):
    palavra = str(linha.get("word", ""))
    significado = str(linha.get("interpretation", ""))
    exemplo = str(linha.get("example_portuguese_sentence", ""))
    opcoes.append(
        f"{indice}. {palavra}: {significado} Exemplo: {exemplo}"
    )

  prompt = (
      "Escolha qual acepção da palavra aparece nesta frase em português. "
      "Responda somente com o número da opção, sem explicações.\n"
      f"Frase: {contexto}\nPalavra: {token}\n"
      "Acepções:\n" + "\n".join(opcoes)
  )
  executavel = shutil.which("ollama")
  if executavel is None:
    return None

  try:
    resultado = subprocess.run(
        [executavel, "run", modelo, prompt], capture_output=True,
        text=True, check=True, timeout=30,
    )
  except (OSError, subprocess.SubprocessError):
    return None

  correspondencia = re.fullmatch(r"\s*(\d+)\s*", resultado.stdout)
  if correspondencia is None:
    return None
  indice = int(correspondencia.group(1)) - 1
  if indice < 0 or indice >= len(candidatos):
    return None
  return candidatos.iloc[indice]
