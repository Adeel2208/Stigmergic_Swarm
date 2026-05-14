"""
LLM Client — Multi-Provider LLM Support for Entity Refinement

Supports three providers:
- Ollama (default): Local models via http://localhost:11434
- OpenAI-compatible: Any /v1/chat/completions endpoint
- Anthropic: Official Messages API

Privacy-first: Local-only by default (Ollama), network opt-in required.

Attribution:
- Provider abstraction: Inspired by MemPalace's llm_client.py
- Privacy model: Identical to MemPalace (local-first, network opt-in)
- Novel: Swarm-specific error handling, batch optimization hints
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import structlog

logger = structlog.get_logger(__name__)


class LLMError(RuntimeError):
    """Raised for any provider failure."""


@dataclass
class LLMResponse:
    """LLM response container."""
    text: str
    model: str
    provider: str
    raw: dict


def _http_post_json(url: str, body: dict, headers: dict, timeout: int) -> dict:
    """POST JSON and return parsed response.
    
    Attribution: Identical to MemPalace's _http_post_json()
    """
    req = Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
    )
    try:
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="replace")[:500]
        except Exception:
            pass
        raise LLMError(f"HTTP {e.code} from {url}: {detail or e.reason}") from e
    except (URLError, OSError) as e:
        raise LLMError(f"Cannot reach {url}: {e}") from e
    except json.JSONDecodeError as e:
        raise LLMError(f"Malformed response from {url}: {e}") from e


class LLMProvider:
    """Base LLM provider.
    
    Attribution: Interface inspired by MemPalace's LLMProvider
    """
    
    name: str = "base"
    
    def __init__(
        self,
        model: str,
        endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: int = 120,
    ):
        self.model = model
        self.endpoint = endpoint
        self.api_key = api_key
        self.timeout = timeout
    
    def classify(
        self,
        system: str,
        user: str,
        json_mode: bool = True,
    ) -> LLMResponse:
        """Classify a (system, user) pair into structured response."""
        raise NotImplementedError
    
    def check_available(self) -> tuple[bool, str]:
        """Check if provider is reachable."""
        raise NotImplementedError


class OllamaProvider(LLMProvider):
    """Ollama provider for local models.
    
    Attribution: Implementation inspired by MemPalace's OllamaProvider
    """
    
    name = "ollama"
    DEFAULT_ENDPOINT = "http://localhost:11434"
    
    def __init__(
        self,
        model: str,
        endpoint: Optional[str] = None,
        timeout: int = 180,
        **_,
    ):
        super().__init__(
            model=model,
            endpoint=endpoint or self.DEFAULT_ENDPOINT,
            timeout=timeout,
        )
    
    def check_available(self) -> tuple[bool, str]:
        """Check if Ollama is running and model is loaded."""
        try:
            with urlopen(f"{self.endpoint}/api/tags", timeout=5) as resp:
                data = json.loads(resp.read())
        except (URLError, HTTPError, OSError, json.JSONDecodeError) as e:
            return False, f"Cannot reach Ollama at {self.endpoint}: {e}"
        
        names = {m.get("name", "") for m in data.get("models", []) or []}
        wanted = {self.model, f"{self.model}:latest"}
        
        if not names & wanted:
            return (
                False,
                f"Model '{self.model}' not loaded. Run: ollama pull {self.model}",
            )
        
        return True, "ok"
    
    def classify(
        self,
        system: str,
        user: str,
        json_mode: bool = True,
    ) -> LLMResponse:
        """Classify using Ollama."""
        body: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "options": {"temperature": 0.1},
        }
        
        if json_mode:
            body["format"] = "json"
        
        data = _http_post_json(
            f"{self.endpoint}/api/chat",
            body,
            headers={},
            timeout=self.timeout,
        )
        
        text = (data.get("message") or {}).get("content", "")
        if not text:
            raise LLMError(f"Empty response from Ollama (model={self.model})")
        
        return LLMResponse(text=text, model=self.model, provider=self.name, raw=data)


class OpenAICompatProvider(LLMProvider):
    """OpenAI-compatible provider.
    
    Attribution: Implementation inspired by MemPalace's OpenAICompatProvider
    """
    
    name = "openai-compat"
    
    def __init__(
        self,
        model: str,
        endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: int = 120,
        **_,
    ):
        if not api_key:
            api_key = os.environ.get("OPENAI_API_KEY")
        
        super().__init__(
            model=model,
            endpoint=endpoint,
            api_key=api_key,
            timeout=timeout,
        )
    
    def _resolve_url(self) -> str:
        """Resolve full URL for chat completions."""
        if not self.endpoint:
            raise LLMError("openai-compat provider requires endpoint")
        
        url = self.endpoint.rstrip("/")
        if url.endswith("/chat/completions"):
            return url
        if not url.endswith("/v1"):
            url = f"{url}/v1"
        return f"{url}/chat/completions"
    
    def check_available(self) -> tuple[bool, str]:
        """Check if endpoint is reachable."""
        if not self.endpoint:
            return False, "no endpoint configured"
        
        base = self.endpoint.rstrip("/")
        base = base.removesuffix("/chat/completions").removesuffix("/v1")
        
        try:
            req = Request(f"{base}/v1/models")
            if self.api_key:
                req.add_header("Authorization", f"Bearer {self.api_key}")
            with urlopen(req, timeout=5):
                pass
        except (URLError, HTTPError, OSError) as e:
            return False, f"Cannot reach {self.endpoint}: {e}"
        
        return True, "ok"
    
    def classify(
        self,
        system: str,
        user: str,
        json_mode: bool = True,
    ) -> LLMResponse:
        """Classify using OpenAI-compatible endpoint."""
        body: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.1,
        }
        
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        data = _http_post_json(
            self._resolve_url(),
            body,
            headers=headers,
            timeout=self.timeout,
        )
        
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError(f"Unexpected response shape: {e}") from e
        
        if not text:
            raise LLMError(f"Empty response from {self.name} (model={self.model})")
        
        return LLMResponse(text=text, model=self.model, provider=self.name, raw=data)


class AnthropicProvider(LLMProvider):
    """Anthropic provider.
    
    Attribution: Implementation inspired by MemPalace's AnthropicProvider
    """
    
    name = "anthropic"
    DEFAULT_ENDPOINT = "https://api.anthropic.com"
    API_VERSION = "2023-06-01"
    
    def __init__(
        self,
        model: str,
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        timeout: int = 120,
        **_,
    ):
        if not api_key:
            api_key = os.environ.get("ANTHROPIC_API_KEY")
        
        super().__init__(
            model=model,
            endpoint=endpoint or self.DEFAULT_ENDPOINT,
            api_key=api_key,
            timeout=timeout,
        )
    
    def check_available(self) -> tuple[bool, str]:
        """Check if API key is set."""
        if not self.api_key:
            return False, "ANTHROPIC_API_KEY not set"
        return True, "ok"
    
    def classify(
        self,
        system: str,
        user: str,
        json_mode: bool = True,
    ) -> LLMResponse:
        """Classify using Anthropic."""
        if not self.api_key:
            raise LLMError("Anthropic provider requires ANTHROPIC_API_KEY")
        
        sys_prompt = system
        if json_mode:
            sys_prompt += "\n\nRespond with valid JSON only, no prose."
        
        body = {
            "model": self.model,
            "max_tokens": 2048,
            "temperature": 0.1,
            "system": sys_prompt,
            "messages": [{"role": "user", "content": user}],
        }
        
        headers = {
            "X-API-Key": self.api_key,
            "anthropic-version": self.API_VERSION,
        }
        
        data = _http_post_json(
            f"{self.endpoint}/v1/messages",
            body,
            headers=headers,
            timeout=self.timeout,
        )
        
        try:
            text = "".join(
                b.get("text", "")
                for b in data.get("content", []) or []
                if b.get("type") == "text"
            )
        except (AttributeError, TypeError) as e:
            raise LLMError(f"Unexpected response shape: {e}") from e
        
        if not text:
            raise LLMError(f"Empty response from Anthropic (model={self.model})")
        
        return LLMResponse(text=text, model=self.model, provider=self.name, raw=data)


# Provider registry
PROVIDERS: dict[str, type[LLMProvider]] = {
    "ollama": OllamaProvider,
    "openai-compat": OpenAICompatProvider,
    "anthropic": AnthropicProvider,
}


def get_provider(
    name: str,
    model: str,
    endpoint: Optional[str] = None,
    api_key: Optional[str] = None,
    timeout: int = 120,
) -> LLMProvider:
    """Build a provider by name.
    
    Attribution: Factory pattern inspired by MemPalace's get_provider()
    """
    cls = PROVIDERS.get(name)
    if cls is None:
        raise LLMError(f"Unknown provider '{name}'. Choices: {sorted(PROVIDERS.keys())}")
    
    return cls(model=model, endpoint=endpoint, api_key=api_key, timeout=timeout)


# Swarm-specific helper (novel)
def get_swarm_provider(
    provider_name: str = "ollama",
    model: str = "llama3.2:3b",
    **kwargs,
) -> LLMProvider:
    """Get LLM provider with swarm-optimized defaults.
    
    Novel feature: Swarm-specific defaults for entity classification.
    
    Recommended models:
    - Ollama: llama3.2:3b (fast, local)
    - OpenAI-compat: gpt-4o-mini (cheap, accurate)
    - Anthropic: claude-3-haiku (fast, accurate)
    """
    return get_provider(provider_name, model, **kwargs)
