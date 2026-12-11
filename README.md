# Legendas ao Vivo

Legendas traduzidas em tempo real por cima da tela, para **qualquer som que toque no seu PC**: YouTube, outros sites, players e chamadas, mesmo quando o vídeo não tem legenda.

![Estilos de legenda](imagens/estilos.png)

## O que faz

- Entende 20 idiomas e traduz para o português ou outro idioma à sua escolha.
- Dá **uma cor para cada voz**.
- A fala é reconhecida **no seu PC**: o áudio não é enviado para lugar nenhum.
- Legenda toda personalizável: estilo, lugar, tamanho, letra, fundo, borda, contorno e cores.
- Tradutor gratuito e sem internet já incluído. Opcionais, com a sua própria chave: DeepL, Google, Claude, ChatGPT, Gemini, Groq, OpenRouter e LibreTranslate. Ollama funciona sem chave.

## O que precisa

- Windows 10 ou 11 (64 bits)
- Placa de vídeo NVIDIA; testado em uma RTX 3070 de 8 GB (sem ela roda no processador, mas lento demais para tempo real)
- Uns 10 GB livres no disco

## Instalar

1. Baixe o `LegendasAoVivo-1.0.zip` na página de [Releases](../../releases) e extraia em uma pasta.
2. Abra o **Instalar.bat** e espere terminar (baixa uns 5 GB, uma vez só).
3. Abra o **Iniciar Legendas.bat** e coloque um vídeo para tocar.

## Usar

| O que fazer | Como |
|---|---|
| Mover a legenda | arraste |
| Mudar a largura | puxe as laterais |
| Mudar o tamanho da letra | gire a roda do mouse sobre a legenda |
| Abrir as configurações | dois cliques na legenda ou no ícone perto do relógio |
| Mostrar ou ocultar | `Ctrl+Alt+L` |
| Pausar | `Ctrl+Alt+P` |
| Letra maior ou menor | `Ctrl+Alt+↑` / `Ctrl+Alt+↓` |

![Configurações](imagens/configuracoes.png)

## Limites

- A frase final costuma sair de 1 a 3 segundos depois da fala; frases longas demoram mais.
- Jogos pesados ocupam a placa de vídeo e podem parar as legendas.
- Com música ou várias pessoas falando ao mesmo tempo, a transcrição e as cores erram mais.
- Alguns jogos em tela cheia exclusiva escondem a legenda; use "janela sem bordas".

## Privacidade

Com o tradutor gratuito, nada sai do seu PC. Se você escolher um serviço online, o **texto** das falas é enviado a ele e pode haver cobrança. As chaves ficam criptografadas pelo Windows.

## Modelos usados

Baixados na instalação, cada um com a própria licença: [Whisper large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo), [NLLB-200](https://huggingface.co/OpenNMT/nllb-200-distilled-1.3B-ct2-int8) (**somente uso não comercial**) e [WeSpeaker](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models).
