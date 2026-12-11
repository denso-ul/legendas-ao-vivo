"""Interface language: English, Portuguese or Spanish. T("English text") returns it in the current language."""
import ctypes

INTERFACES = [("Português", "pt"), ("English", "en"), ("Español", "es")]
current = "en"


def windows_language():
    return {0x16: "pt", 0x0A: "es"}.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")


def set_language(code):
    global current
    current = code if code in ("pt", "en", "es") else windows_language()
    return current


def T(text):
    if current == "en" or text not in TEXTS:
        return text
    return TEXTS[text][0 if current == "pt" else 1]


# English: (Portuguese, Spanish)
TEXTS = {
    # subtitle and menu
    "Live Subtitles": ("Legendas ao Vivo", "Subtítulos en Vivo"),
    "Starting…": ("Iniciando…", "Iniciando…"),
    "Loading models…": ("Carregando modelos…", "Cargando modelos…"),
    "Listening…": ("Ouvindo…", "Escuchando…"),
    "Listening to PC audio (speech: {}, translation: {})":
        ("Ouvindo o áudio do PC (fala: {}, tradução: {})",
         "Escuchando el audio del PC (voz: {}, traducción: {})"),
    "Subtitles paused": ("Legendas pausadas", "Subtítulos en pausa"),
    "Translating to: {}": ("Traduzindo para: {}", "Traduciendo a: {}"),
    "Audio": ("Áudio", "Audio"),
    "Graphics card overloaded (is a game open?). Subtitles are stalled.":
        ("Placa de vídeo sobrecarregada (jogo aberto?). As legendas estão paradas.",
         "Tarjeta gráfica sobrecargada (¿hay un juego abierto?). Los subtítulos están detenidos."),
    "Voice {}: ": ("Voz {}: ", "Voz {}: "),
    "This is a sample subtitle.": ("Esta é uma legenda de exemplo.", "Este es un subtítulo de ejemplo."),
    "And this is someone else speaking.": ("E esta é a fala de outra pessoa.", "Y esta es la voz de otra persona."),
    "Pause subtitles": ("Pausar legendas", "Pausar subtítulos"),
    "Style": ("Estilo", "Estilo"),
    "Position on screen": ("Lugar na tela", "Lugar en la pantalla"),
    "Top": ("Em cima", "Arriba"),
    "Middle": ("No meio", "En el medio"),
    "Bottom": ("Embaixo", "Abajo"),
    "top": ("cima", "arriba"),
    "middle": ("meio", "medio"),
    "bottom": ("baixo", "abajo"),
    "left": ("esquerda", "izquierda"),
    "center": ("centro", "centro"),
    "right": ("direita", "derecha"),
    "Text size": ("Tamanho da letra", "Tamaño de la letra"),
    "Small": ("Pequena", "Pequeña"),
    "Medium": ("Média", "Mediana"),
    "Large": ("Grande", "Grande"),
    "Huge": ("Enorme", "Enorme"),
    "Video language": ("Idioma do vídeo", "Idioma del video"),
    "Translate to": ("Traduzir para", "Traducir a"),
    "Detect automatically": ("Detectar automaticamente", "Detectar automáticamente"),
    "Forget voices (new video)": ("Esquecer as vozes (vídeo novo)", "Olvidar las voces (video nuevo)"),
    "Quit": ("Sair", "Salir"),
    "Open the app": ("Abrir o app", "Abrir la aplicación"),
    "Show subtitles": ("Mostrar legendas", "Mostrar subtítulos"),
    "Minimize to tray": ("Minimizar para a bandeja", "Minimizar a la bandeja"),
    "Start in the tray": ("Abrir direto na bandeja", "Abrir directamente en la bandeja"),
    "The app is still running here. Right-click for options.":
        ("O app continua aqui. Clique com o botão direito para ver as opções.",
         "La aplicación sigue aquí. Haz clic derecho para ver las opciones."),
    # first run
    "The AI models that understand and translate speech need to be downloaded ({} GB). "
    "This happens only once; afterwards the app works offline.":
        ("Falta baixar os modelos de IA que entendem e traduzem a fala ({} GB). É só na "
         "primeira vez, e depois o app funciona sem internet.",
         "Falta descargar los modelos de IA que entienden y traducen la voz ({} GB). Es solo "
         "la primera vez; después la aplicación funciona sin internet."),
    "Download": ("Baixar", "Descargar"),
    "Cancel": ("Cancelar", "Cancelar"),
    "Try again": ("Tentar de novo", "Intentar de nuevo"),
    "Downloading… {} of {} GB": ("Baixando… {} de {} GB", "Descargando… {} de {} GB"),
    "Preparing the graphics card libraries…":
        ("Preparando as bibliotecas da placa de vídeo…",
         "Preparando las bibliotecas de la tarjeta gráfica…"),
    "Connection failed. Trying again in {} s…":
        ("A conexão falhou. Tentando de novo em {} s…",
         "La conexión falló. Nuevo intento en {} s…"),
    "Not enough disk space: {} GB free needed.":
        ("Não há espaço no disco: são necessários {} GB livres.",
         "No hay espacio en el disco: se necesitan {} GB libres."),
    "Couldn't download. Check your internet and try again; what was already downloaded is kept.":
        ("Não foi possível baixar. Confira a internet e tente de novo; o que já veio não se perde.",
         "No se pudo descargar. Revisa tu internet e inténtalo de nuevo; lo ya descargado no se pierde."),
    # languages
    "Portuguese": ("Português", "Portugués"),
    "English": ("Inglês", "Inglés"),
    "Spanish": ("Espanhol", "Español"),
    "French": ("Francês", "Francés"),
    "German": ("Alemão", "Alemán"),
    "Italian": ("Italiano", "Italiano"),
    "Japanese": ("Japonês", "Japonés"),
    "Korean": ("Coreano", "Coreano"),
    "Chinese": ("Chinês", "Chino"),
    "Russian": ("Russo", "Ruso"),
    "Arabic": ("Árabe", "Árabe"),
    "Hindi": ("Hindi", "Hindi"),
    "Turkish": ("Turco", "Turco"),
    "Polish": ("Polonês", "Polaco"),
    "Dutch": ("Holandês", "Neerlandés"),
    "Ukrainian": ("Ucraniano", "Ucraniano"),
    "Swedish": ("Sueco", "Sueco"),
    "Indonesian": ("Indonésio", "Indonesio"),
    "Vietnamese": ("Vietnamita", "Vietnamita"),
    "Thai": ("Tailandês", "Tailandés"),
    # window: general
    "Subtitle": ("Legenda", "Subtítulo"),
    "More options": ("Mais ajustes", "Más ajustes"),
    "Voices": ("Vozes", "Voces"),
    "Languages": ("Idiomas", "Idiomas"),
    "Translator": ("Tradutor", "Traductor"),
    "Audio and more": ("Áudio e mais", "Audio y más"),
    "Restore defaults": ("Restaurar padrões", "Restaurar valores"),
    # Subtitle tab
    "Feel free to experiment: the sample subtitle on screen changes instantly.":
        ("Mexa à vontade: a legenda de exemplo na tela muda na hora.",
         "Prueba con libertad: el subtítulo de ejemplo en la pantalla cambia al instante."),
    "Classic": ("Clássico", "Clásico"),
    "Cinema": ("Cinema", "Cine"),
    "YouTube": ("YouTube", "YouTube"),
    "Subtle": ("Discreto", "Discreto"),
    "Light": ("Claro", "Claro"),
    "Neon": ("Neon", "Neón"),
    "Save current look as a style…":
        ("Guardar o visual atual como estilo…",
         "Guardar el aspecto actual como estilo…"),
    "Delete a style…": ("Apagar um estilo…", "Borrar un estilo…"),
    "Save style": ("Guardar estilo", "Guardar estilo"),
    "Style name:": ("Nome do estilo:", "Nombre del estilo:"),
    "Delete style": ("Apagar estilo", "Borrar estilo"),
    "Which style to delete?": ("Qual estilo apagar?", "¿Qué estilo borrar?"),
    "Subtitle width": ("Largura da legenda", "Ancho del subtítulo"),
    "% of screen": ("% da tela", "% pantalla"),
    "Background": ("Fundo", "Fondo"),
    "Full box": ("Caixa inteira", "Caja completa"),
    "Behind text only": ("Só atrás do texto", "Solo detrás del texto"),
    "No background": ("Sem fundo", "Sin fondo"),
    "Background color": ("Cor do fundo", "Color del fondo"),
    "Background opacity": ("Opacidade do fundo", "Opacidad del fondo"),
    "Text color": ("Cor da letra", "Color de la letra"),
    "Right on the subtitle: drag to move, pull the sides to widen, scroll the mouse wheel "
    "to change the text size, and double-click to open this window.":
        ("Direto na legenda: arraste para mover, puxe as laterais para alargar, gire a roda do "
         "mouse para mudar a letra e dê dois cliques para abrir esta janela.",
         "En el propio subtítulo: arrastra para mover, estira los lados para ensanchar, gira "
         "la rueda del ratón para cambiar la letra y haz doble clic para abrir esta ventana."),
    # More options tab
    "Text": ("Letra", "Letra"),
    "Font": ("Tipo de letra", "Tipo de letra"),
    "Bold": ("Negrito", "Negrita"),
    "Italic": ("Itálico", "Cursiva"),
    "ALL CAPS": ("TUDO EM MAIÚSCULAS", "TODO EN MAYÚSCULAS"),
    "Align": ("Alinhar", "Alinear"),
    "Left": ("À esquerda", "A la izquierda"),
    "Center": ("Ao centro", "Al centro"),
    "Right": ("À direita", "A la derecha"),
    "Line spacing": ("Espaço entre linhas", "Espacio entre líneas"),
    "Shadow": ("Sombra", "Sombra"),
    "Outline": ("Contorno", "Contorno"),
    "Outline color": ("Cor do contorno", "Color del contorno"),
    "Rounded corners": ("Cantos arredondados", "Esquinas redondeadas"),
    "Padding around text": ("Espaço em volta do texto", "Espacio alrededor del texto"),
    "Border": ("Borda", "Borde"),
    "Border color": ("Cor da borda", "Color del borde"),
    "Screen": ("Tela", "Pantalla"),
    "Monitor": ("Monitor", "Monitor"),
    "Main monitor": ("Monitor principal", "Monitor principal"),
    "Distance from screen edge": ("Distância da borda da tela", "Distancia del borde"),
    "Previous lines shown": ("Frases anteriores na tela", "Frases anteriores visibles"),
    "Hide after": ("Sumir após", "Ocultar tras"),
    " s of silence": (" s sem fala", " s sin voz"),
    "Lock (mouse can't move or resize it)":
        ("Travar (o mouse não move nem muda o tamanho)",
         "Bloquear (el ratón no lo mueve ni cambia el tamaño)"),
    "Let clicks pass through the subtitle":
        ("Deixar o clique atravessar a legenda",
         "Dejar que el clic atraviese el subtítulo"),
    # Voices tab
    "One color per voice": ("Uma cor para cada voz", "Un color para cada voz"),
    "Voice separation": ("Separar vozes", "Separar voces"),
    "Maximum voices": ("Máximo de vozes", "Máximo de voces"),
    " voices": (" vozes", " voces"),
    "Voice {} color": ("Cor da voz {}", "Color de la voz {}"),
    "If different voices get the same color, raise “Voice separation”; if one person "
    "keeps changing color, lower it.":
        ("Se vozes diferentes saem com a mesma cor, aumente “Separar vozes”; se a mesma pessoa "
         "muda de cor, diminua.",
         "Si voces distintas salen con el mismo color, sube “Separar voces”; si la misma "
         "persona cambia de color, bájalo."),
    # Languages tab
    "App language": ("Idioma do app", "Idioma de la aplicación"),
    "Speech already in the subtitle language gets no subtitle. If you know the video's language, "
    "choosing it avoids detection errors.":
        ("Fala que já está no idioma da legenda não é legendada. Se você sabe o idioma do vídeo, "
         "escolhê-lo evita erros de detecção.",
         "La voz que ya está en el idioma del subtítulo no se subtitula. Si sabes el idioma del video, "
         "elegirlo evita errores de detección."),
    "Keep names of games, movies, people etc. untranslated":
        ("Não traduzir nomes de jogos, filmes, pessoas etc.", "No traducir nombres de juegos, películas, personas, etc."),
    "Names and terms in the video": ("Nomes e termos do vídeo", "Nombres y términos del video"),
    "E.g.: Minecraft, Elon Musk, Roblox Studio":
        ("Ex.: Minecraft, Elon Musk, Roblox Studio",
         "Ej.: Minecraft, Elon Musk, Roblox Studio"),
    "Translation fixes": ("Correções da tradução", "Correcciones de la traducción"),
    "One per line:  wrong = right": ("Uma por linha:  errado = certo", "Una por línea:  incorrecto = correcto"),
    "Fixes apply only to the language chosen in “Translate to”.":
        ("As correções valem só para o idioma escolhido em “Traduzir para”.",
         "Las correcciones valen solo para el idioma elegido en “Traducir a”."),
    # Translator tab
    "Translate with": ("Traduzir com", "Traducir con"),
    "Free, on your PC (offline)": ("Gratuito, no seu PC (sem internet)", "Gratis, en tu PC (sin internet)"),
    "Google Translate (Cloud)": ("Google Tradutor (Cloud)", "Traductor de Google (Cloud)"),
    "OpenRouter (many models)": ("OpenRouter (vários modelos)", "OpenRouter (varios modelos)"),
    "Ollama (AI on your PC)": ("Ollama (IA no seu PC)", "Ollama (IA en tu PC)"),
    "Other OpenAI-compatible": ("Outro compatível com OpenAI", "Otro compatible con OpenAI"),
    "Works offline at no cost, and nothing leaves your PC. Online services usually handle "
    "slang and idioms better.":
        ("Funciona sem internet e sem custo, e nada sai do seu PC. Os serviços online costumam "
         "traduzir melhor gírias e expressões.",
         "Funciona sin internet y sin costo, y nada sale de tu PC. Los servicios en línea "
         "suelen traducir mejor la jerga y las expresiones."),
    "Address": ("Endereço", "Dirección"),
    "API key": ("Chave da API", "Clave de API"),
    " (optional)": (" (opcional)", " (opcional)"),
    "Save key": ("Salvar chave", "Guardar clave"),
    "Delete key": ("Apagar chave", "Borrar clave"),
    "Model": ("Modelo", "Modelo"),
    "search and pick a model": ("busque e escolha um modelo", "busca y elige un modelo"),
    "Find available models": ("Buscar modelos disponíveis", "Buscar modelos disponibles"),
    "Test (free)": ("Testar (sem custo)", "Probar (sin costo)"),
    "Ollama runs on your PC: nothing leaves it and there is no usage cost.":
        ("O Ollama roda no seu PC: nada sai dele e não há custo por uso.",
         "Ollama funciona en tu PC: nada sale de él y no hay costo por uso."),
    " Create the key at {}.": (" A chave é criada em {}.", " La clave se crea en {}."),
    "The text of what is said (never the audio) is sent to this service, which may charge for use.":
        ("O texto das falas (nunca o áudio) é enviado a este serviço, que pode cobrar pelo uso.",
         "El texto de lo que se dice (nunca el audio) se envía a este servicio, que puede cobrar por el uso."),
    " The key is stored encrypted on this PC. If the service fails, the free translator takes over.":
        (" A chave fica criptografada neste PC. Se o serviço falhar, o tradutor gratuito continua.",
         " La clave queda cifrada en este PC. Si el servicio falla, sigue el traductor gratuito."),
    "No key needed. The program must be running on this PC.":
        ("Não precisa de chave. O programa precisa estar aberto neste PC.",
         "No necesita clave. El programa debe estar abierto en este PC."),
    "A key is saved.": ("Há uma chave salva.", "Hay una clave guardada."),
    "No key saved.": ("Nenhuma chave salva.", "No hay ninguna clave guardada."),
    "paste here to replace": ("cole aqui para trocar", "pega aquí para cambiarla"),
    "paste your key here": ("cole aqui a sua chave", "pega aquí tu clave"),
    "Paste the key first.": ("Cole a chave primeiro.", "Primero pega la clave."),
    "Connecting…": ("Conectando…", "Conectando…"),
    "{} models found. Open the list and pick one.":
        ("{} modelos encontrados. Abra a lista e escolha um.",
         "{} modelos encontrados. Abre la lista y elige uno."),
    "Key accepted. Your balance is only checked on the first translation.":
        ("Chave aceita. O saldo só é conferido na primeira tradução.",
         "Clave aceptada. El saldo solo se verifica en la primera traducción."),
    "Key accepted. Used {} of {} characters.":
        ("Chave aceita. Usados {} de {} caracteres.",
         "Clave aceptada. Usados {} de {} caracteres."),
    "Key accepted.": ("Chave aceita.", "Clave aceptada."),
    "Connected.": ("Conectado.", "Conectado."),
    "Connected. Now pick a model.": ("Conectado. Agora escolha um modelo.", "Conectado. Ahora elige un modelo."),
    " Using the free translator.": (" Usando o tradutor gratuito.", " Usando el traductor gratuito."),
    # failures
    "The address must start with https:// (or be on this PC).":
        ("O endereço precisa começar com https:// (ou ser deste PC).",
         "La dirección debe empezar con https:// (o ser de este PC)."),
    "key rejected or not allowed.": ("chave recusada ou sem permissão.", "clave rechazada o sin permiso."),
    "key rejected.": ("chave recusada.", "clave rechazada."),
    "the key isn't allowed to use this model.":
        ("a chave não tem permissão para usar o modelo.",
         "la clave no tiene permiso para usar el modelo."),
    "balance or quota exhausted.": ("saldo ou cota esgotada.", "saldo o cuota agotados."),
    "no credits in the account.": ("sem créditos na conta.", "sin créditos en la cuenta."),
    "usage limit reached.": ("limite de uso atingido.", "límite de uso alcanzado."),
    "model or address not found.": ("modelo ou endereço não encontrado.", "modelo o dirección no encontrados."),
    "error {}.": ("erro {}.", "error {}."),
    "no response from the service.": ("sem resposta do serviço.", "sin respuesta del servicio."),
    "no response from the internet.": ("sem resposta da internet.", "sin respuesta de internet."),
    "unexpected response from the service.":
        ("resposta inesperada do serviço.",
         "respuesta inesperada del servicio."),
    "the key is missing.": ("falta a chave.", "falta la clave."),
    "the key is missing. Paste it in Settings > Translator.":
        ("falta a chave. Cole em Configurações > Tradutor.",
         "falta la clave. Pégala en Configuración > Traductor."),
    "pick a model in Settings > Translator.":
        ("escolha um modelo em Configurações > Tradutor.",
         "elige un modelo en Configuración > Traductor."),
    # Audio and more tab
    "Priority": ("Prioridade", "Prioridad"),
    "Faster": ("Mais rápido", "Más rápido"),
    "Balanced": ("Equilibrado", "Equilibrado"),
    "More accurate": ("Mais preciso", "Más preciso"),
    "Silence that ends a sentence": ("Silêncio que fecha a frase", "Silencio que cierra la frase"),
    "Show a preview while the person speaks":
        ("Mostrar a prévia enquanto a pessoa fala",
         "Mostrar un avance mientras la persona habla"),
    "Listen to": ("Ouvir o som de", "Escuchar el sonido de"),
    "Windows default output": ("Saída padrão do Windows", "Salida predeterminada de Windows"),
    "Recognize speech using*": ("Reconhecer fala usando*", "Reconocer la voz usando*"),
    "Automatic (graphics card)": ("Automático (placa de vídeo)", "Automático (tarjeta gráfica)"),
    "Processor (much slower)": ("Processador (bem mais lento)", "Procesador (mucho más lento)"),
    "Free translator using*": ("Tradutor gratuito usando*", "Traductor gratuito usando*"),
    "Automatic": ("Automático", "Automático"),
    "Graphics card": ("Placa de vídeo", "Tarjeta gráfica"),
    "Processor (spares the graphics card)": ("Processador (poupa a placa)", "Procesador (libera la tarjeta)"),
    "Keyboard shortcuts": ("Atalhos de teclado", "Atajos de teclado"),
    "Ctrl+Alt+L show or hide · Ctrl+Alt+P pause · Ctrl+Alt+T switch subtitle language "
    "(Portuguese, English, Spanish) · Ctrl+Alt+↑ or ↓ text size":
        ("Ctrl+Alt+L mostra ou oculta · Ctrl+Alt+P pausa · Ctrl+Alt+T troca o idioma da "
         "legenda (português, inglês, espanhol) · Ctrl+Alt+↑ ou ↓ muda o tamanho da letra",
         "Ctrl+Alt+L muestra u oculta · Ctrl+Alt+P pausa · Ctrl+Alt+T cambia el idioma del "
         "subtítulo (portugués, inglés, español) · Ctrl+Alt+↑ o ↓ cambia el tamaño de la letra"),
    "Save translations as text": ("Salvar as traduções em texto", "Guardar las traducciones en texto"),
    "Open saved translations folder": ("Abrir pasta das traduções salvas", "Abrir la carpeta de traducciones"),
    "* Takes effect the next time the app opens.":
        ("* Vale a partir da próxima vez que o app abrir.",
         "* Se aplica la próxima vez que se abra la aplicación."),
}
