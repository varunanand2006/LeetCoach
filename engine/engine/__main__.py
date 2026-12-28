"""Ask the model something: uv run python -m engine "What is a hash map?" """
import sys
import time

from engine.generate import generate
from engine.tokenizer import TextStream, Tokenizer
from engine.weights import download, load_model


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    folder = download()
    tokenizer, model = Tokenizer(folder), load_model(folder)
    prompt = tokenizer.encode_chat([{"role": "user", "content": sys.argv[1]}])
    started, first, count, text = time.perf_counter(), None, 0, TextStream(tokenizer)
    for token in generate(model, prompt, max_new_tokens=100, stop_ids=tokenizer.stop_ids):
        first = first or time.perf_counter() - started
        count += 1
        print(text.add(token), end="", flush=True)
    print(text.finish())
    seconds = time.perf_counter() - started
    print(f"\n{len(prompt)} prompt tokens, first token {first or 0:.2f}s, {count / seconds:.1f} tokens/s")


if __name__ == "__main__":
    main()
