import asyncio
import time
from rich import print
from langchain_core.messages import AIMessage


class TokenManager:
    # Set the RPM and TPM limits for each model
    # Note: These are example values based on your input.
    # Adjust them based on your exact API plan.
    MODEL_LIMITS = {
        "gemini-2.5-flash": {
            "tpm": 1_000_000,
            "rpm": 1000
        },
        "gemini-2.5-flash-lite": {
            "tpm": 4_000_000,
            "rpm": 4000
        },
        # Add any other models you use here
        "default": {
            "tpm": 1_000_000,
            "rpm": 1000
        }
    }

    def __init__(self, model_name: str = "default"):
        print("[bold yellow]TokenManager: Initializing instance...[/bold yellow]")
        self._current_tokens = 0
        self._current_requests = 0  # NEW: Request counter
        self._last_reset_time = time.time()
        self._token_lock = asyncio.Lock()

        # Get the limits for the specified model
        limits = self.MODEL_LIMITS.get(model_name, self.MODEL_LIMITS["default"])
        self._TPM_LIMIT = limits["tpm"]
        self._RPM_LIMIT = limits["rpm"]

        # Threshold for proactive throttling
        self._TPM_THRESHOLD = self._TPM_LIMIT * 0.9
        self._RPM_THRESHOLD = self._RPM_LIMIT * 0.9

    async def manage_tokens(self, output):
        """
        Manages the token and request count reactively after each API call.
        Handles both LangChain BaseMessage and Agent dictionaries.
        """
        async with self._token_lock:
            current_time = time.time()

            # Reset both counters if a minute has passed
            if current_time - self._last_reset_time >= 60:
                self._current_tokens = 0
                self._current_requests = 0
                self._last_reset_time = current_time

            tokens_to_add = 0
            model_name = "default"

            # Case 1: The output is an agent's dictionary
            if isinstance(output, dict) and 'messages' in output:
                # The final message is an AIMessage, get it from the list
                final_message = output.get("messages", [])[-1]

                if isinstance(final_message, AIMessage) and hasattr(final_message, 'usage_metadata'):
                    input_tokens = final_message.usage_metadata.get('input_tokens', 0)
                    output_tokens = final_message.usage_metadata.get('output_tokens', 0)
                    tokens_to_add = input_tokens + output_tokens

                # Get the model name from the final message's response metadata
                model_name = final_message.response_metadata.get('model_name', "default")

            # Case 2: The output is a direct AIMessage object
            elif isinstance(output, AIMessage):
                if hasattr(output, 'usage_metadata'):
                    input_tokens = output.usage_metadata.get('input_tokens', 0)
                    output_tokens = output.usage_metadata.get('output_tokens', 0)
                    tokens_to_add = input_tokens + output_tokens

                model_name = output.response_metadata.get('model_name', "default")

            self._current_tokens += tokens_to_add
            self._current_requests += 1

            # Get the current limits for the model that was called
            current_limits = self.MODEL_LIMITS.get(model_name, self.MODEL_LIMITS["default"])

            print(f"[dim]Requests: {self._current_requests}/{current_limits['rpm']}[/dim]")
            print(f"[dim]Tokens used: {self._current_tokens}/{current_limits['tpm']}[/dim]")

            # Check if we are over the request or token threshold and pause
            time_to_wait = 60 - (current_time - self._last_reset_time)

            if self._current_requests >= self._RPM_THRESHOLD or self._current_tokens >= self._TPM_THRESHOLD:
                if time_to_wait > 0:
                    print(
                        f"[bold yellow]Approaching rate limit for {model_name}. Waiting for {time_to_wait:.2f} seconds...[/bold yellow]")
                    await asyncio.sleep(time_to_wait + 1)