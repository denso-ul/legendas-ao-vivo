# Subtítulos en Vivo (Legendas ao Vivo)

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

Subtítulos traducidos en tiempo real sobre la pantalla, para **cualquier sonido que suene en tu PC**: YouTube, otros sitios, reproductores y llamadas, incluso cuando el video no tiene subtítulos.

![Estilos de subtítulo](imagens/estilos.png)

## Qué hace

- Entiende 20 idiomas y traduce a español, inglés, portugués y otros.
- Menús en español, inglés y portugués.
- **Un color para cada voz**.
- La voz se reconoce **en tu PC**: el audio no se envía a ningún lugar.
- Subtítulo totalmente personalizable: estilo, lugar, tamaño, letra, fondo, borde, contorno y colores.
- Traductor gratuito y sin internet incluido. Opcionales, con tu propia clave: DeepL, Google, Claude, ChatGPT, Gemini, Groq, OpenRouter y LibreTranslate. Ollama funciona sin clave.

## Qué necesita

- Windows 10 u 11 (64 bits)
- Tarjeta gráfica NVIDIA; probado en una RTX 3070 de 8 GB (sin ella funciona con el procesador, pero demasiado lento para tiempo real)
- Unos 10 GB libres en el disco

## Instalar

1. Descarga **LegendasAoVivo.exe** de [Releases](../../releases/latest).
2. Ábrelo. La primera vez pide descargar los modelos de IA (3 GB, o 4,3 GB con tarjeta NVIDIA).
3. Reproduce un video.

Windows puede avisar que el programa es desconocido, porque el archivo no tiene firma digital de pago. Todo el código está aquí para revisarlo.

## Usar

| Para | Haz esto |
|---|---|
| Mover el subtítulo | arrástralo |
| Cambiar el ancho | estira los lados |
| Cambiar el tamaño de la letra | gira la rueda del ratón sobre él |
| Abrir la aplicación | haz clic en el ícono cerca del reloj |
| Ver las opciones | clic derecho en el ícono |
| Mostrar u ocultar | `Ctrl+Alt+L` |
| Pausar | `Ctrl+Alt+P` |
| Cambiar el idioma del subtítulo | `Ctrl+Alt+T` |
| Letra más grande o más pequeña | `Ctrl+Alt+↑` / `Ctrl+Alt+↓` |

Minimizar o cerrar la ventana envía la aplicación a la bandeja. Para terminar, usa **Salir**.

![Configuración](imagens/configuracoes.es.png)

## Límites

- La frase final suele aparecer de 1 a 3 segundos después; las frases largas tardan más.
- Los juegos pesados ocupan la tarjeta gráfica y pueden detener los subtítulos.
- Con música o varias personas hablando a la vez, el texto y los colores fallan más.
- Algunos juegos en pantalla completa exclusiva ocultan el subtítulo; usa "ventana sin bordes".

## Privacidad

Con el traductor gratuito, nada sale de tu PC. Si eliges un servicio en línea, el **texto** de lo que se dice se le envía y puede cobrarte. Las claves quedan cifradas por Windows.

## Modelos

Cada uno con su propia licencia: [Whisper large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo), [NLLB-200](https://huggingface.co/OpenNMT/nllb-200-distilled-1.3B-ct2-int8) (**solo uso no comercial**), [WeSpeaker](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models).

## Generar el .exe desde el código

```
uv venv --python 3.12 .venv
uv pip install --python .venv -r requirements.txt pyinstaller
.venv\Scripts\python app.py
.venv\Scripts\pyinstaller LegendasAoVivo.spec
```
