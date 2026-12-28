"""Writes the start of every prompt the engine can receive, for it to keep cached:

    python inference/export_rules.py
    cd engine && uv run python -m engine.server --pin rules.json

Run it again after changing a prompt. An out-of-date file is harmless but saves nothing.
"""
import argparse
import json
import os

import load_test

# What the side panel can send: DSA Tips only exists in Learn, and Feedback only in Interview.
COMBINATIONS = [('hint', coaching, level) for coaching in ('learn', 'practice', 'interview') for level in (1, 2, 3)]
COMBINATIONS += [('dsa', 'learn', 1), ('feedback', 'interview', 1)]


def rules(backend, languages, combinations=COMBINATIONS):
    starts = set()
    for language in languages:
        for mode, coaching, level in combinations:
            prompt, _ = backend.build_prompt_for_mode(
                mode, {'coachingMode': coaching, 'hintLevel': level, 'language': language})
            starts.add(prompt[:prompt.index(backend.PROBLEM_MARKER) + len(backend.PROBLEM_MARKER)])
    return sorted(starts)


def main():
    parser = argparse.ArgumentParser()
    # As LeetCode names them. Others are still cached after their first use, just not forever.
    parser.add_argument('--languages', default='Python3,Java,C++,JavaScript')
    parser.add_argument('--out', default=os.path.join(load_test.ROOT, 'engine', 'rules.json'))
    args = parser.parse_args()
    backend, _ = load_test.load_backend()
    starts = rules(backend, args.languages.split(','))
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(starts, f, indent=1)
    print(f'{len(starts)} prompt beginnings written to {args.out}')


if __name__ == '__main__':
    main()
