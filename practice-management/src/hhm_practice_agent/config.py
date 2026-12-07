"""Settings: a profile from the config file, then the environment over it, then the command line.

The config file names the engine's endpoint and the model, and the environment variables that hold
their secrets, never the secrets themselves:

    default_profile = "local"

    [profiles.local]
    mcp_url = "http://127.0.0.1:8001/v1/mcp"
    token_env = "HHM_PRACTICE_MANAGEMENT_TOKEN"

    [profiles.cloud]
    mcp_url = "https://<engine host>/v1/mcp"
    api_key_env = "CONTEXT_ENGINE_API_KEY"

    [model]
    name = "gpt-5-mini"
    api_key_env = "OPENAI_API_KEY"
    # base_url = "https://<an OpenAI-compatible endpoint>/v1"

Without a file, the local profile's values apply, and the environment variables above are read.
"""

import os
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

DEFAULT_CONFIG = Path("~/.config/hhm-agent/config.toml")
DEFAULT_MCP_URL = "http://127.0.0.1:8001/v1/mcp"
DEFAULT_MODEL = "gpt-5-mini"
TOKEN_ENV, API_KEY_ENV, MODEL_KEY_ENV = "HHM_PRACTICE_MANAGEMENT_TOKEN", "CONTEXT_ENGINE_API_KEY", "OPENAI_API_KEY"


class ConfigError(Exception):
    """A setting is missing or wrong; the message says which, and how to set it."""


@dataclass
class Settings:
    path: Path
    profile: str
    mcp_url: str
    # The engine credential's header, and the variable it came from, for messages.
    headers: dict[str, str]
    credential: str
    model: str
    model_api_key: str | None
    model_key_env: str
    model_base_url: str | None
    today: date
    # Forces every search to run this way; otherwise the model picks, or the engine's default runs.
    search: str | None = None
    max_steps: int = 8

    def require_model(self):
        if not self.model_api_key:
            raise ConfigError(f"--agent needs {self.model_key_env}, the model provider's API key. "
                              "Leave out --agent to get the engine's own answer, which needs no model.")


def _env(name):
    return os.environ.get(name, "").strip() or None


def load(config_path=None, profile=None, today=None, search=None, model=None):
    path = Path(config_path or _env("HHM_AGENT_CONFIG") or DEFAULT_CONFIG).expanduser()
    data = {}
    if path.exists():
        try:
            data = tomllib.loads(path.read_text())
        except tomllib.TOMLDecodeError as e:
            raise ConfigError(f"{path} is not valid TOML: {e}") from e
    elif config_path:
        raise ConfigError(f"There is no config file at {path}.")
    profiles = data.get("profiles", {})
    name = profile or _env("HHM_AGENT_PROFILE") or data.get("default_profile") or "local"
    if name not in profiles and (profiles or profile):
        known = ", ".join(sorted(profiles)) or "none"
        raise ConfigError(f"There is no profile '{name}' in {path}; its profiles: {known}.")
    chosen = profiles.get(name, {})
    model_section = data.get("model", {})

    # A profile names the credential it uses; without one, an API key wins over the agent's token.
    named = [(chosen[k], header) for k, header in (("api_key_env", "X-API-Key"), ("token_env", "Authorization"))
             if k in chosen] or [(API_KEY_ENV, "X-API-Key"), (TOKEN_ENV, "Authorization")]
    for variable, header in named:
        if value := _env(variable):
            headers = {header: value if header == "X-API-Key" else f"Bearer {value}"}
            credential = variable
            break
    else:
        raise ConfigError("Set " + " or ".join(v for v, _ in named) + " to the engine credential for profile "
                          f"'{name}': the agent's token, or the API key of an engine behind the API Platform gateway.")

    model_key_env = model_section.get("api_key_env", MODEL_KEY_ENV)
    return Settings(
        path=path, profile=name,
        mcp_url=_env("CONTEXT_ENGINE_MCP_URL") or chosen.get("mcp_url") or DEFAULT_MCP_URL,
        headers=headers, credential=credential,
        model=model or _env("HHM_AGENT_MODEL") or model_section.get("name") or DEFAULT_MODEL,
        model_api_key=_env(model_key_env), model_key_env=model_key_env,
        model_base_url=_env("OPENAI_BASE_URL") or model_section.get("base_url"),
        today=today or date.today(), search=search,
        max_steps=int(model_section.get("max_steps", 8)),
    )
