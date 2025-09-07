# `ratelimit-manager`

`ratelimit-manager` is a robust and flexible Python library designed to help developers manage and adhere to API rate limits, specifically for large language models (LLMs) like those from Google's Gemini family. This library provides a `TokenManager` class that proactively and reactively throttles API requests based on Tokens Per Minute (TPM) and Requests Per Minute (RPM) limits.

## 🌟 Features

  - **Reactive Throttling:** Automatically manages token and request counts after each API call, pausing execution if limits are approached.
  - **Model-Specific Limits:** Easily configure and manage different rate limits for various models (e.g., `gemini-2.5-flash`, `gemini-2.5-flash-lite`).
  - **Proactive Thresholds:** Includes a configurable threshold to begin throttling before hitting the hard limit, ensuring smoother operation and fewer API errors.
  - **Asynchronous & Thread-Safe:** Built with `asyncio` and `asyncio.Lock` to be safely used in concurrent applications.
  - **Clear Logging:** Provides informative console output using the `rich` library to show current usage and throttling status.
  - **LangChain Integration:** Seamlessly works with `LangChain`'s `AIMessage` objects and agent dictionary outputs to extract usage metadata.

## 🚀 Quick Start

### 1\. Installation

To get started, first install the required dependencies:

```bash
pip install rich langchain-core
```

### 2\. Run the Demo

The `test.py` file provides a practical demonstration of `ratelimit-manager` in action. The script simulates a common, repetitive LLM task: summarizing a large batch of product reviews. The token counts are deliberately high to ensure that the rate limits are reached quickly, allowing you to observe the `TokenManager`'s throttling functionality.

To run the demo, execute the following command in your terminal:

```bash
python3 test.py
```

The console output will show the progress of the tasks and will pause when the rate limits are approached, demonstrating the library's core functionality.

## 🧠 How It Works

The `TokenManager` class operates on a per-minute basis, resetting its internal counters (`_current_tokens` and `_current_requests`) every 60 seconds.

1.  **Initialization:** When you create an instance of `TokenManager`, you specify the model name. The manager loads the corresponding `tpm` and `rpm` limits from the `MODEL_LIMITS` dictionary. It also calculates a proactive throttling threshold (e.g., 90% of the limit).
2.  **`manage_tokens` Method:** This is the core of the library. You call this method after every API request.
      - It takes the API response (`output`), which can be a `LangChain` `AIMessage` object or an agent's dictionary output.
      - It safely extracts the `input_tokens` and `output_tokens` from the response's `usage_metadata`.
      - It increments the internal token and request counters.
      - It prints the current usage to the console for monitoring.
      - **Throttling Logic:** It checks if either the token count or the request count has exceeded the predefined threshold. If so, it calculates the remaining time until the 60-second window resets and `awaits` for that duration, effectively pausing execution to prevent hitting the API limits.

## ✅ Best Practices

When using `ratelimit-manager` in a highly concurrent application, it is important to balance your application's concurrency with the rate limits themselves.

It is highly recommended to use a low concurrency (e.g., an `asyncio.Semaphore` limit of 20 or less) as a first line of defense. A very high concurrency can lead to a "thundering herd" problem where many requests are launched simultaneously. In this scenario, the total token count might jump from a value below the threshold to a value well above the limit in a single burst, before the `TokenManager` has a chance to apply the pause.

If high concurrency is unavoidable, you should consider setting a **lower** proactive throttling threshold (e.g., `_TPM_THRESHOLD = self._TPM_LIMIT * 0.80`). This will cause the `TokenManager` to pause the application earlier, providing a larger buffer to prevent overshooting the rate limit.
## ⚙️ Configuration

The `TokenManager` is easily configurable by modifying the `MODEL_LIMITS` dictionary within the class. You can add new models or adjust the limits for existing ones to match your specific API plan.

```python
class TokenManager:
    MODEL_LIMITS = {
        "gemini-2.5-flash": {
            "tpm": 1_000_000,
            "rpm": 1000
        },
        "gemini-2.5-flash-lite": {
            "tpm": 4_000_000,
            "rpm": 4000
        },
        # Add a new model here:
        "my-custom-model": {
            "tpm": 2_000_000,
            "rpm": 2000
        },
        "default": {
            "tpm": 1_000_000,
            "rpm": 1000
        }
    }
    # ...
```

The throttling threshold can also be adjusted:

```python
    def __init__(self, model_name: str = "default"):
        # ...
        self._TPM_THRESHOLD = self._TPM_LIMIT * 0.9  # Default is 90%
        self._RPM_THRESHOLD = self._RPM_LIMIT * 0.9  # Default is 90%
```

## 🤝 Contribution

We welcome contributions\! If you have suggestions for improvements, new features, or bug fixes, please open an issue or submit a pull request.

1.  **Fork** the repository.
2.  **Create** a new branch (`git checkout -b feature/your-feature-name`).
3.  **Commit** your changes (`git commit -m 'feat: Add a new feature'`).
4.  **Push** to the branch (`git push origin feature/your-feature-name`).
5.  **Open** a Pull Request.

## 📝 License

This project is licensed under the MIT License - see the `LICENSE` file for details.