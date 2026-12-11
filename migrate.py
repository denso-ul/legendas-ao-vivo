"""Converts settings saved by versions up to 1.1, which used Portuguese names."""

KEYS = {
    "alinhar": "align", "atalhos": "hotkeys", "atravessar": "click_through", "avisado": "tray_hint_shown",
    "borda": "border", "cantos": "corners", "contorno": "outline", "cor": "color", "cor_borda": "border_color",
    "cor_contorno": "outline_color", "cor_fundo": "background_color", "cores_vozes": "voice_colors",
    "destino": "target", "disp_fala": "speech_device", "disp_trad": "translation_device",
    "dispositivo": "audio_device", "entrelinha": "line_height", "familia": "font_family", "folga": "padding",
    "fundo": "background", "italico": "italic", "largura": "width", "lugar": "position", "maiusculas": "uppercase",
    "margem": "margin", "max_vozes": "max_voices", "meus_estilos": "my_styles", "modelos": "models",
    "na_bandeja": "start_in_tray", "negrito": "bold", "opacidade": "opacity", "origem": "source", "pausa": "pause",
    "pausado": "paused", "previa": "preview", "ritmo": "pace", "salvar": "save_text",
    "sensib": "voice_sensitivity", "sombra": "shadow", "termos": "terms", "tradutor": "translator",
    "travar": "locked", "trocas": "fixes", "vozes": "voices", "fonte": "font_size", "some": "hide_after",
    "frases": "previous_lines", "tela": "monitor",
}
VALUES = {
    "cima-centro": "top-center", "cima-esquerda": "top-left", "cima-direita": "top-right",
    "meio-centro": "middle-center", "meio-esquerda": "middle-left", "meio-direita": "middle-right",
    "baixo-centro": "bottom-center", "baixo-esquerda": "bottom-left", "baixo-direita": "bottom-right",
    "espanhol latino-americano neutro, natural e coloquial": "natural, colloquial, neutral Latin American Spanish",
    "livre": "free", "caixa": "box", "justo": "fit", "nenhum": "none", "rapido": "fast", "equilibrado": "balanced",
    "preciso": "accurate", "outro": "other", "esquerda": "left", "centro": "center", "direita": "right",
}
# options whose values also changed name
RENAMED_VALUES = {"position", "background", "pace", "align", "translator"}


def upgrade(cfg):
    new = {}
    for key, value in cfg.items():
        key = KEYS.get(key, key)
        if key in RENAMED_VALUES and isinstance(value, str):
            value = VALUES.get(value, value)
        elif key == "my_styles" and isinstance(value, dict):
            value = {name: upgrade(style) for name, style in value.items()}
        elif key in ("models", "urls") and isinstance(value, dict):
            value = {VALUES.get(service, service): v for service, v in value.items()}
        new[key] = value
    return new
