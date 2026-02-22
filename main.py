"""Main entry point for Flight Data LLM application."""

import argparse
import os
from dotenv import load_dotenv

from src.agent import FlightAssistant


def main():
    """Run the flight assistant in interactive mode."""
    load_dotenv()

    parser = argparse.ArgumentParser(description="Flight Data LLM Assistant")
    parser.add_argument(
        "--provider",
        choices=["ollama", "openai"],
        default="ollama",
        help="LLM provider (default: ollama)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Model name (default: mistral for ollama, gpt-4 for openai)",
    )
    parser.add_argument(
        "--ollama-url",
        type=str,
        default="http://localhost:11434",
        help="Ollama server URL (default: http://localhost:11434)",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("  Flight Data LLM Assistant")
    print(f"  Provider: {args.provider.upper()}")
    print(f"  Model: {args.model or ('mistral' if args.provider == 'ollama' else 'gpt-4')}")
    print("=" * 60)
    print("\nCommands:")
    print("  - Type your question about flights")
    print("  - 'clear' to clear conversation history")
    print("  - 'quit' or 'exit' to exit")
    print("\nExample queries:")
    print("  - Search for flights from JFK")
    print("  - What flights are currently active?")
    print("  - Show me airport traffic at KLAX")
    print("  - Analyze flight delays")
    print("-" * 60)

    try:
        assistant = FlightAssistant(
            provider=args.provider,
            model_name=args.model,
            ollama_base_url=args.ollama_url,
        )
    except ValueError as e:
        print(f"\nError: {e}")
        return
    except Exception as e:
        print(f"\nError connecting to LLM: {e}")
        if args.provider == "ollama":
            print("Make sure Ollama is running: ollama serve")
        return

    while True:
        try:
            user_input = input("\nYou: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ["quit", "exit"]:
                print("Goodbye!")
                break

            if user_input.lower() == "clear":
                assistant.clear_history()
                print("Conversation history cleared.")
                continue

            print("\nAssistant: ", end="")
            response = assistant.query(user_input)
            print(response)

        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {e}")


if __name__ == "__main__":
    main()
