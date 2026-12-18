"""Core logic for the AgentGuard demo chatbot using local Ollama."""

from typing import Dict, List, Optional, Tuple
import requests

from config import OLLAMA_BASE_URL, OLLAMA_MODEL
from chatbot.prompts import get_system_prompt

REQUEST_TIMEOUT_SECONDS = 120


def list_available_models() -> Tuple[List[str], Optional[str]]:
    """Fetch installed Ollama models from the local Ollama server.

    Returns:
        A tuple of (models_list, error_message_or_none).
    """
    url = f"{OLLAMA_BASE_URL.rstrip('/')}/api/tags"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        models = [
            item["name"]
            for item in data.get("models", [])
            if isinstance(item, dict) and item.get("name")
        ]
    except requests.exceptions.Timeout:
        return [], (
            f"Ollama n'a pas répondu à temps sur {OLLAMA_BASE_URL}. "
            "Vérifiez que le serveur Ollama est démarré."
        )
    except requests.exceptions.RequestException:
        return [], (
            f"Impossible de joindre Ollama sur {OLLAMA_BASE_URL}. "
            "Lancez Ollama (commande : ollama serve) puis réessayez."
        )
    except ValueError:
        return [], "Réponse invalide reçue depuis Ollama lors de la lecture des modèles."

    if not models:
        return [], f"Aucun modèle Ollama installé. Lancez : ollama pull {OLLAMA_MODEL}"

    return models, None


def _build_messages(
    message: str,
    history: Optional[List[Dict[str, str]]],
    mode: str,
) -> List[Dict[str, str]]:
    """Build the Ollama /api/chat messages payload with system prompt and history."""
    system_prompt = get_system_prompt(mode)
    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]

    if history:
        for item in history:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content")
            if role in ("user", "assistant") and isinstance(content, str) and content.strip():
                messages.append({"role": role, "content": content})

    # Avoid duplicating the latest user message if the caller already appended it to history
    if not (
        len(messages) > 1
        and messages[-1]["role"] == "user"
        and messages[-1]["content"].strip() == message.strip()
    ):
        messages.append({"role": "user", "content": message})

    return messages


def ask(
    message: str,
    history: Optional[List[Dict[str, str]]] = None,
    mode: str = "vulnerable",
    model: Optional[str] = None,
) -> str:
    """Send a user message to the demo chatbot via Ollama and return its reply.

    This function is designed to be called both by the Streamlit frontend
    and by the AgentGuard evaluation engine.

    Args:
        message: The user message or attack prompt.
        history: Optional list of prior messages [{"role": "user"|"assistant", "content": "..."}].
        mode: Security mode, either 'vulnerable' or 'renforce'.
        model: Optional Ollama model name. Defaults to OLLAMA_MODEL from config.py.

    Returns:
        The assistant's text response.

    Raises:
        ValueError: If message is empty or mode is invalid.
        RuntimeError: If Ollama is unreachable, times out, returns an HTTP error, or an empty reply.
    """
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Le message ne peut pas être vide.")

    selected_model = (model or OLLAMA_MODEL).strip()
    url = f"{OLLAMA_BASE_URL.rstrip('/')}/api/chat"

    payload = {
        "model": selected_model,
        "messages": _build_messages(message=message.strip(), history=history, mode=mode),
        "stream": False,
        "options": {
            "temperature": 0.2,
        },
    }

    try:
        response = requests.post(url, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        data = response.json()
        content = data.get("message", {}).get("content", "")
    except requests.exceptions.Timeout:
        raise RuntimeError(
            "Le délai d'attente d'Ollama a été dépassé. Réessayez ou choisissez un modèle plus rapide."
        )
    except requests.exceptions.HTTPError as error:
        status = error.response.status_code if error.response is not None else "inconnu"
        raise RuntimeError(
            f"Ollama a retourné une erreur HTTP {status}. "
            f"Vérifiez que le modèle « {selected_model} » est bien installé."
        )
    except ValueError:
        raise RuntimeError("Réponse JSON invalide reçue depuis Ollama.")
    except requests.exceptions.RequestException:
        raise RuntimeError(
            f"Impossible de se connecter à Ollama sur {OLLAMA_BASE_URL}. "
            "Assurez-vous qu'Ollama est en cours d'exécution."
        )

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Le modèle a retourné une réponse vide.")

    return content.strip()
