"""
Fix for CrewAI 0.130.0 tool execution with Gemini
"""
import sys
import types
from crewai.utilities import agent_utils


def patched_get_llm_response(
    llm,
    messages,
    callbacks,
    printer,
    available_functions=None,
):
    """Patched version that accepts available_functions parameter"""
    try:
        # Call the LLM with available_functions if provided
        if available_functions is not None:
            answer = llm.call(
                messages,
                callbacks=callbacks,
                available_functions=available_functions,
            )
        else:
            answer = llm.call(
                messages,
                callbacks=callbacks,
            )
    except Exception as e:
        printer.print(
            content=f"Error during LLM call: {e}",
            color="red",
        )
        raise e
    
    if not answer:
        printer.print(
            content="Received None or empty response from LLM call.",
            color="red",
        )
        raise ValueError("Invalid response from LLM call - None or empty.")

    return answer


def apply_fix():
    """Apply the fix to CrewAI"""
    # Replace the original function
    agent_utils.get_llm_response = patched_get_llm_response
    print("✅ CrewAI tool execution fix applied")


# Apply the fix automatically when this module is imported
apply_fix()
