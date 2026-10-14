"""Lightweight dependency-free UI localization.

UI strings are identified by the `Msg` enum, whose *values* are the English source
text. Translation tables are keyed by `Msg` members, so both call sites and table
entries are type-checked - a typo'd key fails at type-check/parse time instead of
silently falling back. Missing translations fall back to the English value.

Tone/goal display names have their own per-language maps keyed by the enum value.
The active language is set once at startup (see main.py); switching it requires an
app restart.
"""

from enum import StrEnum

from app.config import GOAL_DESCRIPTIONS as _EN_GOAL_DESCRIPTIONS
from app.schemas.models import Goal, Tone

DEFAULT_LANGUAGE = "en"

_current: str = DEFAULT_LANGUAGE


class Msg(StrEnum):
    """UI string identifiers. The member value is the English source text."""

    # main tab
    CLEAR = "Clear"
    STOP = "Stop"
    SETTINGS = "Settings"
    ORIGINAL_TEXT = "Original Text"
    TONE_LABEL = "Tone:"
    POLISHED_VERSIONS = "Polished Versions"
    USE = "Use"
    COPY = "Copy"
    COPIED_EXCL = "Copied!"
    POLISHING = "Polishing…"
    POLISHING_PROGRESS = "Polishing… ({received}/{total})"
    POLISHED_READY = "Polished versions ready"
    ERROR = "Error"
    COPIED_TO_CLIPBOARD = "Copied to clipboard ({tone} / {goal})"
    PASTED = "Pasted ({tone} / {goal})"
    COPIED = "Copied ({tone} / {goal})"
    TYPING_INTERRUPTED = "Typing interrupted - full text copied to clipboard"
    EMPTY = "Empty"
    ENTER_OR_PASTE = "Enter or paste text to polish."
    NO_API_KEY = "No API key"
    CONFIGURE_API_KEY = "Configure your API key in Settings first."
    LLM_ERROR = "LLM Error"
    LLM_ERROR_BODY = "An error occurred while calling the LLM:"
    ERR_AUTH = "The provider rejected the API key. Check the key in Settings."
    ERR_NOT_FOUND = (
        "The model or endpoint was not found. Check the model name and base URL in Settings."
    )
    ERR_RATE_LIMIT = "The provider's rate limit was reached. Wait a moment and try again."
    ERR_CONNECTION = (
        "Could not reach the provider. Check the base URL and your internet connection."
    )
    ERR_BAD_RESPONSE = (
        "The model returned a response that could not be read. Try again, or use a different model."
    )
    OPEN_LOG = "Open Log"
    CLOSE = "Close"
    COULD_NOT_OPEN_LOG = "Could not open log file:\n{error}"

    # main window
    UPDATE_NOW = "Update Now"
    UPDATE_AVAILABLE = "Update v{version} available"
    MAIN = "Main"
    POLISH = "Polish"
    TRANSLATE = "Translate"
    HISTORY = "History"
    OPEN = "Open"
    QUIT = "Quit"

    # settings dialog
    AUTH_METHOD = "LLM authentication:"
    AUTH_API_KEY = "LLM API Key based"
    AUTH_CLAUDE_LOCAL = "Local Claude based"
    CLAUDE_MODEL = "Claude model:"
    CLAUDE_LOCAL_HINT = "Uses the Claude Code CLI installed and signed in on this PC."
    CLAUDE_MODEL_HAIKU = "Fastest. Best for everyday polishing and translation."
    CLAUDE_MODEL_SONNET = "Balanced speed and quality."
    CLAUDE_MODEL_OPUS = "Most capable, but slowest. For nuanced or long text."
    ERR_CLAUDE_NOT_FOUND = (
        "Claude Code was not found. Install it from claude.ai/code, "
        "then run claude once in a terminal to sign in."
    )
    ERR_CLAUDE_AUTH = "Claude Code is not signed in. Run claude in a terminal and sign in."
    BASE_URL = "Base URL:"
    MODEL = "Model:"
    API_KEY = "API Key:"
    POLISH_LANGUAGE = "Polish language:"
    INTERFACE_LANGUAGE = "Interface language:"
    OUTPUT_LANGUAGE_TOOLTIP = (
        "Polished text is written in this language.\nInput in any language is translated into it."
    )
    RUN_AT_STARTUP = "Run at Windows startup"
    HUMAN_TYPE = "Type like a human when applying"
    HUMAN_TYPE_TOOLTIP = (
        "Use types the result in letter by letter, with uneven pauses\n"
        "and the odd typo it corrects, instead of pasting it at once.\n"
        "Switching to another window while it types stops it."
    )
    TYPING_SPEED = "Typing speed:"
    TYPING_SPEED_NORMAL = "Normal"
    TYPING_SPEED_FAST = "Fast"
    TYPING_SPEED_SUPER_FAST = "Super fast"
    HUMAN_WRITTEN = "Human-written output"
    HUMAN_WRITTEN_TOOLTIP = (
        "Results read as typed by a person, not polished by AI:\n"
        "uneven rhythm and plain words. Once in a while a small slip\n"
        "(a typo, a missing comma) is left in; most results have none."
    )
    GOALS_TO_GENERATE = "Goals to generate"
    MINIMUM = "Minimum"
    DEFAULT = "Default"
    ALL = "All"
    MORE_GOALS_DISCLAIMER = "More goals = longer generation time."
    CONTEXT = "Context:"
    CONTEXT_TOOLTIP = (
        "Describe the domain or situation your text belongs to\n"
        "(e.g. 'customer support', 'technical docs', 'sales emails').\n"
        "The LLM will strongly follow this context when polishing."
    )
    TEST_CONNECTION = "Test Connection"
    SAVE = "Save"
    CANCEL = "Cancel"
    TESTING = "Testing…"
    MISSING_FIELD = "Missing field"
    API_KEY_REQUIRED = "API key is required."
    MODEL_REQUIRED = "Model name is required."
    NO_GOALS_SELECTED = "No goals selected"
    SELECT_AT_LEAST_ONE_GOAL = "Select at least one goal."
    RESTART_TO_APPLY_LANGUAGE = "Restart Grammar AI to apply the new interface language."
    RESTART_NOW = "Restart Now"
    RESTART_LATER = "Restart Later"

    # translate tab
    TRANSLATE_ACTION = "Translate"
    TRANSLATED_TEXT = "Translated Text"
    TRANSLATING = "Translating…"
    TRANSLATION_READY = "Translation ready"
    ENTER_TEXT_TO_TRANSLATE = "Enter or paste text to translate."
    TRANSLATE_LANGUAGE = "Translate language:"

    # history tab
    REFRESH = "Refresh"
    PAGE_SIZE = "Page size:"
    PREV = "Prev"
    NEXT = "Next"
    PAGE_X_OF_Y = "Page {cur} of {total}"
    USED_AT = "Used At"
    TONE = "Tone"
    GOAL = "Goal"
    POLISHED_TEXT = "Polished Text"
    HISTORY_ENTRY = "History Entry"
    ID = "ID"


# Per-language UI string maps, keyed by Msg. English is implicit (the member value).
_TRANSLATIONS: dict[str, dict[Msg, str]] = {
    "es": {
        Msg.CLEAR: "Limpiar",
        Msg.STOP: "Detener",
        Msg.SETTINGS: "Configuración",
        Msg.ORIGINAL_TEXT: "Texto original",
        Msg.TONE_LABEL: "Tono:",
        Msg.POLISHED_VERSIONS: "Versiones pulidas",
        Msg.USE: "Usar",
        Msg.COPY: "Copiar",
        Msg.COPIED_EXCL: "¡Copiado!",
        Msg.ERR_AUTH: "El proveedor rechazó la clave de API. Revisa la clave en Configuración.",
        Msg.ERR_NOT_FOUND: "No se encontró el modelo o el punto de conexión. Revisa el nombre del modelo y la URL base en Configuración.",
        Msg.ERR_RATE_LIMIT: "Se alcanzó el límite de uso del proveedor. Espera un momento y vuelve a intentarlo.",
        Msg.ERR_CONNECTION: "No se pudo conectar con el proveedor. Revisa la URL base y tu conexión a internet.",
        Msg.ERR_BAD_RESPONSE: "El modelo devolvió una respuesta que no se pudo leer. Inténtalo de nuevo o usa otro modelo.",
        Msg.POLISHING: "Puliendo…",
        Msg.POLISHING_PROGRESS: "Puliendo… ({received}/{total})",
        Msg.POLISHED_READY: "Versiones pulidas listas",
        Msg.ERROR: "Error",
        Msg.COPIED_TO_CLIPBOARD: "Copiado al portapapeles ({tone} / {goal})",
        Msg.PASTED: "Pegado ({tone} / {goal})",
        Msg.TYPING_INTERRUPTED: "Escritura interrumpida: texto completo copiado al portapapeles",
        Msg.COPIED: "Copiado ({tone} / {goal})",
        Msg.EMPTY: "Vacío",
        Msg.ENTER_OR_PASTE: "Escribe o pega texto para pulir.",
        Msg.NO_API_KEY: "Sin clave de API",
        Msg.CONFIGURE_API_KEY: "Primero configura tu clave de API en Configuración.",
        Msg.LLM_ERROR: "Error del LLM",
        Msg.LLM_ERROR_BODY: "Ocurrió un error al llamar al LLM:",
        Msg.OPEN_LOG: "Abrir registro",
        Msg.CLOSE: "Cerrar",
        Msg.COULD_NOT_OPEN_LOG: "No se pudo abrir el archivo de registro:\n{error}",
        Msg.UPDATE_NOW: "Actualizar ahora",
        Msg.UPDATE_AVAILABLE: "Actualización v{version} disponible",
        Msg.MAIN: "Principal",
        Msg.HISTORY: "Historial",
        Msg.OPEN: "Abrir",
        Msg.QUIT: "Salir",
        Msg.AUTH_METHOD: "Autenticación del LLM:",
        Msg.AUTH_API_KEY: "Con clave de API del LLM",
        Msg.AUTH_CLAUDE_LOCAL: "Con Claude local",
        Msg.CLAUDE_MODEL: "Modelo de Claude:",
        Msg.CLAUDE_LOCAL_HINT: "Usa la CLI de Claude Code instalada y con sesión iniciada en este equipo.",
        Msg.CLAUDE_MODEL_HAIKU: "El más rápido. Ideal para pulir y traducir a diario.",
        Msg.CLAUDE_MODEL_SONNET: "Equilibrio entre velocidad y calidad.",
        Msg.CLAUDE_MODEL_OPUS: "El más capaz, pero el más lento. Para textos matizados o largos.",
        Msg.ERR_CLAUDE_NOT_FOUND: "No se encontró Claude Code. Instálalo desde claude.ai/code y ejecuta claude una vez en una terminal para iniciar sesión.",
        Msg.ERR_CLAUDE_AUTH: "Claude Code no tiene sesión iniciada. Ejecuta claude en una terminal e inicia sesión.",
        Msg.BASE_URL: "URL base:",
        Msg.MODEL: "Modelo:",
        Msg.API_KEY: "Clave de API:",
        Msg.POLISH_LANGUAGE: "Idioma de pulido:",
        Msg.INTERFACE_LANGUAGE: "Idioma de la interfaz:",
        Msg.OUTPUT_LANGUAGE_TOOLTIP: "El texto pulido se escribe en este idioma.\nLa entrada en cualquier idioma se traduce a él.",
        Msg.RUN_AT_STARTUP: "Ejecutar al iniciar Windows",
        Msg.HUMAN_TYPE: "Escribir como una persona al aplicar",
        Msg.HUMAN_TYPE_TOOLTIP: "Usar escribe el resultado letra a letra, con pausas irregulares\ny algún error que corrige, en vez de pegarlo de golpe.\nCambiar a otra ventana mientras escribe lo detiene.",
        Msg.TYPING_SPEED: "Velocidad de escritura:",
        Msg.TYPING_SPEED_NORMAL: "Normal",
        Msg.TYPING_SPEED_FAST: "Rápida",
        Msg.TYPING_SPEED_SUPER_FAST: "Muy rápida",
        Msg.HUMAN_WRITTEN: "Resultado con aspecto humano",
        Msg.HUMAN_WRITTEN_TOOLTIP: "Los resultados parecen escritos por una persona, no pulidos por IA:\nritmo irregular y palabras sencillas. De vez en cuando queda un pequeño descuido\n(una errata, una coma que falta); la mayoría de los resultados no tiene ninguno.",
        Msg.GOALS_TO_GENERATE: "Objetivos a generar",
        Msg.MINIMUM: "Mínimo",
        Msg.DEFAULT: "Predeterminado",
        Msg.ALL: "Todos",
        Msg.MORE_GOALS_DISCLAIMER: "Más objetivos = mayor tiempo de generación.",
        Msg.TEST_CONNECTION: "Probar conexión",
        Msg.SAVE: "Guardar",
        Msg.CANCEL: "Cancelar",
        Msg.TESTING: "Probando…",
        Msg.MISSING_FIELD: "Campo faltante",
        Msg.API_KEY_REQUIRED: "Se requiere la clave de API.",
        Msg.MODEL_REQUIRED: "Se requiere el nombre del modelo.",
        Msg.NO_GOALS_SELECTED: "Ningún objetivo seleccionado",
        Msg.SELECT_AT_LEAST_ONE_GOAL: "Selecciona al menos un objetivo.",
        Msg.RESTART_TO_APPLY_LANGUAGE: "Reinicia Grammar AI para aplicar el nuevo idioma de la interfaz.",
        Msg.RESTART_NOW: "Reiniciar ahora",
        Msg.RESTART_LATER: "Reiniciar más tarde",
        Msg.CONTEXT: "Contexto:",
        Msg.CONTEXT_TOOLTIP: "Describe el dominio o situación de tu texto\n(p. ej. 'soporte al cliente', 'docs técnicos', 'emails de ventas').\nEl LLM seguirá este contexto estrictamente al pulir el texto.",
        Msg.REFRESH: "Actualizar",
        Msg.PAGE_SIZE: "Tamaño de página:",
        Msg.PREV: "Anterior",
        Msg.NEXT: "Siguiente",
        Msg.PAGE_X_OF_Y: "Página {cur} de {total}",
        Msg.USED_AT: "Fecha de uso",
        Msg.TONE: "Tono",
        Msg.GOAL: "Objetivo",
        Msg.POLISHED_TEXT: "Texto pulido",
        Msg.HISTORY_ENTRY: "Entrada del historial",
        Msg.ID: "ID",
        Msg.POLISH: "Pulir",
        Msg.TRANSLATE: "Traducir",
        Msg.TRANSLATE_ACTION: "Traducir",
        Msg.TRANSLATED_TEXT: "Texto traducido",
        Msg.TRANSLATING: "Traduciendo…",
        Msg.TRANSLATION_READY: "Traducción lista",
        Msg.ENTER_TEXT_TO_TRANSLATE: "Escribe o pega texto para traducir.",
        Msg.TRANSLATE_LANGUAGE: "Idioma de traducción:",
    },
    "fr": {
        Msg.CLEAR: "Effacer",
        Msg.STOP: "Arrêter",
        Msg.SETTINGS: "Paramètres",
        Msg.ORIGINAL_TEXT: "Texte original",
        Msg.TONE_LABEL: "Ton :",
        Msg.POLISHED_VERSIONS: "Versions peaufinées",
        Msg.USE: "Utiliser",
        Msg.COPY: "Copier",
        Msg.COPIED_EXCL: "Copié !",
        Msg.ERR_AUTH: "Le fournisseur a refusé la clé API. Vérifiez la clé dans les Paramètres.",
        Msg.ERR_NOT_FOUND: "Modèle ou point d'accès introuvable. Vérifiez le nom du modèle et l'URL de base dans les Paramètres.",
        Msg.ERR_RATE_LIMIT: "La limite d'utilisation du fournisseur est atteinte. Patientez un instant puis réessayez.",
        Msg.ERR_CONNECTION: "Impossible de joindre le fournisseur. Vérifiez l'URL de base et votre connexion internet.",
        Msg.ERR_BAD_RESPONSE: "Le modèle a renvoyé une réponse illisible. Réessayez ou utilisez un autre modèle.",
        Msg.POLISHING: "Peaufinage…",
        Msg.POLISHING_PROGRESS: "Peaufinage… ({received}/{total})",
        Msg.POLISHED_READY: "Versions peaufinées prêtes",
        Msg.ERROR: "Erreur",
        Msg.COPIED_TO_CLIPBOARD: "Copié dans le presse-papiers ({tone} / {goal})",
        Msg.PASTED: "Collé ({tone} / {goal})",
        Msg.TYPING_INTERRUPTED: "Saisie interrompue : texte complet copié dans le presse-papiers",
        Msg.COPIED: "Copié ({tone} / {goal})",
        Msg.EMPTY: "Vide",
        Msg.ENTER_OR_PASTE: "Saisissez ou collez le texte à peaufiner.",
        Msg.NO_API_KEY: "Aucune clé API",
        Msg.CONFIGURE_API_KEY: "Configurez d'abord votre clé API dans les Paramètres.",
        Msg.LLM_ERROR: "Erreur du LLM",
        Msg.LLM_ERROR_BODY: "Une erreur s'est produite lors de l'appel au LLM :",
        Msg.OPEN_LOG: "Ouvrir le journal",
        Msg.CLOSE: "Fermer",
        Msg.COULD_NOT_OPEN_LOG: "Impossible d'ouvrir le fichier journal :\n{error}",
        Msg.UPDATE_NOW: "Mettre à jour maintenant",
        Msg.UPDATE_AVAILABLE: "Mise à jour v{version} disponible",
        Msg.MAIN: "Principal",
        Msg.HISTORY: "Historique",
        Msg.OPEN: "Ouvrir",
        Msg.QUIT: "Quitter",
        Msg.AUTH_METHOD: "Authentification du LLM :",
        Msg.AUTH_API_KEY: "Par clé API du LLM",
        Msg.AUTH_CLAUDE_LOCAL: "Par Claude local",
        Msg.CLAUDE_MODEL: "Modèle Claude :",
        Msg.CLAUDE_LOCAL_HINT: "Utilise la CLI Claude Code installée et connectée sur ce PC.",
        Msg.CLAUDE_MODEL_HAIKU: "Le plus rapide. Idéal pour la correction et la traduction au quotidien.",
        Msg.CLAUDE_MODEL_SONNET: "Bon équilibre entre vitesse et qualité.",
        Msg.CLAUDE_MODEL_OPUS: "Le plus performant, mais le plus lent. Pour les textes nuancés ou longs.",
        Msg.ERR_CLAUDE_NOT_FOUND: "Claude Code est introuvable. Installez-le depuis claude.ai/code, puis lancez claude une fois dans un terminal pour vous connecter.",
        Msg.ERR_CLAUDE_AUTH: "Claude Code n'est pas connecté. Lancez claude dans un terminal et connectez-vous.",
        Msg.BASE_URL: "URL de base :",
        Msg.MODEL: "Modèle :",
        Msg.API_KEY: "Clé API :",
        Msg.POLISH_LANGUAGE: "Langue de polissage :",
        Msg.INTERFACE_LANGUAGE: "Langue de l'interface :",
        Msg.OUTPUT_LANGUAGE_TOOLTIP: "Le texte peaufiné est rédigé dans cette langue.\nUne entrée dans n'importe quelle langue y est traduite.",
        Msg.RUN_AT_STARTUP: "Lancer au démarrage de Windows",
        Msg.HUMAN_TYPE: "Saisir comme un humain lors de l'application",
        Msg.HUMAN_TYPE_TOOLTIP: "Utiliser saisit le résultat lettre par lettre, avec des pauses irrégulières\net quelques fautes de frappe corrigées, au lieu de le coller d'un coup.\nPasser à une autre fenêtre pendant la saisie l'arrête.",
        Msg.TYPING_SPEED: "Vitesse de saisie :",
        Msg.TYPING_SPEED_NORMAL: "Normale",
        Msg.TYPING_SPEED_FAST: "Rapide",
        Msg.TYPING_SPEED_SUPER_FAST: "Très rapide",
        Msg.HUMAN_WRITTEN: "Résultat d'apparence humaine",
        Msg.HUMAN_WRITTEN_TOOLTIP: "Les résultats semblent écrits par une personne, pas peaufinés par une IA :\nrythme irrégulier et mots simples. De temps en temps, une petite imperfection subsiste\n(une coquille, une virgule manquante) ; la plupart des résultats n'en ont aucune.",
        Msg.GOALS_TO_GENERATE: "Objectifs à générer",
        Msg.MINIMUM: "Minimum",
        Msg.DEFAULT: "Par défaut",
        Msg.ALL: "Tous",
        Msg.MORE_GOALS_DISCLAIMER: "Plus d'objectifs = temps de génération plus long.",
        Msg.TEST_CONNECTION: "Tester la connexion",
        Msg.SAVE: "Enregistrer",
        Msg.CANCEL: "Annuler",
        Msg.TESTING: "Test en cours…",
        Msg.MISSING_FIELD: "Champ manquant",
        Msg.API_KEY_REQUIRED: "La clé API est requise.",
        Msg.MODEL_REQUIRED: "Le nom du modèle est requis.",
        Msg.NO_GOALS_SELECTED: "Aucun objectif sélectionné",
        Msg.SELECT_AT_LEAST_ONE_GOAL: "Sélectionnez au moins un objectif.",
        Msg.RESTART_TO_APPLY_LANGUAGE: "Redémarrez Grammar AI pour appliquer la nouvelle langue de l'interface.",
        Msg.RESTART_NOW: "Redémarrer maintenant",
        Msg.RESTART_LATER: "Redémarrer plus tard",
        Msg.CONTEXT: "Contexte :",
        Msg.CONTEXT_TOOLTIP: "Décrivez le domaine ou la situation de votre texte\n(ex. 'support client', 'docs techniques', 'e-mails commerciaux').\nLe LLM respectera strictement ce contexte lors du peaufinage.",
        Msg.REFRESH: "Actualiser",
        Msg.PAGE_SIZE: "Taille de page :",
        Msg.PREV: "Préc.",
        Msg.NEXT: "Suiv.",
        Msg.PAGE_X_OF_Y: "Page {cur} sur {total}",
        Msg.USED_AT: "Utilisé le",
        Msg.TONE: "Ton",
        Msg.GOAL: "Objectif",
        Msg.POLISHED_TEXT: "Texte peaufiné",
        Msg.HISTORY_ENTRY: "Entrée d'historique",
        Msg.ID: "ID",
        Msg.POLISH: "Peaufiner",
        Msg.TRANSLATE: "Traduire",
        Msg.TRANSLATE_ACTION: "Traduire",
        Msg.TRANSLATED_TEXT: "Texte traduit",
        Msg.TRANSLATING: "Traduction…",
        Msg.TRANSLATION_READY: "Traduction prête",
        Msg.ENTER_TEXT_TO_TRANSLATE: "Saisissez ou collez le texte à traduire.",
        Msg.TRANSLATE_LANGUAGE: "Langue de traduction :",
    },
    "de": {
        Msg.CLEAR: "Leeren",
        Msg.STOP: "Stoppen",
        Msg.SETTINGS: "Einstellungen",
        Msg.ORIGINAL_TEXT: "Originaltext",
        Msg.TONE_LABEL: "Ton:",
        Msg.POLISHED_VERSIONS: "Verfeinerte Versionen",
        Msg.USE: "Verwenden",
        Msg.COPY: "Kopieren",
        Msg.COPIED_EXCL: "Kopiert!",
        Msg.ERR_AUTH: "Der Anbieter hat den API-Schlüssel abgelehnt. Prüfe den Schlüssel in den Einstellungen.",
        Msg.ERR_NOT_FOUND: "Modell oder Endpunkt wurde nicht gefunden. Prüfe Modellname und Basis-URL in den Einstellungen.",
        Msg.ERR_RATE_LIMIT: "Das Nutzungslimit des Anbieters ist erreicht. Warte einen Moment und versuche es erneut.",
        Msg.ERR_CONNECTION: "Der Anbieter ist nicht erreichbar. Prüfe die Basis-URL und deine Internetverbindung.",
        Msg.ERR_BAD_RESPONSE: "Das Modell hat eine nicht lesbare Antwort geliefert. Versuche es erneut oder nutze ein anderes Modell.",
        Msg.POLISHING: "Verfeinern…",
        Msg.POLISHING_PROGRESS: "Verfeinern… ({received}/{total})",
        Msg.POLISHED_READY: "Verfeinerte Versionen bereit",
        Msg.ERROR: "Fehler",
        Msg.COPIED_TO_CLIPBOARD: "In die Zwischenablage kopiert ({tone} / {goal})",
        Msg.PASTED: "Eingefügt ({tone} / {goal})",
        Msg.TYPING_INTERRUPTED: "Tippen unterbrochen - vollständiger Text in die Zwischenablage kopiert",
        Msg.COPIED: "Kopiert ({tone} / {goal})",
        Msg.EMPTY: "Leer",
        Msg.ENTER_OR_PASTE: "Text zum Verfeinern eingeben oder einfügen.",
        Msg.NO_API_KEY: "Kein API-Schlüssel",
        Msg.CONFIGURE_API_KEY: "Konfiguriere zuerst deinen API-Schlüssel in den Einstellungen.",
        Msg.LLM_ERROR: "LLM-Fehler",
        Msg.LLM_ERROR_BODY: "Beim Aufruf des LLM ist ein Fehler aufgetreten:",
        Msg.OPEN_LOG: "Protokoll öffnen",
        Msg.CLOSE: "Schließen",
        Msg.COULD_NOT_OPEN_LOG: "Protokolldatei konnte nicht geöffnet werden:\n{error}",
        Msg.UPDATE_NOW: "Jetzt aktualisieren",
        Msg.UPDATE_AVAILABLE: "Update v{version} verfügbar",
        Msg.MAIN: "Haupt",
        Msg.HISTORY: "Verlauf",
        Msg.OPEN: "Öffnen",
        Msg.QUIT: "Beenden",
        Msg.AUTH_METHOD: "LLM-Authentifizierung:",
        Msg.AUTH_API_KEY: "Mit LLM-API-Schlüssel",
        Msg.AUTH_CLAUDE_LOCAL: "Mit lokalem Claude",
        Msg.CLAUDE_MODEL: "Claude-Modell:",
        Msg.CLAUDE_LOCAL_HINT: "Nutzt die auf diesem PC installierte und angemeldete Claude Code CLI.",
        Msg.CLAUDE_MODEL_HAIKU: "Am schnellsten. Ideal für alltägliches Überarbeiten und Übersetzen.",
        Msg.CLAUDE_MODEL_SONNET: "Ausgewogen zwischen Geschwindigkeit und Qualität.",
        Msg.CLAUDE_MODEL_OPUS: "Am leistungsfähigsten, aber am langsamsten. Für nuancierte oder lange Texte.",
        Msg.ERR_CLAUDE_NOT_FOUND: "Claude Code wurde nicht gefunden. Installiere es über claude.ai/code und führe claude einmal in einem Terminal aus, um dich anzumelden.",
        Msg.ERR_CLAUDE_AUTH: "Claude Code ist nicht angemeldet. Führe claude in einem Terminal aus und melde dich an.",
        Msg.BASE_URL: "Basis-URL:",
        Msg.MODEL: "Modell:",
        Msg.API_KEY: "API-Schlüssel:",
        Msg.POLISH_LANGUAGE: "Poliersprache:",
        Msg.INTERFACE_LANGUAGE: "Oberflächensprache:",
        Msg.OUTPUT_LANGUAGE_TOOLTIP: "Der verfeinerte Text wird in dieser Sprache verfasst.\nEingaben in jeder Sprache werden in sie übersetzt.",
        Msg.RUN_AT_STARTUP: "Beim Windows-Start ausführen",
        Msg.HUMAN_TYPE: "Beim Anwenden wie ein Mensch tippen",
        Msg.HUMAN_TYPE_TOOLTIP: "Verwenden tippt das Ergebnis Buchstabe für Buchstabe, mit ungleichmäßigen Pausen\nund gelegentlichen korrigierten Tippfehlern, statt es auf einmal einzufügen.\nEin Wechsel in ein anderes Fenster während des Tippens bricht es ab.",
        Msg.TYPING_SPEED: "Tippgeschwindigkeit:",
        Msg.TYPING_SPEED_NORMAL: "Normal",
        Msg.TYPING_SPEED_FAST: "Schnell",
        Msg.TYPING_SPEED_SUPER_FAST: "Sehr schnell",
        Msg.HUMAN_WRITTEN: "Menschlich wirkende Ausgabe",
        Msg.HUMAN_WRITTEN_TOOLTIP: "Ergebnisse lesen sich wie von einem Menschen getippt, nicht von KI geglättet:\nungleichmäßiger Rhythmus und einfache Wörter. Hin und wieder bleibt ein kleiner Flüchtigkeitsfehler\n(ein Tippfehler, ein fehlendes Komma) stehen; die meisten Ergebnisse haben keinen.",
        Msg.GOALS_TO_GENERATE: "Zu generierende Ziele",
        Msg.MINIMUM: "Minimum",
        Msg.DEFAULT: "Standard",
        Msg.ALL: "Alle",
        Msg.MORE_GOALS_DISCLAIMER: "Mehr Ziele = längere Generierungszeit.",
        Msg.TEST_CONNECTION: "Verbindung testen",
        Msg.SAVE: "Speichern",
        Msg.CANCEL: "Abbrechen",
        Msg.TESTING: "Test läuft…",
        Msg.MISSING_FIELD: "Fehlendes Feld",
        Msg.API_KEY_REQUIRED: "API-Schlüssel ist erforderlich.",
        Msg.MODEL_REQUIRED: "Modellname ist erforderlich.",
        Msg.NO_GOALS_SELECTED: "Keine Ziele ausgewählt",
        Msg.SELECT_AT_LEAST_ONE_GOAL: "Wähle mindestens ein Ziel aus.",
        Msg.RESTART_TO_APPLY_LANGUAGE: "Starte Grammar AI neu, um die neue Oberflächensprache anzuwenden.",
        Msg.RESTART_NOW: "Jetzt neu starten",
        Msg.RESTART_LATER: "Später neu starten",
        Msg.CONTEXT: "Kontext:",
        Msg.CONTEXT_TOOLTIP: "Beschreibe die Domäne oder Situation deines Textes\n(z. B. 'Kundensupport', 'technische Doku', 'Verkaufs-E-Mails').\nDas LLM folgt diesem Kontext strikt beim Verfeinern.",
        Msg.REFRESH: "Aktualisieren",
        Msg.PAGE_SIZE: "Seitengröße:",
        Msg.PREV: "Zurück",
        Msg.NEXT: "Weiter",
        Msg.PAGE_X_OF_Y: "Seite {cur} von {total}",
        Msg.USED_AT: "Verwendet am",
        Msg.TONE: "Ton",
        Msg.GOAL: "Ziel",
        Msg.POLISHED_TEXT: "Verfeinerter Text",
        Msg.HISTORY_ENTRY: "Verlaufseintrag",
        Msg.ID: "ID",
        Msg.POLISH: "Polieren",
        Msg.TRANSLATE: "Übersetzen",
        Msg.TRANSLATE_ACTION: "Übersetzen",
        Msg.TRANSLATED_TEXT: "Übersetzter Text",
        Msg.TRANSLATING: "Übersetzen…",
        Msg.TRANSLATION_READY: "Übersetzung bereit",
        Msg.ENTER_TEXT_TO_TRANSLATE: "Text zum Übersetzen eingeben oder einfügen.",
        Msg.TRANSLATE_LANGUAGE: "Übersetzungssprache:",
    },
    "ja": {
        Msg.CLEAR: "クリア",
        Msg.STOP: "停止",
        Msg.SETTINGS: "設定",
        Msg.ORIGINAL_TEXT: "元のテキスト",
        Msg.TONE_LABEL: "トーン:",
        Msg.POLISHED_VERSIONS: "推敲されたバージョン",
        Msg.USE: "使用",
        Msg.COPY: "コピー",
        Msg.COPIED_EXCL: "コピーしました!",
        Msg.ERR_AUTH: "プロバイダーがAPIキーを拒否しました。設定でキーを確認してください。",
        Msg.ERR_NOT_FOUND: "モデルまたはエンドポイントが見つかりません。設定でモデル名とベースURLを確認してください。",
        Msg.ERR_RATE_LIMIT: "プロバイダーのレート制限に達しました。しばらく待ってからもう一度お試しください。",
        Msg.ERR_CONNECTION: "プロバイダーに接続できません。ベースURLとインターネット接続を確認してください。",
        Msg.ERR_BAD_RESPONSE: "モデルの応答を読み取れませんでした。もう一度試すか、別のモデルを使用してください。",
        Msg.POLISHING: "推敲中…",
        Msg.POLISHING_PROGRESS: "推敲中… ({received}/{total})",
        Msg.POLISHED_READY: "推敲されたバージョンが準備できました",
        Msg.ERROR: "エラー",
        Msg.COPIED_TO_CLIPBOARD: "クリップボードにコピーしました ({tone} / {goal})",
        Msg.PASTED: "貼り付けました ({tone} / {goal})",
        Msg.TYPING_INTERRUPTED: "入力が中断されました - 全文をクリップボードにコピーしました",
        Msg.COPIED: "コピーしました ({tone} / {goal})",
        Msg.EMPTY: "空",
        Msg.ENTER_OR_PASTE: "推敲するテキストを入力または貼り付けてください。",
        Msg.NO_API_KEY: "APIキーがありません",
        Msg.CONFIGURE_API_KEY: "先に設定でAPIキーを構成してください。",
        Msg.LLM_ERROR: "LLMエラー",
        Msg.LLM_ERROR_BODY: "LLMの呼び出し中にエラーが発生しました:",
        Msg.OPEN_LOG: "ログを開く",
        Msg.CLOSE: "閉じる",
        Msg.COULD_NOT_OPEN_LOG: "ログファイルを開けませんでした:\n{error}",
        Msg.UPDATE_NOW: "今すぐ更新",
        Msg.UPDATE_AVAILABLE: "アップデート v{version} が利用可能です",
        Msg.MAIN: "メイン",
        Msg.HISTORY: "履歴",
        Msg.OPEN: "開く",
        Msg.QUIT: "終了",
        Msg.AUTH_METHOD: "LLM認証:",
        Msg.AUTH_API_KEY: "LLM APIキー方式",
        Msg.AUTH_CLAUDE_LOCAL: "ローカルClaude方式",
        Msg.CLAUDE_MODEL: "Claudeモデル:",
        Msg.CLAUDE_LOCAL_HINT: "このPCにインストールされ、サインイン済みのClaude Code CLIを使用します。",
        Msg.CLAUDE_MODEL_HAIKU: "最速。日常的な文章の推敲と翻訳に最適です。",
        Msg.CLAUDE_MODEL_SONNET: "速度と品質のバランス型。",
        Msg.CLAUDE_MODEL_OPUS: "最も高性能ですが、最も低速です。微妙なニュアンスや長文向け。",
        Msg.ERR_CLAUDE_NOT_FOUND: "Claude Codeが見つかりません。claude.ai/codeからインストールし、ターミナルでclaudeを一度実行してサインインしてください。",
        Msg.ERR_CLAUDE_AUTH: "Claude Codeにサインインしていません。ターミナルでclaudeを実行してサインインしてください。",
        Msg.BASE_URL: "ベースURL:",
        Msg.MODEL: "モデル:",
        Msg.API_KEY: "APIキー:",
        Msg.POLISH_LANGUAGE: "推敲言語:",
        Msg.INTERFACE_LANGUAGE: "インターフェース言語:",
        Msg.OUTPUT_LANGUAGE_TOOLTIP: "推敲されたテキストはこの言語で書かれます。\nどの言語の入力もこの言語に翻訳されます。",
        Msg.RUN_AT_STARTUP: "Windows起動時に実行",
        Msg.HUMAN_TYPE: "適用時に人間のように入力する",
        Msg.HUMAN_TYPE_TOOLTIP: "「使用」で結果を一度に貼り付ける代わりに、不規則な間隔で\n1文字ずつ入力し、ときどき打ち間違えて修正します。\n入力中に別のウィンドウへ切り替えると停止します。",
        Msg.TYPING_SPEED: "入力速度:",
        Msg.TYPING_SPEED_NORMAL: "標準",
        Msg.TYPING_SPEED_FAST: "速い",
        Msg.TYPING_SPEED_SUPER_FAST: "とても速い",
        Msg.HUMAN_WRITTEN: "人間が書いたような出力",
        Msg.HUMAN_WRITTEN_TOOLTIP: "結果がAIの推敲ではなく人が打った文章に見えるようにします:\n不揃いなリズムと平易な言葉で書きます。ごくまれに小さなミス\n(誤字、読点の抜けなど)が残りますが、ほとんどの結果にはありません。",
        Msg.GOALS_TO_GENERATE: "生成する目標",
        Msg.MINIMUM: "最小",
        Msg.DEFAULT: "デフォルト",
        Msg.ALL: "すべて",
        Msg.MORE_GOALS_DISCLAIMER: "目標が多いほど生成時間が長くなります。",
        Msg.TEST_CONNECTION: "接続をテスト",
        Msg.SAVE: "保存",
        Msg.CANCEL: "キャンセル",
        Msg.TESTING: "テスト中…",
        Msg.MISSING_FIELD: "未入力の項目",
        Msg.API_KEY_REQUIRED: "APIキーが必要です。",
        Msg.MODEL_REQUIRED: "モデル名が必要です。",
        Msg.NO_GOALS_SELECTED: "目標が選択されていません",
        Msg.SELECT_AT_LEAST_ONE_GOAL: "少なくとも1つの目標を選択してください。",
        Msg.RESTART_TO_APPLY_LANGUAGE: "新しいインターフェース言語を適用するにはGrammar AIを再起動してください。",
        Msg.RESTART_NOW: "今すぐ再起動",
        Msg.RESTART_LATER: "後で再起動",
        Msg.CONTEXT: "コンテキスト:",
        Msg.CONTEXT_TOOLTIP: "テキストのドメインや状況を説明してください\n(例: 'カスタマーサポート', '技術ドキュメント', '営業メール')。\nLLMは推敲時にこのコンテキストを厳守します。",
        Msg.REFRESH: "更新",
        Msg.PAGE_SIZE: "ページサイズ:",
        Msg.PREV: "前へ",
        Msg.NEXT: "次へ",
        Msg.PAGE_X_OF_Y: "{total}ページ中{cur}ページ",
        Msg.USED_AT: "使用日時",
        Msg.TONE: "トーン",
        Msg.GOAL: "目標",
        Msg.POLISHED_TEXT: "推敲されたテキスト",
        Msg.HISTORY_ENTRY: "履歴エントリ",
        Msg.ID: "ID",
        Msg.POLISH: "推敲",
        Msg.TRANSLATE: "翻訳",
        Msg.TRANSLATE_ACTION: "翻訳",
        Msg.TRANSLATED_TEXT: "翻訳テキスト",
        Msg.TRANSLATING: "翻訳中…",
        Msg.TRANSLATION_READY: "翻訳完了",
        Msg.ENTER_TEXT_TO_TRANSLATE: "翻訳するテキストを入力または貼り付けてください。",
        Msg.TRANSLATE_LANGUAGE: "翻訳言語:",
    },
    "ko": {
        Msg.CLEAR: "지우기",
        Msg.STOP: "중지",
        Msg.SETTINGS: "설정",
        Msg.ORIGINAL_TEXT: "원본 텍스트",
        Msg.TONE_LABEL: "톤:",
        Msg.POLISHED_VERSIONS: "다듬어진 버전",
        Msg.USE: "사용",
        Msg.COPY: "복사",
        Msg.COPIED_EXCL: "복사됨!",
        Msg.ERR_AUTH: "제공업체가 API 키를 거부했습니다. 설정에서 키를 확인하세요.",
        Msg.ERR_NOT_FOUND: "모델 또는 엔드포인트를 찾을 수 없습니다. 설정에서 모델 이름과 기본 URL을 확인하세요.",
        Msg.ERR_RATE_LIMIT: "제공업체의 사용 한도에 도달했습니다. 잠시 후 다시 시도하세요.",
        Msg.ERR_CONNECTION: "제공업체에 연결할 수 없습니다. 기본 URL과 인터넷 연결을 확인하세요.",
        Msg.ERR_BAD_RESPONSE: "모델의 응답을 읽을 수 없습니다. 다시 시도하거나 다른 모델을 사용하세요.",
        Msg.POLISHING: "다듬는 중…",
        Msg.POLISHING_PROGRESS: "다듬는 중… ({received}/{total})",
        Msg.POLISHED_READY: "다듬어진 버전 준비 완료",
        Msg.ERROR: "오류",
        Msg.COPIED_TO_CLIPBOARD: "클립보드에 복사됨 ({tone} / {goal})",
        Msg.PASTED: "붙여넣음 ({tone} / {goal})",
        Msg.TYPING_INTERRUPTED: "입력이 중단됨 - 전체 텍스트를 클립보드에 복사했습니다",
        Msg.COPIED: "복사됨 ({tone} / {goal})",
        Msg.EMPTY: "비어 있음",
        Msg.ENTER_OR_PASTE: "다듬을 텍스트를 입력하거나 붙여넣으세요.",
        Msg.NO_API_KEY: "API 키 없음",
        Msg.CONFIGURE_API_KEY: "먼저 설정에서 API 키를 구성하세요.",
        Msg.LLM_ERROR: "LLM 오류",
        Msg.LLM_ERROR_BODY: "LLM 호출 중 오류가 발생했습니다:",
        Msg.OPEN_LOG: "로그 열기",
        Msg.CLOSE: "닫기",
        Msg.COULD_NOT_OPEN_LOG: "로그 파일을 열 수 없습니다:\n{error}",
        Msg.UPDATE_NOW: "지금 업데이트",
        Msg.UPDATE_AVAILABLE: "업데이트 v{version} 사용 가능",
        Msg.MAIN: "메인",
        Msg.HISTORY: "기록",
        Msg.OPEN: "열기",
        Msg.QUIT: "종료",
        Msg.AUTH_METHOD: "LLM 인증:",
        Msg.AUTH_API_KEY: "LLM API 키 방식",
        Msg.AUTH_CLAUDE_LOCAL: "로컬 Claude 방식",
        Msg.CLAUDE_MODEL: "Claude 모델:",
        Msg.CLAUDE_LOCAL_HINT: "이 PC에 설치되어 로그인된 Claude Code CLI를 사용합니다.",
        Msg.CLAUDE_MODEL_HAIKU: "가장 빠름. 일상적인 다듬기와 번역에 적합합니다.",
        Msg.CLAUDE_MODEL_SONNET: "속도와 품질의 균형.",
        Msg.CLAUDE_MODEL_OPUS: "가장 뛰어나지만 가장 느림. 미묘하거나 긴 글에 적합합니다.",
        Msg.ERR_CLAUDE_NOT_FOUND: "Claude Code를 찾을 수 없습니다. claude.ai/code에서 설치한 뒤 터미널에서 claude를 한 번 실행해 로그인하세요.",
        Msg.ERR_CLAUDE_AUTH: "Claude Code에 로그인되어 있지 않습니다. 터미널에서 claude를 실행해 로그인하세요.",
        Msg.BASE_URL: "기본 URL:",
        Msg.MODEL: "모델:",
        Msg.API_KEY: "API 키:",
        Msg.POLISH_LANGUAGE: "다듬기 언어:",
        Msg.INTERFACE_LANGUAGE: "인터페이스 언어:",
        Msg.OUTPUT_LANGUAGE_TOOLTIP: "다듬어진 텍스트는 이 언어로 작성됩니다.\n어떤 언어의 입력도 이 언어로 번역됩니다.",
        Msg.RUN_AT_STARTUP: "Windows 시작 시 실행",
        Msg.HUMAN_TYPE: "적용할 때 사람처럼 입력",
        Msg.HUMAN_TYPE_TOOLTIP: "'사용' 시 결과를 한 번에 붙여넣는 대신 불규칙한 간격으로\n한 글자씩 입력하며, 가끔 오타를 내고 고칩니다.\n입력 중 다른 창으로 전환하면 중단됩니다.",
        Msg.TYPING_SPEED: "입력 속도:",
        Msg.TYPING_SPEED_NORMAL: "보통",
        Msg.TYPING_SPEED_FAST: "빠르게",
        Msg.TYPING_SPEED_SUPER_FAST: "매우 빠르게",
        Msg.HUMAN_WRITTEN: "사람이 쓴 것 같은 출력",
        Msg.HUMAN_WRITTEN_TOOLTIP: "결과가 AI가 다듬은 글이 아니라 사람이 직접 친 글처럼 읽힙니다:\n고르지 않은 리듬과 쉬운 단어로 씁니다. 아주 가끔 작은 실수\n(오타, 빠진 쉼표)가 남지만 대부분의 결과에는 없습니다.",
        Msg.GOALS_TO_GENERATE: "생성할 목표",
        Msg.MINIMUM: "최소",
        Msg.DEFAULT: "기본값",
        Msg.ALL: "전체",
        Msg.MORE_GOALS_DISCLAIMER: "목표가 많을수록 생성 시간이 길어집니다.",
        Msg.TEST_CONNECTION: "연결 테스트",
        Msg.SAVE: "저장",
        Msg.CANCEL: "취소",
        Msg.TESTING: "테스트 중…",
        Msg.MISSING_FIELD: "누락된 항목",
        Msg.API_KEY_REQUIRED: "API 키가 필요합니다.",
        Msg.MODEL_REQUIRED: "모델 이름이 필요합니다.",
        Msg.NO_GOALS_SELECTED: "선택된 목표 없음",
        Msg.SELECT_AT_LEAST_ONE_GOAL: "최소 한 개의 목표를 선택하세요.",
        Msg.RESTART_TO_APPLY_LANGUAGE: "새 인터페이스 언어를 적용하려면 Grammar AI를 다시 시작하세요.",
        Msg.RESTART_NOW: "지금 다시 시작",
        Msg.RESTART_LATER: "나중에 다시 시작",
        Msg.CONTEXT: "컨텍스트:",
        Msg.CONTEXT_TOOLTIP: "텍스트의 도메인이나 상황을 설명하세요\n(예: '고객 지원', '기술 문서', '영업 이메일').\nLLM은 다듬기 시 이 컨텍스트를 엄격히 따릅니다.",
        Msg.REFRESH: "새로 고침",
        Msg.PAGE_SIZE: "페이지 크기:",
        Msg.PREV: "이전",
        Msg.NEXT: "다음",
        Msg.PAGE_X_OF_Y: "{total} 중 {cur} 페이지",
        Msg.USED_AT: "사용 시각",
        Msg.TONE: "톤",
        Msg.GOAL: "목표",
        Msg.POLISHED_TEXT: "다듬어진 텍스트",
        Msg.HISTORY_ENTRY: "기록 항목",
        Msg.ID: "ID",
        Msg.POLISH: "다듬기",
        Msg.TRANSLATE: "번역",
        Msg.TRANSLATE_ACTION: "번역",
        Msg.TRANSLATED_TEXT: "번역된 텍스트",
        Msg.TRANSLATING: "번역 중…",
        Msg.TRANSLATION_READY: "번역 완료",
        Msg.ENTER_TEXT_TO_TRANSLATE: "번역할 텍스트를 입력하거나 붙여넣으세요.",
        Msg.TRANSLATE_LANGUAGE: "번역 언어:",
    },
}

# Tone display names keyed by Tone value. English falls back to value.capitalize().
_TONE_NAMES: dict[str, dict[Tone, str]] = {
    "es": {
        Tone.PROFESSIONAL: "Profesional",
        Tone.CASUAL: "Informal",
        Tone.CHATTING: "Charla",
        Tone.FORMAL: "Formal",
        Tone.FRIENDLY: "Amistoso",
        Tone.EMPATHETIC: "Empático",
        Tone.ASSERTIVE: "Asertivo",
        Tone.DIPLOMATIC: "Diplomático",
    },
    "fr": {
        Tone.PROFESSIONAL: "Professionnel",
        Tone.CASUAL: "Décontracté",
        Tone.CHATTING: "Discussion",
        Tone.FORMAL: "Formel",
        Tone.FRIENDLY: "Amical",
        Tone.EMPATHETIC: "Empathique",
        Tone.ASSERTIVE: "Affirmé",
        Tone.DIPLOMATIC: "Diplomatique",
    },
    "de": {
        Tone.PROFESSIONAL: "Professionell",
        Tone.CASUAL: "Locker",
        Tone.CHATTING: "Chat",
        Tone.FORMAL: "Förmlich",
        Tone.FRIENDLY: "Freundlich",
        Tone.EMPATHETIC: "Empathisch",
        Tone.ASSERTIVE: "Bestimmt",
        Tone.DIPLOMATIC: "Diplomatisch",
    },
    "ja": {
        Tone.PROFESSIONAL: "プロフェッショナル",
        Tone.CASUAL: "カジュアル",
        Tone.CHATTING: "チャット",
        Tone.FORMAL: "フォーマル",
        Tone.FRIENDLY: "フレンドリー",
        Tone.EMPATHETIC: "共感的",
        Tone.ASSERTIVE: "断定的",
        Tone.DIPLOMATIC: "外交的",
    },
    "ko": {
        Tone.PROFESSIONAL: "전문적",
        Tone.CASUAL: "캐주얼",
        Tone.CHATTING: "채팅",
        Tone.FORMAL: "격식체",
        Tone.FRIENDLY: "친근함",
        Tone.EMPATHETIC: "공감적",
        Tone.ASSERTIVE: "단호함",
        Tone.DIPLOMATIC: "외교적",
    },
}

# Goal display names keyed by Goal value. English falls back to value.capitalize().
_GOAL_NAMES: dict[str, dict[Goal, str]] = {
    "es": {
        Goal.INFORM: "Informar",
        Goal.PERSUADE: "Persuadir",
        Goal.REASSURE: "Tranquilizar",
        Goal.MOTIVATE: "Motivar",
        Goal.CLARIFY: "Aclarar",
        Goal.APOLOGIZE: "Disculparse",
        Goal.REQUEST: "Solicitar",
        Goal.ACKNOWLEDGE: "Reconocer",
        Goal.ENGAGE: "Involucrar",
        Goal.REVIEW: "Revisar",
        Goal.CLEAN: "Depurar",
    },
    "fr": {
        Goal.INFORM: "Informer",
        Goal.PERSUADE: "Persuader",
        Goal.REASSURE: "Rassurer",
        Goal.MOTIVATE: "Motiver",
        Goal.CLARIFY: "Clarifier",
        Goal.APOLOGIZE: "S'excuser",
        Goal.REQUEST: "Demander",
        Goal.ACKNOWLEDGE: "Reconnaître",
        Goal.ENGAGE: "Engager",
        Goal.REVIEW: "Évaluer",
        Goal.CLEAN: "Épurer",
    },
    "de": {
        Goal.INFORM: "Informieren",
        Goal.PERSUADE: "Überzeugen",
        Goal.REASSURE: "Beruhigen",
        Goal.MOTIVATE: "Motivieren",
        Goal.CLARIFY: "Klären",
        Goal.APOLOGIZE: "Entschuldigen",
        Goal.REQUEST: "Anfragen",
        Goal.ACKNOWLEDGE: "Anerkennen",
        Goal.ENGAGE: "Einbinden",
        Goal.REVIEW: "Bewerten",
        Goal.CLEAN: "Bereinigen",
    },
    "ja": {
        Goal.INFORM: "情報提供",
        Goal.PERSUADE: "説得",
        Goal.REASSURE: "安心させる",
        Goal.MOTIVATE: "動機づけ",
        Goal.CLARIFY: "明確化",
        Goal.APOLOGIZE: "謝罪",
        Goal.REQUEST: "依頼",
        Goal.ACKNOWLEDGE: "承認",
        Goal.ENGAGE: "引き込む",
        Goal.REVIEW: "レビュー",
        Goal.CLEAN: "整理",
    },
    "ko": {
        Goal.INFORM: "정보 전달",
        Goal.PERSUADE: "설득",
        Goal.REASSURE: "안심",
        Goal.MOTIVATE: "동기 부여",
        Goal.CLARIFY: "명확화",
        Goal.APOLOGIZE: "사과",
        Goal.REQUEST: "요청",
        Goal.ACKNOWLEDGE: "인정",
        Goal.ENGAGE: "참여 유도",
        Goal.REVIEW: "검토",
        Goal.CLEAN: "정리",
    },
}


# Goal description (tooltip) text keyed by Goal value. English source lives in
# app.config.GOAL_DESCRIPTIONS and is used as the fallback.
_GOAL_DESCRIPTIONS: dict[str, dict[Goal, str]] = {
    "es": {
        Goal.INFORM: "Presentar los hechos de forma clara y objetiva",
        Goal.PERSUADE: "Convencer al lector de adoptar un punto de vista o actuar",
        Goal.REASSURE: "Calmar inquietudes y generar confianza",
        Goal.MOTIVATE: "Inspirar entusiasmo e impulsar la acción",
        Goal.CLARIFY: "Simplificar y hacer el significado inequívoco",
        Goal.APOLOGIZE: "Expresar arrepentimiento y asumir la responsabilidad",
        Goal.REQUEST: "Pedir cortésmente una acción o información",
        Goal.ACKNOWLEDGE: "Validar el punto, el esfuerzo o los sentimientos del lector",
        Goal.ENGAGE: "Hacer el texto más interesante y conversacional",
        Goal.REVIEW: "Evaluar críticamente con comentarios equilibrados y constructivos",
        Goal.CLEAN: "Eliminar el relleno y ceñirse al significado esencial",
    },
    "fr": {
        Goal.INFORM: "Présenter les faits de façon claire et objective",
        Goal.PERSUADE: "Convaincre le lecteur d'adopter un point de vue ou d'agir",
        Goal.REASSURE: "Apaiser les inquiétudes et instaurer la confiance",
        Goal.MOTIVATE: "Susciter l'enthousiasme et inciter à l'action",
        Goal.CLARIFY: "Simplifier et rendre le sens sans ambiguïté",
        Goal.APOLOGIZE: "Exprimer des regrets et assumer ses responsabilités",
        Goal.REQUEST: "Demander poliment une action ou une information",
        Goal.ACKNOWLEDGE: "Valider le point de vue, l'effort ou les sentiments du lecteur",
        Goal.ENGAGE: "Rendre le texte plus intéressant et conversationnel",
        Goal.REVIEW: "Évaluer de façon critique avec un retour équilibré et constructif",
        Goal.CLEAN: "Éliminer le superflu et resserrer sur l'essentiel",
    },
    "de": {
        Goal.INFORM: "Fakten klar und objektiv darstellen",
        Goal.PERSUADE: "Den Leser von einer Sichtweise überzeugen oder zum Handeln bewegen",
        Goal.REASSURE: "Bedenken zerstreuen und Vertrauen aufbauen",
        Goal.MOTIVATE: "Begeisterung wecken und zum Handeln antreiben",
        Goal.CLARIFY: "Vereinfachen und die Bedeutung eindeutig machen",
        Goal.APOLOGIZE: "Bedauern ausdrücken und Verantwortung übernehmen",
        Goal.REQUEST: "Höflich um eine Handlung oder Information bitten",
        Goal.ACKNOWLEDGE: "Den Standpunkt, die Mühe oder die Gefühle des Lesers anerkennen",
        Goal.ENGAGE: "Den Text interessanter und gesprächiger gestalten",
        Goal.REVIEW: "Kritisch mit ausgewogenem, konstruktivem Feedback bewerten",
        Goal.CLEAN: "Überflüssiges entfernen und auf das Wesentliche straffen",
    },
    "ja": {
        Goal.INFORM: "事実を明確かつ客観的に伝える",
        Goal.PERSUADE: "読者に考えを受け入れさせ、行動を促す",
        Goal.REASSURE: "不安を和らげ、信頼を築く",
        Goal.MOTIVATE: "熱意を引き出し、行動を促す",
        Goal.CLARIFY: "簡潔にして意味を明確にする",
        Goal.APOLOGIZE: "遺憾の意を表し、責任を負う",
        Goal.REQUEST: "行動や情報を丁寧に依頼する",
        Goal.ACKNOWLEDGE: "読者の主張、努力、感情を認める",
        Goal.ENGAGE: "文章をより面白く会話的にする",
        Goal.REVIEW: "バランスの取れた建設的なフィードバックで批評する",
        Goal.CLEAN: "無駄を省き、本質的な意味に引き締める",
    },
    "ko": {
        Goal.INFORM: "사실을 명확하고 객관적으로 전달",
        Goal.PERSUADE: "독자가 관점을 받아들이거나 행동하도록 설득",
        Goal.REASSURE: "우려를 가라앉히고 신뢰를 형성",
        Goal.MOTIVATE: "열정을 불러일으키고 행동을 유도",
        Goal.CLARIFY: "단순화하여 의미를 명확하게",
        Goal.APOLOGIZE: "유감을 표하고 책임을 짐",
        Goal.REQUEST: "행동이나 정보를 정중하게 요청",
        Goal.ACKNOWLEDGE: "독자의 주장, 노력, 감정을 인정",
        Goal.ENGAGE: "글을 더 흥미롭고 대화체로 만듦",
        Goal.REVIEW: "균형 잡힌 건설적인 피드백으로 비평",
        Goal.CLEAN: "군더더기를 없애고 핵심 의미로 다듬음",
    },
}


def set_language(code: str) -> None:
    global _current
    _current = code or DEFAULT_LANGUAGE


def get_language() -> str:
    return _current


def t(key: Msg) -> str:
    """Return the translation for `key` in the active language, or its English value."""
    return _TRANSLATIONS.get(_current, {}).get(key, key.value)


def tone_name(tone: Tone) -> str:
    return _TONE_NAMES.get(_current, {}).get(tone, tone.capitalize())


def goal_name(goal: Goal) -> str:
    return _GOAL_NAMES.get(_current, {}).get(goal, goal.capitalize())


def goal_description(goal: Goal) -> str:
    """Localized tooltip description for a goal; falls back to the English source."""
    localized = _GOAL_DESCRIPTIONS.get(_current, {}).get(goal)
    if localized is not None:
        return localized
    return _EN_GOAL_DESCRIPTIONS.get(goal, "")
