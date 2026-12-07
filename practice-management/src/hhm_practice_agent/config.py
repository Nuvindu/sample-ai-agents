"""Settings: a profile from the config file, then the environment over it.

The config file, config.example.toml, names each profile's engine endpoint and the environment
variables that hold its credential, never the credential itself. Without a file, the local profile's
values apply: the default endpoint, and CONTEXT_ENGINE_API_KEY or HHM_PRACTICE_MANAGEMENT_TOKEN.
"""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CONFIG = Path("~/.config/hhm-agent/config.toml")
DEFAULT_MCP_URL = "http://127.0.0.1:8001/v1/mcp"
# Where a profile names its credential, the variable read without one, and how it's sent. A profile that
# names neither tries both, the API key first.
CREDENTIALS = (("api_key_env", "CONTEXT_ENGINE_API_KEY", "X-API-Key", "{}"),
               ("token_env", "HHM_PRACTICE_MANAGEMENT_TOKEN", "Authorization", "Bearer {}"))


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


def _env(name):
    return os.environ.get(name, "").strip() or None


def load(config_path=None, profile=None):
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

    named = [(chosen[key], header, form) for key, _, header, form in CREDENTIALS if key in chosen] \
        or [(variable, header, form) for _, variable, header, form in CREDENTIALS]
    for variable, header, form in named:
        if value := _env(variable):
            return Settings(path=path, profile=name,
                            mcp_url=_env("CONTEXT_ENGINE_MCP_URL") or chosen.get("mcp_url") or DEFAULT_MCP_URL,
                            headers={header: form.format(value)}, credential=variable)
    raise ConfigError("Set " + " or ".join(v for v, _, _ in named) + " to the engine credential for profile "
                      f"'{name}': the agent's token, or the API key of an engine behind the API Platform gateway.")
