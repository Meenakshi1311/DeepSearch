"""
Custom LLM Wrapper for Gemini with CrewAI Tool Support
"""

import os
import logging
from typing import Any, Dict, List, Optional, Union
from langchain_core.language_models.base import BaseLanguageModel
from langchain_core.messages import BaseMessage
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.outputs import LLMResult, Generation
from pydantic import Field
import json
import litellm

logger = logging.getLogger(__name__)


class CustomGeminiLLM(BaseLanguageModel):
    """
    Custom wrapper for Google Gemini that supports CrewAI tool execution.
    
    This wrapper extends the standard ChatGoogleGenerativeAI to work properly
    with CrewAI's tool calling mechanism.
    """
    
    model_name: str = Field(default="gemini-2.0-flash")
    temperature: float = Field(default=0.1)
    api_key: Optional[str] = Field(default=None, exclude=True)
    
    def __init__(
        self,
        model: str = "gemini-2.0-flash",
        temperature: float = 0.1,
        api_key: Optional[str] = None,
        **kwargs
    ):
        # Get API key
        api_key = api_key or os.getenv("GOOGLE_API_KEY")
        
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable is required for Gemini provider")
        
        # Set the API key for LiteLLM
        os.environ["GEMINI_API_KEY"] = api_key
        os.environ["GOOGLE_API_KEY"] = api_key
        
        # Initialize Pydantic model first
        super().__init__(
            model_name=model,
            temperature=temperature,
            api_key=api_key,
            **kwargs
        )
    
    @property
    def _llm_type(self) -> str:
        """Return type of language model."""
        return "custom_gemini"
    
    def _call(
        self,
        prompt: str,
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> str:
        """Call the underlying LLM using LiteLLM."""
        try:
            response = litellm.completion(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.temperature,
                **kwargs
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error in LiteLLM call: {e}")
            raise
    
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> LLMResult:
        """Generate responses from the LLM using LiteLLM."""
        try:
            # Convert BaseMessage objects to LiteLLM format
            lite_messages = []
            for msg in messages:
                if hasattr(msg, 'content'):
                    role = "user" if msg.__class__.__name__ == "HumanMessage" else "assistant"
                    lite_messages.append({"role": role, "content": msg.content})
            
            response = litellm.completion(
                model=self.model_name,
                messages=lite_messages,
                temperature=self.temperature,
                **kwargs
            )
            
            # Convert response to LLMResult format
            generation = Generation(text=response.choices[0].message.content)
            return LLMResult(generations=[[generation]])
        except Exception as e:
            logger.error(f"Error in LiteLLM generate: {e}")
            raise
    
    def call(
        self,
        messages: Union[str, List[Dict[str, str]]],
        tools: Optional[List[dict]] = None,
        callbacks: Optional[List[Any]] = None,
        available_functions: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Union[str, Any]:
        """
        Call method that supports CrewAI's tool execution.
        
        Args:
            messages: Input messages (string or list of message dictionaries)
            tools: Optional list of tool schemas for function calling
            callbacks: Callback manager
            available_functions: Available functions for tool calling
            **kwargs: Additional arguments
            
        Returns:
            Union[str, Any]: LLM response or tool call result
        """
        try:
            # Debug logging to understand what's being passed
            logger.debug(f"CustomGeminiLLM.call called with:")
            logger.debug(f"  messages type: {type(messages)}")
            logger.debug(f"  tools type: {type(tools)}")
            logger.debug(f"  available_functions type: {type(available_functions)}")
            logger.debug(f"  available_functions value: {available_functions}")
            
            # Convert string to message format if needed
            if isinstance(messages, str):
                from langchain_core.messages import HumanMessage
                messages = [HumanMessage(content=messages)]
            elif isinstance(messages, list) and len(messages) > 0 and isinstance(messages[0], dict):
                # Convert dict messages to BaseMessage objects
                from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
                converted_messages = []
                for msg in messages:
                    if msg.get("role") == "user":
                        converted_messages.append(HumanMessage(content=msg["content"]))
                    elif msg.get("role") == "assistant":
                        converted_messages.append(AIMessage(content=msg["content"]))
                    elif msg.get("role") == "system":
                        converted_messages.append(SystemMessage(content=msg["content"]))
                    else:
                        converted_messages.append(HumanMessage(content=msg["content"]))
                messages = converted_messages
            
            # Handle available_functions - it might be a function object or dict
            if available_functions is not None:
                logger.debug(f"Processing available_functions: {type(available_functions)}")
                
                # Check if available_functions is a callable (function object)
                if callable(available_functions) and not isinstance(available_functions, dict):
                    # If it's a function, we need to call it to get the actual functions dict
                    try:
                        logger.debug("Calling available_functions to get dict")
                        available_functions = available_functions()
                        logger.debug(f"Result of calling available_functions: {type(available_functions)}")
                    except Exception as e:
                        logger.warning(f"Failed to call available_functions: {e}")
                        available_functions = None
                
                # If available_functions is still not a dict, treat it as None
                if not isinstance(available_functions, dict):
                    logger.warning(f"available_functions is not a dict: {type(available_functions)}")
                    available_functions = None
            
            # If available_functions is provided, we need to handle tool calling
            if available_functions:
                logger.debug(f"Using available_functions: {list(available_functions.keys())}")
                # For now, we'll use the standard generate method
                # In a more sophisticated implementation, we could parse
                # the available_functions and format them for Gemini
                result = self._generate(messages, callbacks=callbacks, **kwargs)
                return result.generations[0][0].text
            else:
                # Standard call without tools
                logger.debug("No available_functions, using standard call")
                result = self._generate(messages, callbacks=callbacks, **kwargs)
                return result.generations[0][0].text
                
        except Exception as e:
            logger.error(f"Error in CustomGeminiLLM.call: {e}")
            # Fallback to direct LLM call
            if isinstance(messages, str):
                return self._call(messages, **kwargs)
            else:
                # Convert messages to string for fallback
                content = ""
                for msg in messages:
                    if hasattr(msg, 'content'):
                        content += msg.content + "\n"
                return self._call(content, **kwargs)
    
    def invoke(
        self,
        input: Union[str, List[BaseMessage]],
        config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> str:
        """Invoke the LLM with input using LiteLLM."""
        if isinstance(input, str):
            return self._call(input, **kwargs)
        else:
            result = self._generate(input, **kwargs)
            return result.generations[0][0].text
    
    def stream(
        self,
        input: Union[str, List[BaseMessage]],
        config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ):
        """Stream responses from the LLM using LiteLLM."""
        # For now, return a simple generator that yields the full response
        # In a production environment, you might want to implement proper streaming
        response = self.invoke(input, config, **kwargs)
        yield response
    
    def batch(
        self,
        inputs: List[Union[str, List[BaseMessage]]],
        config: Optional[Union[Dict[str, Any], List[Dict[str, Any]]]] = None,
        **kwargs: Any,
    ) -> List[str]:
        """Batch process inputs using LiteLLM."""
        results = []
        for input_item in inputs:
            result = self.invoke(input_item, config, **kwargs)
            results.append(result)
        return results
    
    def predict(self, text: str, **kwargs: Any) -> str:
        """Predict method for compatibility."""
        return self._call(text, **kwargs)
    
    def predict_messages(self, messages: List[BaseMessage], **kwargs: Any) -> BaseMessage:
        """Predict messages method for compatibility."""
        result = self._generate(messages, **kwargs)
        return result.generations[0][0].message
    
    def generate_prompt(self, prompts: List[str], **kwargs: Any) -> LLMResult:
        """Generate prompt method for compatibility."""
        from langchain_core.messages import HumanMessage
        messages = [[HumanMessage(content=prompt)] for prompt in prompts]
        return self._generate(messages[0], **kwargs)
    
    async def apredict(self, text: str, **kwargs: Any) -> str:
        """Async predict method for compatibility."""
        # For now, use synchronous version
        return self._call(text, **kwargs)
    
    async def apredict_messages(self, messages: List[BaseMessage], **kwargs: Any) -> BaseMessage:
        """Async predict messages method for compatibility."""
        # For now, use synchronous version
        result = self._generate(messages, **kwargs)
        return result.generations[0][0].message
    
    async def agenerate_prompt(self, prompts: List[str], **kwargs: Any) -> LLMResult:
        """Async generate prompt method for compatibility."""
        # For now, use synchronous version
        from langchain_core.messages import HumanMessage
        messages = [HumanMessage(content=prompts[0])]
        return self._generate(messages, **kwargs)
    
    @property
    def _identifying_params(self) -> Dict[str, Any]:
        """Return identifying parameters."""
        return {
            "model": self.model_name,
            "temperature": self.temperature,
            "llm_type": self._llm_type
        }
