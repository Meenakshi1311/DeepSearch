"""
LLM Factory for Financial Analysis System
Supports multiple AI providers: OpenAI and Google Gemini
"""

import os
from typing import Optional, Union
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.language_models.base import BaseLanguageModel
from crewai import LLM
from custom_llm_wrapper import CustomGeminiLLM

load_dotenv()

class LLMFactory:
    """Factory class for creating LLM instances from different providers."""
    
    SUPPORTED_PROVIDERS = ["openai", "gemini"]
    
    @staticmethod
    def create_llm(
        provider: str = None,
        model: str = None,
        temperature: float = 0.1,
        **kwargs
    ) -> BaseLanguageModel:
        """
        Create an LLM instance based on the specified provider.
        
        Args:
            provider: The AI provider to use ('openai' or 'gemini')
            model: The specific model to use (optional, will use defaults)
            temperature: The temperature setting for the model
            **kwargs: Additional parameters for the LLM
            
        Returns:
            BaseLanguageModel: An instance of the specified LLM
            
        Raises:
            ValueError: If provider is not supported or API key is missing
        """
        if provider is None:
            provider = os.getenv("DEFAULT_AI_PROVIDER", "openai")
        
        provider = provider.lower()
        
        if provider not in LLMFactory.SUPPORTED_PROVIDERS:
            raise ValueError(f"Unsupported provider: {provider}. Supported providers: {LLMFactory.SUPPORTED_PROVIDERS}")
        
        if provider == "openai":
            return LLMFactory._create_openai_llm(model, temperature, **kwargs)
        elif provider == "gemini":
            return LLMFactory._create_gemini_llm(model, temperature, **kwargs)
    
    @staticmethod
    def _create_openai_llm(model: str = None, temperature: float = 0.1, **kwargs) -> ChatOpenAI:
        """Create an OpenAI LLM instance."""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required for OpenAI provider")
        
        if model is None:
            model = "gpt-4o"
        
        return ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key,
            **kwargs
        )
    
    @staticmethod
    def _create_gemini_llm(model: str = None, temperature: float = 0.1, **kwargs) -> CustomGeminiLLM:
        """Create a Google Gemini LLM instance using custom wrapper for tool execution."""
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable is required for Gemini provider")
        
        if model is None:
            model = "gemini-2.0-flash"
        
        # Ensure model name uses Google AI Studio format (not Vertex AI)
        if not model.startswith("gemini/"):
            model = f"gemini/{model}"
        
        # Use custom wrapper with Google AI Studio model naming
        return CustomGeminiLLM(
            model=model,
            temperature=temperature,
            api_key=api_key,
            **kwargs
        )
    
    @staticmethod
    def get_available_models(provider: str) -> list:
        """
        Get list of available models for a specific provider.
        
        Args:
            provider: The AI provider ('openai' or 'gemini')
            
        Returns:
            list: List of available model names
        """
        provider = provider.lower()
        
        if provider == "openai":
            return [
                "gpt-4o",
                "gpt-4o-mini",
                "gpt-4-turbo",
                "gpt-4",
                "gpt-3.5-turbo"
            ]
        elif provider == "gemini":
            return [
                "gemini/gemini-2.5-flash",
                "gemini/gemini-2.0-flash",
                "gemini/gemini-2.0-pro",
                "gemini/gemini-1.5-pro",
                "gemini/gemini-1.5-flash"
            ]
        else:
            return []
    
    @staticmethod
    def validate_provider_config(provider: str) -> bool:
        """
        Validate that the provider configuration is complete.
        
        Args:
            provider: The AI provider to validate
            
        Returns:
            bool: True if configuration is valid, False otherwise
        """
        provider = provider.lower()
        
        if provider == "openai":
            return bool(os.getenv("OPENAI_API_KEY"))
        elif provider == "gemini":
            return bool(os.getenv("GOOGLE_API_KEY"))
        
        return False


# Convenience function for backward compatibility
def create_llm(provider: str = None, **kwargs) -> BaseLanguageModel:
    """Convenience function to create an LLM instance."""
    return LLMFactory.create_llm(provider=provider, **kwargs)
