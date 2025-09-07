import asyncio
from rich import print
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from tracker import TokenManager

# Use the 'gemini-2.5-flash-lite' model for this example
MODEL_NAME = "gemini-2.5-flash"


class ReviewSummarizer:
    def __init__(self, token_manager: TokenManager):
        self.token_manager = token_manager
        # self.llm = ChatGoogleGenerativeAI(model=MODEL_NAME)
        # Use a semaphore to limit concurrent API calls
        self.semaphore = asyncio.Semaphore(20)

    async def summarize_review(self, review_text: str):
        """Summarize a single product review with token management."""
        async with self.semaphore:
            prompt = f"Provide a one-sentence summary of the following product review: '{review_text}'"
            print(f"[yellow]Processing review: '{review_text[:50]}...'[/yellow]")

            # 1. Make the LLM API call
            # In a real app, this would be: `llm_response = await self.llm.ainvoke(prompt)`

            # For this example, we use a mock object to simulate the API response.
            mock_output = AIMessage(
                content="The customer loved the product's durability but found the color disappointing.",
                response_metadata={'model_name': MODEL_NAME},
                usage_metadata={
                    'input_tokens': len(prompt.split()) * 1000,
                    'output_tokens': 15 * 1000,
                    'total_tokens': len(prompt.split()) + 15
                }
            )

            # 2. Crucial Step: Pass the output to the shared token manager
            # This is where the rate-limiting logic is executed.
            await self.token_manager.manage_tokens(mock_output)

            # 3. Process and return the result
            summary = mock_output.content
            print(f"[green]Summary: {summary}[/green]")
            return summary


async def main():
    # Create a single instance of the TokenManager for our model
    token_manager = TokenManager(model_name=MODEL_NAME)

    # Create the summarizer, passing the shared manager instance
    summarizer = ReviewSummarizer(token_manager)

    # A list of fake reviews to process. Repeat to ensure rate limits are hit.
    reviews_to_process = [
                             "The battery life is amazing, but the camera quality is terrible.",
                             "I love this phone! It's fast, has a beautiful screen, and the design is sleek.",
                             "It's a decent product for the price, nothing special, but it gets the job done.",
                             "Completely broken after one week. Do not buy this. Horrible quality."
                         ] * 100  # Total of 400 reviews

    # Create a list of tasks for asyncio.gather
    tasks = [summarizer.summarize_review(review) for review in reviews_to_process]

    print(f"[bold blue]Starting to process {len(tasks)} product reviews concurrently...[/bold blue]")

    # Run all tasks and await their completion
    await asyncio.gather(*tasks)

    print("[bold green]All product reviews have been summarized.[/bold green]")


if __name__ == "__main__":
    asyncio.run(main())