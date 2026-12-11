"""Idioma da interface: português, inglês ou espanhol. T("texto em português") devolve no idioma atual."""
import ctypes

INTERFACES = [("Português", "pt"), ("English", "en"), ("Español", "es")]
atual = "pt"


def do_windows():
    return {0x16: "pt", 0x0A: "es"}.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")


def definir(codigo):
    global atual
    atual = codigo if codigo in ("pt", "en", "es") else do_windows()
    return atual


def T(texto):
    if atual == "pt" or texto not in TEXTOS:
        return texto
    return TEXTOS[texto][0 if atual == "en" else 1]


# português: (inglês, espanhol)
TEXTOS = {
    # legenda e menu
    "Legendas ao Vivo": ("Live Subtitles", "Subtítulos en Vivo"),
    "Iniciando…": ("Starting…", "Iniciando…"),
    "Carregando modelos…": ("Loading models…", "Cargando modelos…"),
    "Ouvindo…": ("Listening…", "Escuchando…"),
    "Ouvindo o áudio do PC (fala: {}, tradução: {})": ("Listening to PC audio (speech: {}, translation: {})",
                                                       "Escuchando el audio del PC (voz: {}, traducción: {})"),
    "Legendas pausadas": ("Subtitles paused", "Subtítulos en pausa"),
    "Traduzindo para: {}": ("Translating to: {}", "Traduciendo a: {}"),
    "Áudio": ("Audio", "Audio"),
    "Placa de vídeo sobrecarregada (jogo aberto?). As legendas estão paradas.":
        ("Graphics card overloaded (is a game open?). Subtitles are stalled.",
         "Tarjeta gráfica sobrecargada (¿hay un juego abierto?). Los subtítulos están detenidos."),
    "Voz {}: ": ("Voice {}: ", "Voz {}: "),
    "Esta é uma legenda de exemplo.": ("This is a sample subtitle.", "Este es un subtítulo de ejemplo."),
    "E esta é a fala de outra pessoa.": ("And this is someone else speaking.", "Y esta es la voz de otra persona."),
    "Pausar legendas": ("Pause subtitles", "Pausar subtítulos"),
    "Estilo": ("Style", "Estilo"),
    "Lugar na tela": ("Position on screen", "Lugar en la pantalla"),
    "Em cima": ("Top", "Arriba"),
    "No meio": ("Middle", "En el medio"),
    "Embaixo": ("Bottom", "Abajo"),
    "cima": ("top", "arriba"),
    "meio": ("middle", "medio"),
    "baixo": ("bottom", "abajo"),
    "esquerda": ("left", "izquierda"),
    "centro": ("center", "centro"),
    "direita": ("right", "derecha"),
    "Tamanho da letra": ("Text size", "Tamaño de la letra"),
    "Pequena": ("Small", "Pequeña"),
    "Média": ("Medium", "Mediana"),
    "Grande": ("Large", "Grande"),
    "Enorme": ("Huge", "Enorme"),
    "Idioma do vídeo": ("Video language", "Idioma del video"),
    "Traduzir para": ("Translate to", "Traducir a"),
    "Detectar automaticamente": ("Detect automatically", "Detectar automáticamente"),
    "Esquecer as vozes (vídeo novo)": ("Forget voices (new video)", "Olvidar las voces (video nuevo)"),
    "Sair": ("Quit", "Salir"),
    "Abrir o app": ("Open the app", "Abrir la aplicación"),
    "Mostrar legendas": ("Show subtitles", "Mostrar subtítulos"),
    "Minimizar para a bandeja": ("Minimize to tray", "Minimizar a la bandeja"),
    "Abrir direto na bandeja": ("Start in the tray", "Abrir directamente en la bandeja"),
    "O app continua aqui. Clique com o botão direito para ver as opções.":
        ("The app is still running here. Right-click for options.",
         "La aplicación sigue aquí. Haz clic derecho para ver las opciones."),
    # primeiro uso
    "Falta baixar os modelos de IA que entendem e traduzem a fala ({} GB). "
    "É só na primeira vez, e depois o app funciona sem internet.":
        ("The AI models that understand and translate speech need to be downloaded ({} GB). "
         "This happens only once; afterwards the app works offline.",
         "Falta descargar los modelos de IA que entienden y traducen la voz ({} GB). "
         "Es solo la primera vez; después la aplicación funciona sin internet."),
    "Baixar": ("Download", "Descargar"),
    "Cancelar": ("Cancel", "Cancelar"),
    "Tentar de novo": ("Try again", "Intentar de nuevo"),
    "Baixando… {} de {} GB": ("Downloading… {} of {} GB", "Descargando… {} de {} GB"),
    "Preparando as bibliotecas da placa de vídeo…": ("Preparing the graphics card libraries…",
                                                     "Preparando las bibliotecas de la tarjeta gráfica…"),
    "A conexão falhou. Tentando de novo em {} s…": ("Connection failed. Trying again in {} s…",
                                                    "La conexión falló. Nuevo intento en {} s…"),
    "Não há espaço no disco: são necessários {} GB livres.": ("Not enough disk space: {} GB free needed.",
                                                              "No hay espacio en el disco: se necesitan {} GB libres."),
    "Não foi possível baixar. Confira a internet e tente de novo; o que já veio não se perde.":
        ("Couldn't download. Check your internet and try again; what was already downloaded is kept.",
         "No se pudo descargar. Revisa tu internet e inténtalo de nuevo; lo ya descargado no se pierde."),
    # idiomas
    "Português": ("Portuguese", "Portugués"), "Inglês": ("English", "Inglés"), "Espanhol": ("Spanish", "Español"),
    "Francês": ("French", "Francés"), "Alemão": ("German", "Alemán"), "Italiano": ("Italian", "Italiano"),
    "Japonês": ("Japanese", "Japonés"), "Coreano": ("Korean", "Coreano"), "Chinês": ("Chinese", "Chino"),
    "Russo": ("Russian", "Ruso"), "Árabe": ("Arabic", "Árabe"), "Hindi": ("Hindi", "Hindi"),
    "Turco": ("Turkish", "Turco"), "Polonês": ("Polish", "Polaco"), "Holandês": ("Dutch", "Neerlandés"),
    "Ucraniano": ("Ukrainian", "Ucraniano"), "Sueco": ("Swedish", "Sueco"), "Indonésio": ("Indonesian", "Indonesio"),
    "Vietnamita": ("Vietnamese", "Vietnamita"), "Tailandês": ("Thai", "Tailandés"),
    # janela: geral
    "Legenda": ("Subtitle", "Subtítulo"),
    "Mais ajustes": ("More options", "Más ajustes"),
    "Vozes": ("Voices", "Voces"),
    "Idiomas": ("Languages", "Idiomas"),
    "Tradutor": ("Translator", "Traductor"),
    "Áudio e mais": ("Audio and more", "Audio y más"),
    "Restaurar padrões": ("Restore defaults", "Restaurar valores"),
    # aba Legenda
    "Mexa à vontade: a legenda de exemplo na tela muda na hora.":
        ("Feel free to experiment: the sample subtitle on screen changes instantly.",
         "Prueba con libertad: el subtítulo de ejemplo en la pantalla cambia al instante."),
    "Clássico": ("Classic", "Clásico"), "Cinema": ("Cinema", "Cine"), "YouTube": ("YouTube", "YouTube"),
    "Discreto": ("Subtle", "Discreto"), "Claro": ("Light", "Claro"), "Neon": ("Neon", "Neón"),
    "Guardar o visual atual como estilo…": ("Save current look as a style…", "Guardar el aspecto actual como estilo…"),
    "Apagar um estilo…": ("Delete a style…", "Borrar un estilo…"),
    "Guardar estilo": ("Save style", "Guardar estilo"),
    "Nome do estilo:": ("Style name:", "Nombre del estilo:"),
    "Apagar estilo": ("Delete style", "Borrar estilo"),
    "Qual estilo apagar?": ("Which style to delete?", "¿Qué estilo borrar?"),
    "Largura da legenda": ("Subtitle width", "Ancho del subtítulo"),
    "% da tela": ("% of screen", "% pantalla"),
    "Fundo": ("Background", "Fondo"),
    "Caixa inteira": ("Full box", "Caja completa"),
    "Só atrás do texto": ("Behind text only", "Solo detrás del texto"),
    "Sem fundo": ("No background", "Sin fondo"),
    "Cor do fundo": ("Background color", "Color del fondo"),
    "Opacidade do fundo": ("Background opacity", "Opacidad del fondo"),
    "Cor da letra": ("Text color", "Color de la letra"),
    "Direto na legenda: arraste para mover, puxe as laterais para alargar, gire a roda do mouse para "
    "mudar a letra e dê dois cliques para abrir esta janela.":
        ("Right on the subtitle: drag to move, pull the sides to widen, scroll the mouse wheel to change the text "
         "size, and double-click to open this window.",
         "En el propio subtítulo: arrastra para mover, estira los lados para ensanchar, gira la rueda del ratón para "
         "cambiar la letra y haz doble clic para abrir esta ventana."),
    # aba Mais ajustes
    "Letra": ("Text", "Letra"),
    "Tipo de letra": ("Font", "Tipo de letra"),
    "Negrito": ("Bold", "Negrita"),
    "Itálico": ("Italic", "Cursiva"),
    "TUDO EM MAIÚSCULAS": ("ALL CAPS", "TODO EN MAYÚSCULAS"),
    "Alinhar": ("Align", "Alinear"),
    "À esquerda": ("Left", "A la izquierda"),
    "Ao centro": ("Center", "Al centro"),
    "À direita": ("Right", "A la derecha"),
    "Espaço entre linhas": ("Line spacing", "Espacio entre líneas"),
    "Sombra": ("Shadow", "Sombra"),
    "Contorno": ("Outline", "Contorno"),
    "Cor do contorno": ("Outline color", "Color del contorno"),
    "Cantos arredondados": ("Rounded corners", "Esquinas redondeadas"),
    "Espaço em volta do texto": ("Padding around text", "Espacio alrededor del texto"),
    "Borda": ("Border", "Borde"),
    "Cor da borda": ("Border color", "Color del borde"),
    "Tela": ("Screen", "Pantalla"),
    "Monitor": ("Monitor", "Monitor"),
    "Monitor principal": ("Main monitor", "Monitor principal"),
    "Distância da borda da tela": ("Distance from screen edge", "Distancia del borde"),
    "Frases anteriores na tela": ("Previous lines shown", "Frases anteriores visibles"),
    "Sumir após": ("Hide after", "Ocultar tras"),
    " s sem fala": (" s of silence", " s sin voz"),
    "Travar (o mouse não move nem muda o tamanho)": ("Lock (mouse can't move or resize it)",
                                                     "Bloquear (el ratón no lo mueve ni cambia el tamaño)"),
    "Deixar o clique atravessar a legenda": ("Let clicks pass through the subtitle",
                                             "Dejar que el clic atraviese el subtítulo"),
    # aba Vozes
    "Uma cor para cada voz": ("One color per voice", "Un color para cada voz"),
    "Separar vozes": ("Voice separation", "Separar voces"),
    "Máximo de vozes": ("Maximum voices", "Máximo de voces"),
    " vozes": (" voices", " voces"),
    "Cor da voz {}": ("Voice {} color", "Color de la voz {}"),
    "Se vozes diferentes saem com a mesma cor, aumente “Separar vozes”; "
    "se a mesma pessoa muda de cor, diminua.":
        ("If different voices get the same color, raise “Voice separation”; if one person keeps changing color, lower it.",
         "Si voces distintas salen con el mismo color, sube “Separar voces”; si la misma persona cambia de color, bájalo."),
    # aba Idiomas
    "Idioma do app": ("App language", "Idioma de la aplicación"),
    "Se você já sabe o idioma do vídeo, escolha-o: evita erros de detecção.":
        ("If you already know the video's language, choose it: it avoids detection errors.",
         "Si ya sabes el idioma del video, elígelo: evita errores de detección."),
    "Nomes e termos do vídeo": ("Names and terms in the video", "Nombres y términos del video"),
    "Ex.: Minecraft, Elon Musk, Roblox Studio": ("E.g.: Minecraft, Elon Musk, Roblox Studio",
                                                 "Ej.: Minecraft, Elon Musk, Roblox Studio"),
    "Correções da tradução": ("Translation fixes", "Correcciones de la traducción"),
    "Uma por linha:  errado = certo": ("One per line:  wrong = right", "Una por línea:  incorrecto = correcto"),
    "As correções valem só para o idioma escolhido em “Traduzir para”.":
        ("Fixes apply only to the language chosen in “Translate to”.",
         "Las correcciones valen solo para el idioma elegido en “Traducir a”."),
    # aba Tradutor
    "Traduzir com": ("Translate with", "Traducir con"),
    "Gratuito, no seu PC (sem internet)": ("Free, on your PC (offline)", "Gratis, en tu PC (sin internet)"),
    "Google Tradutor (Cloud)": ("Google Translate (Cloud)", "Traductor de Google (Cloud)"),
    "OpenRouter (vários modelos)": ("OpenRouter (many models)", "OpenRouter (varios modelos)"),
    "Ollama (IA no seu PC)": ("Ollama (AI on your PC)", "Ollama (IA en tu PC)"),
    "Outro compatível com OpenAI": ("Other OpenAI-compatible", "Otro compatible con OpenAI"),
    "Funciona sem internet e sem custo, e nada sai do seu PC. "
    "Os serviços online costumam traduzir melhor gírias e expressões.":
        ("Works offline at no cost, and nothing leaves your PC. Online services usually handle slang and idioms better.",
         "Funciona sin internet y sin costo, y nada sale de tu PC. "
         "Los servicios en línea suelen traducir mejor la jerga y las expresiones."),
    "Endereço": ("Address", "Dirección"),
    "Chave da API": ("API key", "Clave de API"),
    " (opcional)": (" (optional)", " (opcional)"),
    "Salvar chave": ("Save key", "Guardar clave"),
    "Apagar chave": ("Delete key", "Borrar clave"),
    "Modelo": ("Model", "Modelo"),
    "busque e escolha um modelo": ("search and pick a model", "busca y elige un modelo"),
    "Buscar modelos disponíveis": ("Find available models", "Buscar modelos disponibles"),
    "Testar (sem custo)": ("Test (free)", "Probar (sin costo)"),
    "O Ollama roda no seu PC: nada sai dele e não há custo por uso.":
        ("Ollama runs on your PC: nothing leaves it and there is no usage cost.",
         "Ollama funciona en tu PC: nada sale de él y no hay costo por uso."),
    " A chave é criada em {}.": (" Create the key at {}.", " La clave se crea en {}."),
    "O texto das falas (nunca o áudio) é enviado a este serviço, que pode cobrar pelo uso.":
        ("The text of what is said (never the audio) is sent to this service, which may charge for use.",
         "El texto de lo que se dice (nunca el audio) se envía a este servicio, que puede cobrar por el uso."),
    " A chave fica criptografada neste PC. Se o serviço falhar, o tradutor gratuito continua.":
        (" The key is stored encrypted on this PC. If the service fails, the free translator takes over.",
         " La clave queda cifrada en este PC. Si el servicio falla, sigue el traductor gratuito."),
    "Não precisa de chave. O programa precisa estar aberto neste PC.":
        ("No key needed. The program must be running on this PC.",
         "No necesita clave. El programa debe estar abierto en este PC."),
    "Há uma chave salva.": ("A key is saved.", "Hay una clave guardada."),
    "Nenhuma chave salva.": ("No key saved.", "No hay ninguna clave guardada."),
    "cole aqui para trocar": ("paste here to replace", "pega aquí para cambiarla"),
    "cole aqui a sua chave": ("paste your key here", "pega aquí tu clave"),
    "Cole a chave primeiro.": ("Paste the key first.", "Primero pega la clave."),
    "Conectando…": ("Connecting…", "Conectando…"),
    "{} modelos encontrados. Abra a lista e escolha um.": ("{} models found. Open the list and pick one.",
                                                          "{} modelos encontrados. Abre la lista y elige uno."),
    "Chave aceita. O saldo só é conferido na primeira tradução.":
        ("Key accepted. Your balance is only checked on the first translation.",
         "Clave aceptada. El saldo solo se verifica en la primera traducción."),
    "Chave aceita. Usados {} de {} caracteres.": ("Key accepted. Used {} of {} characters.",
                                                 "Clave aceptada. Usados {} de {} caracteres."),
    "Chave aceita.": ("Key accepted.", "Clave aceptada."),
    "Conectado.": ("Connected.", "Conectado."),
    "Conectado. Agora escolha um modelo.": ("Connected. Now pick a model.", "Conectado. Ahora elige un modelo."),
    " Usando o tradutor gratuito.": (" Using the free translator.", " Usando el traductor gratuito."),
    # falhas
    "O endereço precisa começar com https:// (ou ser deste PC).":
        ("The address must start with https:// (or be on this PC).",
         "La dirección debe empezar con https:// (o ser de este PC)."),
    "chave recusada ou sem permissão.": ("key rejected or not allowed.", "clave rechazada o sin permiso."),
    "chave recusada.": ("key rejected.", "clave rechazada."),
    "a chave não tem permissão para usar o modelo.": ("the key isn't allowed to use this model.",
                                                      "la clave no tiene permiso para usar el modelo."),
    "saldo ou cota esgotada.": ("balance or quota exhausted.", "saldo o cuota agotados."),
    "sem créditos na conta.": ("no credits in the account.", "sin créditos en la cuenta."),
    "limite de uso atingido.": ("usage limit reached.", "límite de uso alcanzado."),
    "modelo ou endereço não encontrado.": ("model or address not found.", "modelo o dirección no encontrados."),
    "erro {}.": ("error {}.", "error {}."),
    "sem resposta do serviço.": ("no response from the service.", "sin respuesta del servicio."),
    "sem resposta da internet.": ("no response from the internet.", "sin respuesta de internet."),
    "resposta inesperada do serviço.": ("unexpected response from the service.", "respuesta inesperada del servicio."),
    "falta a chave.": ("the key is missing.", "falta la clave."),
    "falta a chave. Cole em Configurações > Tradutor.": ("the key is missing. Paste it in Settings > Translator.",
                                                         "falta la clave. Pégala en Configuración > Traductor."),
    "escolha um modelo em Configurações > Tradutor.": ("pick a model in Settings > Translator.",
                                                       "elige un modelo en Configuración > Traductor."),
    # aba Áudio e mais
    "Prioridade": ("Priority", "Prioridad"),
    "Mais rápido": ("Faster", "Más rápido"),
    "Equilibrado": ("Balanced", "Equilibrado"),
    "Mais preciso": ("More accurate", "Más preciso"),
    "Silêncio que fecha a frase": ("Silence that ends a sentence", "Silencio que cierra la frase"),
    "Mostrar a prévia enquanto a pessoa fala": ("Show a preview while the person speaks",
                                                "Mostrar un avance mientras la persona habla"),
    "Ouvir o som de": ("Listen to", "Escuchar el sonido de"),
    "Saída padrão do Windows": ("Windows default output", "Salida predeterminada de Windows"),
    "Reconhecer fala usando*": ("Recognize speech using*", "Reconocer la voz usando*"),
    "Automático (placa de vídeo)": ("Automatic (graphics card)", "Automático (tarjeta gráfica)"),
    "Processador (bem mais lento)": ("Processor (much slower)", "Procesador (mucho más lento)"),
    "Tradutor gratuito usando*": ("Free translator using*", "Traductor gratuito usando*"),
    "Automático": ("Automatic", "Automático"),
    "Placa de vídeo": ("Graphics card", "Tarjeta gráfica"),
    "Processador (poupa a placa)": ("Processor (spares the graphics card)", "Procesador (libera la tarjeta)"),
    "Atalhos de teclado": ("Keyboard shortcuts", "Atajos de teclado"),
    "Ctrl+Alt+L mostra ou oculta · Ctrl+Alt+P pausa · Ctrl+Alt+T troca o idioma da legenda (português, inglês, "
    "espanhol) · Ctrl+Alt+↑ ou ↓ muda o tamanho da letra":
        ("Ctrl+Alt+L show or hide · Ctrl+Alt+P pause · Ctrl+Alt+T switch subtitle language (Portuguese, English, "
         "Spanish) · Ctrl+Alt+↑ or ↓ text size",
         "Ctrl+Alt+L muestra u oculta · Ctrl+Alt+P pausa · Ctrl+Alt+T cambia el idioma del subtítulo (portugués, inglés, "
         "español) · Ctrl+Alt+↑ o ↓ cambia el tamaño de la letra"),
    "Salvar as traduções em texto": ("Save translations as text", "Guardar las traducciones en texto"),
    "Abrir pasta das traduções salvas": ("Open saved translations folder", "Abrir la carpeta de traducciones"),
    "* Vale a partir da próxima vez que o app abrir.": ("* Takes effect the next time the app opens.",
                                                       "* Se aplica la próxima vez que se abra la aplicación."),
}
