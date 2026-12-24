--------

instalar as bibliotecas dentro de um venv!
    bibliotecas: pandas, spacy, Pillow

comando de instalação do modelo spacy:
    python -m spacy download pt_core_news_sm

se houver problemas para instalar o spaCy, podes executar o programa sem ele. ele serve apenas para lematização.

-------

caso não existam, estejam vazias ou incompletas as pastas "imagens_libras" e "videos_libras":
    no terminal: python baixar.py

executar (ambiente virtual ainda ativo):
    python main.py

------------

configurar o ollama

o ollama é usado para tentar escolher o sentido correto de palavras com acepções diferentes. se ele não estiver instalado ou não houver modelo disponível, o vernus continuará usando a busca padrão.

----------

instalar o ollama:
    essa etapa varia conforme SO. deixarei o link do download.

download:
    https://ollama.com/download

confirmar a instalação:
    ollama --version

-------------

baixar modelo:
    pode ser escolhida qualquer opção do ollama, porém, é mais recomendado modelos menores e mais simples. abaixo está o comando de instalação de modelo e um exemplo de opção de pequeno modelo (llama3.2:3b)

    ollama pull llama3.2:3b

também podem ser usados outros modelos já disponíveis para execução local, conforme os recursos do computador

conferir modelos instalados:
    ollama list

--------------

escolher o modelo pelo vernus

por padrão, o programa utiliza o primeiro modelo exibido por `ollama list`.

para usar um modelo específico, defina a variável de ambiente antes de abrir o programa:
    
    export OLLAMA_MODEL=llama3.2:3b
    python main.py

se estiver usando outro modelo, substitua o nome:

    export OLLAMA_MODEL=nome-do-modelo


na interface, aguarde a mensagem "modelo local: nome-do-modelo". depois, marque "desambiguar sentidos com Ollama (opcional)" antes de interpretar a frase.

-----

no que o ollama resultará?

1- encontra várias variantes da palavra no CSV, como `ANDAR1` e `ANDAR2`.
2- recebe a frase, a palavra e os significados dessas variantes.
3- responde apenas com o número da opção correta.
4- seleciona o sentido correspondente.

se o ollama falhar ou o modelo não estiver disponível, a interface usa a primeira variante encontrada, como na versão sem ollama.

------

depois da primeira configuração, quando quiseres rodar:

    cd /path/folder-do-projeto
    source .venv/bin/activate
    python main.py

e caso incluas o ollama:

    ollama list
    export OLLAMA_MODEL=llama3.2:3b
    python main.py