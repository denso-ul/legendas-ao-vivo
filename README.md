# Legendas ao Vivo

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

Legendas traduzidas em tempo real por cima da tela, para **qualquer som que toque no seu PC**: YouTube, outros sites, players e chamadas, mesmo quando o vídeo não tem legenda.

![Estilos de legenda](imagens/estilos.png)

## O que faz

- Entende 20 idiomas e traduz para português, inglês, espanhol e outros.
- Menus em português, inglês e espanhol.
- Dá **uma cor para cada voz**.
- A fala é reconhecida **no seu PC**: o áudio não é enviado para lugar nenhum.
- Legenda toda personalizável: estilo, lugar, tamanho, letra, fundo, borda, contorno e cores.
- Tradutor gratuito e sem internet já incluído. Opcionais, com a sua própria chave: DeepL, Google, Claude, ChatGPT, Gemini, Groq, OpenRouter e LibreTranslate. Ollama funciona sem chave.

## O que precisa

- Windows 10 ou 11 (64 bits)
- Placa de vídeo NVIDIA; testado em uma RTX 3070 de 8 GB (sem ela roda no processador, mas lento demais para tempo real)
- Uns 10 GB livres no disco

## Instalar

1. Baixe o **LegendasAoVivo.exe** na página de [Releases](../../releases/latest).
2. Abra. Na primeira vez ele pede para baixar os modelos de IA (3 GB, ou 4,3 GB com placa NVIDIA).
3. Coloque um vídeo para tocar.

O Windows pode avisar que o programa é desconhecido, porque o arquivo não tem assinatura digital paga. O código está todo aqui para conferir.

## Usar

| O que fazer | Como |
|---|---|
| Mover a legenda | arraste |
| Mudar a largura | puxe as laterais |
| Mudar o tamanho da letra | gire a roda do mouse sobre a legenda |
| Abrir o app | clique no ícone perto do relógio |
| Ver as opções | clique com o botão direito no ícone |
| Mostrar ou ocultar | `Ctrl+Alt+L` |
| Pausar | `Ctrl+Alt+P` |
| Trocar o idioma da legenda | `Ctrl+Alt+T` |
| Letra maior ou menor | `Ctrl+Alt+↑` / `Ctrl+Alt+↓` |

Minimizar ou fechar a janela manda o app para a bandeja. Para encerrar, use **Sair**.

![Configurações](imagens/configuracoes.png)

## Limites

- A frase final costuma sair de 1 a 3 segundos depois da fala; frases longas demoram mais.
- Jogos pesados ocupam a placa de vídeo e podem parar as legendas.
- Com música ou várias pessoas falando ao mesmo tempo, a transcrição e as cores erram mais.
- Alguns jogos em tela cheia exclusiva escondem a legenda; use "janela sem bordas".

## Privacidade

Com o tradutor gratuito, nada sai do seu PC. Se você escolher um serviço online, o **texto** das falas é enviado a ele e pode haver cobrança. As chaves ficam criptografadas pelo Windows.

## Modelos usados

Cada um com a própria licença: [Whisper large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo), [NLLB-200](https://huggingface.co/OpenNMT/nllb-200-distilled-1.3B-ct2-int8) (**somente uso não comercial**), [WeSpeaker](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models).

## Gerar o .exe a partir do código

```
uv venv --python 3.12 .venv
uv pip install --python .venv -r requirements.txt pyinstaller
.venv\Scripts\python app.py
.venv\Scripts\pyinstaller LegendasAoVivo.spec
```
