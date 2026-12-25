import tkinter as tk
from tkinter import messagebox, scrolledtext
import queue
import shutil
import subprocess
import threading
import PIL.Image
import PIL.ImageTk
from PIL import Image

from llm import modelo_ollama_disponivel, selecionar_sentido_ollama
from logica import CSV_PATH, carregar_dicionario, montar_fila_exibicao


# paleta de cores
TEAL = "#39636b"
TEAL_DARK = "#2e535a"
WHITE = "#ffffff"
PALE = "#f1f6f6"
INK = "#24383c"
MUTED = "#72878b"


class VernusGUI:
  def __init__(self, root):
    self.root = root
    self.root.title("Vernus")
    self.root.geometry("1120x760")
    self.root.minsize(920, 650)
    self.root.configure(bg=TEAL)

    self.after_id = None
    self.video_after_id = None
    self.video_process = None
    self.video_queue = None
    self.video_done = None
    self.request_id = 0
    self.ollama_model = None
    self.ollama_var = tk.BooleanVar(value=False)
    self._construir_interface()
    self._carregar_dados()
    self._atualizar_contador()
    self.root.protocol("WM_DELETE_WINDOW", self._fechar)
    self.root.after(100, self._verificar_ollama)

  def _carregar_dados(self):
    try:
      self.dicionario = carregar_dicionario(CSV_PATH)
    except Exception as erro:
      self.dicionario = None
      self.translation_label.config(text=f"Erro ao carregar dicionário: {erro}")
      self.status_var.set("Não foi possível carregar o dicionário.")
      self.root.after(
          250,
          lambda: messagebox.showerror(
              "Erro no dicionário",
              f"Não foi possível abrir {CSV_PATH.name}.\n\n{erro}",
          ),
      )

  def _construir_interface(self):
    # header
    header_frame = tk.Frame(self.root, bg=WHITE, height=78)
    header_frame.pack(fill="x")
    header_frame.pack_propagate(False)

    brand_frame = tk.Frame(header_frame, bg=WHITE)
    brand_frame.pack(side="left", pady=13, padx=24)
    tk.Label(
        brand_frame, text="VERNUS", bg=WHITE, fg=TEAL, font=("Arial", 19, "bold")
    ).pack(anchor="w")
    tk.Label(
        brand_frame,
        text="Tradutor de texto para LIBRAS",
        bg=WHITE,   
        fg=MUTED,
        font=("Arial", 8, "bold"),
    ).pack(anchor="w")

    tk.Button(
        header_frame,
        text="Sobre",
        command=self.mostrar_sobre,
        bg=WHITE,
        fg=TEAL,
        activebackground=PALE,
        relief="flat",
        font=("Arial", 10, "bold"),
        cursor="hand2",
    ).pack(side="right", padx=24)

    # janela
    main_frame = tk.Frame(self.root, bg=TEAL)
    main_frame.pack(fill="both", expand=True, padx=24, pady=(20, 16))

    tk.Label(
        main_frame,
        text=(
            "Digite uma frase em português para consultar o dicionário e"
            " acompanhar os sinais em sequência."
        ),
        bg=TEAL,
        fg="#dce9ea",
        font=("Arial", 10),
    ).pack(anchor="w", pady=(5, 17))

    panels_frame = tk.Frame(main_frame, bg=TEAL)
    panels_frame.pack(fill="both", expand=True)

    # entrada de texto
    left_frame = tk.Frame(panels_frame, bg=WHITE)
    left_frame.pack(side="left", fill="both", expand=True, padx=(0, 12))

    tk.Label(
        left_frame,
        text="TEXTO ORIGINAL",
        bg=WHITE,
        fg=TEAL,
        font=("Arial", 10, "bold"),
    ).pack(anchor="w", padx=17, pady=(16, 8))
    tk.Label(
        left_frame, text="Português", bg=WHITE, fg=MUTED, font=("Arial", 9)
    ).pack(anchor="w", padx=17)

    self.entrada_texto = scrolledtext.ScrolledText(
        left_frame,
        height=8,
        wrap="word",
        font=("Arial", 12),
        bg=PALE,
        fg=INK,
        insertbackground=TEAL,
        relief="flat",
        padx=13,
        pady=12,
        undo=True,
    )
    self.entrada_texto.pack(fill="both", expand=True, padx=17, pady=(8, 10))
    self.entrada_texto.bind("<KeyRelease>", self._atualizar_contador)

    count_row = tk.Frame(left_frame, bg=WHITE)
    count_row.pack(fill="x", padx=17, pady=(0, 14))
    self.contador_label = tk.Label(
        count_row, text="0 caracteres", bg=WHITE, fg=MUTED, font=("Arial", 8)
    )
    self.contador_label.pack(side="left")
    self.ollama_check = tk.Checkbutton(
      left_frame,
      text="Desambiguar sentidos com Ollama (opcional)",
      variable=self.ollama_var,
      state="disabled",
      bg=WHITE,
      fg=TEAL,
      activebackground=WHITE,
      selectcolor=PALE,
      font=("Arial", 9),
      anchor="w",
    )
    self.ollama_check.pack(fill="x", padx=14, pady=(0, 3))
    self.ollama_status_label = tk.Label(
      left_frame,
      text="Verificando Ollama...",
      bg=WHITE,
      fg=MUTED,
      font=("Arial", 8),
      anchor="w",
    )
    self.ollama_status_label.pack(fill="x", padx=17, pady=(0, 10))

    # interpretação
    right_frame = tk.Frame(panels_frame, bg=TEAL)
    right_frame.pack(side="left", fill="both", expand=True)

    interp_card = tk.Frame(right_frame, bg=WHITE)
    interp_card.pack(fill="both", expand=True, pady=(0, 10))
    tk.Label(
        interp_card,
        text="INTERPRETAÇÃO",
        bg=WHITE,
        fg=TEAL,
        font=("Arial", 10, "bold"),
    ).pack(anchor="w", padx=16, pady=(14, 8))

    self.translation_label = tk.Label(
        interp_card,
        text="A tradução ou soletração aparecerá aqui.",
        bg=PALE,
        fg=INK,
        font=("Arial", 12),
        justify="left",
        anchor="nw",
        wraplength=390,
        padx=13,
        pady=12,
    )
    self.translation_label.pack(fill="both", expand=True, padx=16, pady=(0, 14))

    sign_card = tk.Frame(right_frame, bg=WHITE)
    sign_card.pack(fill="both", expand=True)
    tk.Label(
        sign_card,
        text="SINAL OU LETRA",
        bg=WHITE,
        fg=TEAL,
        font=("Arial", 10, "bold"),
    ).pack(anchor="w", padx=16, pady=(13, 6))

    sign_area = tk.Frame(sign_card, bg=PALE)
    sign_area.pack(fill="both", expand=True, padx=16, pady=(0, 13))

    self.sign_title_label = tk.Label(
        sign_area,
        text="As imagens aparecerão aqui",
        bg=PALE,
        fg=TEAL,
        font=("Arial", 10, "bold"),
    )
    self.sign_title_label.pack(pady=(8, 2))

    self.imagem_label = tk.Label(
        sign_area, text=".", bg=PALE, fg=TEAL, font=("Arial", 32)
    )
    self.imagem_label.pack(fill="both", expand=True, padx=10, pady=(2, 4))

    self.video_label = tk.Label(
      sign_area,
      text="Vídeo do sinal aparecerá aqui",
      bg="#172326",
      fg=WHITE,
      font=("Arial", 9),
      height=8,
    )
    self.video_label.pack(fill="x", padx=10, pady=(0, 9))

    self.status_var = tk.StringVar(
        value="."
    )
    tk.Label(
        main_frame,
        textvariable=self.status_var,
        bg=TEAL,
        fg="#dce9ea",
        font=("Arial", 9),
    ).pack(anchor="w", pady=(10, 0))

    # footer
    footer_frame = tk.Frame(self.root, bg=WHITE, height=78)
    footer_frame.pack(fill="x", side="bottom")
    footer_frame.pack_propagate(False)

    footer_text = tk.Frame(footer_frame, bg=WHITE)
    footer_text.pack(side="left", padx=24, pady=14)

    buttons_frame = tk.Frame(footer_frame, bg=WHITE)
    buttons_frame.pack(side="right", padx=24, pady=17)

    limpar_button = tk.Button(
        buttons_frame,
        text="Limpar",
        command=self.limpar_tudo,
        bg="#e7eff0",
        fg=TEAL,
        activebackground="#d6e4e5",
        relief="flat",
        cursor="hand2",
        font=("Arial", 10, "bold"),
        padx=20,
        pady=10,
    )
    limpar_button.pack(side="left", padx=(0, 9))

    self.interpretar_button = tk.Button(
        buttons_frame,
        text="Interpretar",
        command=self.exibir_interpretacao,
        bg=TEAL,
        fg=WHITE,
        activebackground=TEAL_DARK,
        activeforeground=WHITE,
        relief="flat",
        cursor="hand2",
        font=("Arial", 10, "bold"),
        padx=22,
        pady=10,
    )
    self.interpretar_button.pack(side="left")

  def _atualizar_contador(self, _event=None):
    conteudo = self.entrada_texto.get("1.0", "end-1c")
    self.contador_label.config(text=f"{len(conteudo)} caracteres")

  def _cancelar_execucao(self):
    if self.after_id is not None:
      self.root.after_cancel(self.after_id)
      self.after_id = None

  def _verificar_ollama(self):
    def verificar():
      modelo = modelo_ollama_disponivel()
      self.root.after(0, lambda: self._definir_modelo_ollama(modelo))

    threading.Thread(target=verificar, daemon=True).start()

  def _definir_modelo_ollama(self, modelo):
    self.ollama_model = modelo
    if modelo:
      self.ollama_check.config(state="normal")
      self.ollama_status_label.config(text=f"Modelo local: {modelo}")
    else:
      self.ollama_check.config(state="disabled")
      self.ollama_status_label.config(
          text="Ollama ou modelo local indisponível; busca padrão ativa."
      )

  def _parar_video(self):
    if self.video_after_id is not None:
      self.root.after_cancel(self.video_after_id)
      self.video_after_id = None
    processo = self.video_process
    self.video_process = None
    self.video_queue = None
    self.video_done = None
    if processo is not None and processo.poll() is None:
      processo.terminate()
      try:
        processo.wait(timeout=1)
      except subprocess.TimeoutExpired:
        processo.kill()
        processo.wait()
    self.video_label.config(
        image="", text="Vídeo do sinal aparecerá aqui", fg=WHITE
    )
    self.video_label.image = None

  def _iniciar_video(self, video_path):
    self._parar_video()
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
      self.video_label.config(text="Instale ffmpeg para reproduzir vídeos.")
      return

    try:
      processo = subprocess.Popen(
          [
              ffmpeg, "-nostdin", "-loglevel", "error", "-i", str(video_path),
              "-an", "-vf",
              "scale=480:270:force_original_aspect_ratio=decrease,"
              "pad=480:270:(ow-iw)/2:(oh-ih)/2",
              "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
          ],
          stdout=subprocess.PIPE,
          stderr=subprocess.DEVNULL,
          bufsize=0,
      )
    except OSError:
      self.video_label.config(text="Não foi possível iniciar o vídeo.")
      return

    fila = queue.Queue(maxsize=2)
    concluido = threading.Event()
    self.video_process = processo
    self.video_queue = fila
    self.video_done = concluido
    self.video_label.config(text="", image="")

    def decodificar():
      tamanho_quadro = 480 * 270 * 3
      try:
        while True:
          partes = bytearray()
          while len(partes) < tamanho_quadro:
            trecho = processo.stdout.read(tamanho_quadro - len(partes))
            if not trecho:
              break
            partes.extend(trecho)
          if len(partes) != tamanho_quadro:
            break
          quadro = bytes(partes)
          try:
            fila.put(quadro, timeout=0.1)
          except queue.Full:
            continue
      finally:
        concluido.set()

    threading.Thread(target=decodificar, daemon=True).start()
    self._atualizar_video()

  def _atualizar_video(self):
    if self.video_queue is None:
      return
    try:
      quadro = self.video_queue.get_nowait()
    except queue.Empty:
      quadro = None

    if quadro is not None:
      imagem = Image.frombytes("RGB", (480, 270), quadro)
      imagem.thumbnail((420, 180), Image.Resampling.LANCZOS)
      imagem_tk = PIL.ImageTk.PhotoImage(imagem)
      self.video_label.config(image=imagem_tk, text="")
      self.video_label.image = imagem_tk

    if (
      self.video_done is not None
      and self.video_done.is_set()
      and self.video_queue.empty()
    ):
      processo = self.video_process
      if processo is not None:
        processo.wait()
      self.video_label.config(
          image="", text="Vídeo concluído", fg=WHITE
      )
      self.video_label.image = None
      self.video_process = None
      self.video_queue = None
      self.video_done = None
      return
    self.video_after_id = self.root.after(33, self._atualizar_video)

  def _fechar(self):
    self._cancelar_execucao()
    self._parar_video()
    self.root.destroy()

  def _carregar_imagem(self, image_path):
    img = PIL.Image.open(image_path).convert("RGB")
    img.thumbnail((300, 210), PIL.Image.LANCZOS)
    imgtk = PIL.ImageTk.PhotoImage(image=img)
    self.imagem_label.config(image=imgtk, text="")
    self.imagem_label.image = imgtk

  def _limpar_imagem(self):
    self.imagem_label.config(image="", text=".", fg=TEAL, font=("Arial", 32))
    self.imagem_label.image = None

  def _executar_fila(self, fila):
    self._cancelar_execucao()
    total = len(fila)

    if total == 0:
      self.sign_title_label.config(text="Nenhuma palavra válida encontrada")
      self.translation_label.config(
          text="Não foi possível extrair palavras do texto digitado."
      )
      self._limpar_imagem()
      self._parar_video()
      self.status_var.set("Nenhuma palavra para exibir.")
      return

    def passo(indice):
      if indice >= total:
        self.status_var.set(f"Reprodução concluída ({total} passo(s)).")
        self.after_id = None
        return

      item = fila[indice]
      self.status_var.set(f"Exibindo passo {indice + 1} de {total}...")
      self.sign_title_label.config(text=item["titulo"])
      self.translation_label.config(text=item["texto"])

      if item["imagem_path"] is not None:
        try:
          self._carregar_imagem(item["imagem_path"])
        except Exception:
          self.imagem_label.config(
              image="",
              text="Erro ao abrir imagem",
              font=("Arial", 10, "bold"),
          )
          self.imagem_label.image = None
      elif item["arquivo_esperado"]:
        self.imagem_label.config(
            image="",
            text=f"Imagem não encontrada:\n{item['arquivo_esperado']}",
            font=("Arial", 9, "bold"),
        )
        self.imagem_label.image = None
      else:
        self._limpar_imagem()

      video_path = item.get("video_path")
      if video_path is not None:
        self._iniciar_video(video_path)
      else:
        self._parar_video()
        if item.get("video_esperado"):
          self.video_label.config(
              text=f"Vídeo não encontrado:\n{item['video_esperado']}"
          )

      intervalo = max(item["delay"], 6000 if video_path is not None else 0)

      def proximo_passo():
        if self.video_process is not None and self.video_process.poll() is None:
          self.after_id = self.root.after(100, proximo_passo)
        else:
          passo(indice + 1)

      self.after_id = self.root.after(intervalo, proximo_passo)

    passo(0)

  def exibir_interpretacao(self):
    texto = self.entrada_texto.get("1.0", "end-1c").strip()
    if not texto:
      messagebox.showinfo("Vernus", "Digite uma frase antes de interpretar.")
      return
    if self.dicionario is None or self.dicionario.empty:
      messagebox.showerror("Vernus", "O dicionário não foi carregado.")
      return

    self.request_id += 1
    request_id = self.request_id
    self._cancelar_execucao()
    self._parar_video()
    if self.ollama_var.get() and self.ollama_model:
      self.interpretar_button.config(state="disabled")
      self.status_var.set("Comparando sentidos com o modelo local...")

      def processar():
        try:
          seletor = lambda token, candidatos, contexto: (
              selecionar_sentido_ollama(
                  token, candidatos, contexto, self.ollama_model
              )
          )
          fila = montar_fila_exibicao(texto, self.dicionario, seletor)
          self.root.after(
              0,
              lambda: self._concluir_interpretacao(
                  fila, request_id=request_id
              ),
            )
        except Exception as erro:
          self.root.after(
              0,
              lambda erro=erro: self._concluir_interpretacao(
                  [], erro, request_id
              ),
          )

      threading.Thread(target=processar, daemon=True).start()
      return

    fila = montar_fila_exibicao(texto, self.dicionario)
    self._executar_fila(fila)

  def _concluir_interpretacao(self, fila, erro=None, request_id=None):
    if request_id is not None and request_id != self.request_id:
      return
    self.interpretar_button.config(state="normal")
    if erro is not None:
      self.status_var.set("Falha na comparação; usando busca padrão.")
      messagebox.showwarning("Ollama", str(erro))
    self._executar_fila(fila)

  def limpar_tudo(self):
    self.request_id += 1
    self.interpretar_button.config(state="normal")
    self._cancelar_execucao()
    self._parar_video()
    self.entrada_texto.delete("1.0", "end")
    self.sign_title_label.config(text="As imagens aparecerão aqui")
    self.translation_label.config(text="A tradução ou soletração aparecerá aqui.")
    self._limpar_imagem()
    self.status_var.set("Texto limpo. Pronto para uma nova consulta.")
    self._atualizar_contador()

  def mostrar_sobre(self):
    messagebox.showinfo(
        "Sobre o Vernus",
        "sobre :D",
    )