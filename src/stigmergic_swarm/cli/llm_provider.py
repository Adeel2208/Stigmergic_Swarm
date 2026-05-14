"""
LLM Provider Abstraction — Support for Gemini API and Ollama.

This module provides a unified interface for different LLM providers,
allowing users to choose between cloud-based (Gemini) and local (Ollama) models.
"""

from __future__ import annotations

import asyncio
import os
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class LLMProviderType(Enum):
    """Supported LLM provider types."""
    GEMINI = "gemini"
    OLLAMA = "ollama"


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Generate text from the LLM."""
        ...
    
    @abstractmethod
    async def check_availability(self) -> bool:
        """Check if the provider is available and configured."""
        ...
    
    @abstractmethod
    def get_model_name(self) -> str:
        """Get the current model name."""
        ...


class GeminiProvider(LLMProvider):
    """Gemini API provider (cloud-based)."""
    
    def __init__(self, api_key: str | None = None, model: str = "gemini-2.0-flash-exp"):
        self.api_key = api_key or os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        self.model = model
        self._client = None
    
    async def generate(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Generate text using Gemini API."""
        try:
            import google.generativeai as genai
            
            if not self.api_key:
                raise ValueError("Gemini API key not configured")
            
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(
                model_name=self.model,
                system_instruction=system,
                generation_config=genai.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
            )
            
            response = await asyncio.to_thread(model.generate_content, prompt)
            return response.text or ""
        
        except ImportError:
            raise RuntimeError("google-generativeai not installed. Run: pip install google-generativeai")
        except Exception as exc:
            logger.error("gemini.generate_error", error=str(exc))
            raise
    
    async def check_availability(self) -> bool:
        """Check if Gemini API is available."""
        try:
            import google.generativeai as genai
            
            if not self.api_key:
                return False
            
            # Try a simple API call
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(model_name=self.model)
            await asyncio.to_thread(model.generate_content, "test")
            return True
        
        except ImportError:
            return False
        except Exception as exc:
            logger.warning("gemini.availability_check_failed", error=str(exc))
            return False
    
    def get_model_name(self) -> str:
        return self.model


class OllamaProvider(LLMProvider):
    """Ollama provider (local models)."""
    
    def __init__(self, model: str = "llama3.2", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
    
    async def generate(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Generate text using Ollama."""
        try:
            import httpx
            
            async with httpx.AsyncClient(timeout=120.0) as client:
                payload = {
                    "model": self.model,
                    "prompt": prompt,
                    "system": system,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens,
                    },
                }
                
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                )
                response.raise_for_status()
                
                data = response.json()
                return data.get("response", "")
        
        except ImportError:
            raise RuntimeError("httpx not installed. Run: pip install httpx")
        except Exception as exc:
            logger.error("ollama.generate_error", error=str(exc))
            raise
    
    async def check_availability(self) -> bool:
        """Check if Ollama is available."""
        try:
            import httpx
            
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                
                # Check if our model is available
                data = response.json()
                models = [m["name"] for m in data.get("models", [])]
                return self.model in models or any(self.model in m for m in models)
        
        except ImportError:
            return False
        except Exception as exc:
            logger.warning("ollama.availability_check_failed", error=str(exc))
            return False
    
    def get_model_name(self) -> str:
        return self.model


class LLMProviderFactory:
    """Factory for creating LLM providers."""
    
    @staticmethod
    def create(provider_type: LLMProviderType, **kwargs) -> LLMProvider:
        """Create an LLM provider instance.
        
        Args:
            provider_type: Type of provider to create
            **kwargs: Provider-specific configuration
        
        Returns:
            LLMProvider instance
        """
        if provider_type == LLMProviderType.GEMINI:
            return GeminiProvider(
                api_key=kwargs.get("api_key"),
                model=kwargs.get("model", "gemini-2.0-flash-exp"),
            )
        elif provider_type == LLMProviderType.OLLAMA:
            return OllamaProvider(
                model=kwargs.get("model", "llama3.2"),
                base_url=kwargs.get("base_url", "http://localhost:11434"),
            )
        else:
            raise ValueError(f"Unknown provider type: {provider_type}")
    
    @staticmethod
    async def auto_detect() -> tuple[LLMProviderType, LLMProvider] | None:
        """Auto-detect available LLM provider.
        
        Returns:
            Tuple of (provider_type, provider) if found, None otherwise
        """
        # Try Gemini first (if API key is set)
        gemini_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        if gemini_key:
            provider = GeminiProvider(api_key=gemini_key)
            if await provider.check_availability():
                logger.info("llm.auto_detected", provider="gemini")
                return (LLMProviderType.GEMINI, provider)
        
        # Try Ollama
        ollama = OllamaProvider()
        if await ollama.check_availability():
            logger.info("llm.auto_detected", provider="ollama")
            return (LLMProviderType.OLLAMA, ollama)
        
        logger.warning("llm.no_provider_detected")
        return None


def inject_provider_into_agent(agent: Any, provider: LLMProvider) -> None:
    """Inject LLM provider into an agent.
    
    This replaces the agent's _call_llm method with one that uses the provider.
    
    Args:
        agent: StigmergicAgent instance
        provider: LLMProvider instance
    """
    async def _call_llm_with_provider(
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Call LLM using injected provider."""
        response = await provider.generate(
            prompt=prompt,
            system=system or agent.system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        
        # Update agent stats
        agent._total_calls += 1
        agent._total_tokens_used += len(response.split()) * 2
        
        return response
    
    # Replace the method
    agent._call_llm = _call_llm_with_provider
    agent.model = provider.get_model_name()
    
    logger.debug("llm.provider_injected", agent=agent.name, model=provider.get_model_name())
