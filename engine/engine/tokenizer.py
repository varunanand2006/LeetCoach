import os

from tokenizers import Tokenizer as HFTokenizer


class Tokenizer:
    def __init__(self, folder):
        self._tokenizer = HFTokenizer.from_file(os.path.join(folder, "tokenizer.json"))
        # Reads tags like <|im_start|> inside a message as plain text. Otherwise a user's code
        # could close its own message and open one that looks like it came from LeetCoach.
        self._tokenizer.encode_special_tokens = True
        self._start, self._end, end_of_text = (
            self._tokenizer.token_to_id(t) for t in ("<|im_start|>", "<|im_end|>", "<|endoftext|>"))
        self.stop_ids = {self._end, end_of_text}

    def encode_chat(self, messages):
        """Token IDs for [{"role": ..., "content": ...}], ending where the reply starts."""
        return self.encode_shared(messages, 0)[0]

    def encode_shared(self, messages, public_chars):
        """Like encode_chat, but also counts the leading tokens that are safe to share.

        public_chars is how much of the first message is public. A token that also covers a
        character after that point isn't counted.
        """
        ids, shared = [], 0
        for i, message in enumerate(messages):
            text = f"{message['role']}\n{message['content']}"
            encoding = self._tokenizer.encode(text, add_special_tokens=False)
            if i == 0 and public_chars > 0:
                public_end = len(text) - len(message["content"]) + public_chars
                shared = 1  # the opening tag
                while shared <= len(encoding.ids) and encoding.offsets[shared - 1][1] <= public_end:
                    shared += 1
            ids += [self._start, *encoding.ids, self._end, *self._plain("\n")]
        # The empty think block turns off Qwen3's reasoning, which hints can't wait for.
        ids += [self._start, *self._plain("assistant\n<think>\n\n</think>\n\n")]
        return ids, shared

    def _plain(self, text):
        return self._tokenizer.encode(text, add_special_tokens=False).ids

    def decode(self, ids):
        return self._tokenizer.decode(ids)


class TextStream:
    """Turns a reply's tokens into text as they arrive."""

    def __init__(self, tokenizer):
        self._tokenizer = tokenizer
        self._ids, self._sent = [], ""

    def add(self, token):
        """The text this token completes, which can be empty."""
        self._ids.append(token)
        text = self._tokenizer.decode(self._ids)
        # One emoji can take several tokens. Until the last arrives, it decodes to U+FFFD.
        return "" if text.endswith("\ufffd") else self._new(text)

    def finish(self):
        """Whatever was still being held back."""
        return self._new(self._tokenizer.decode(self._ids))

    def _new(self, text):
        new, self._sent = text[len(self._sent):], text
        return new
