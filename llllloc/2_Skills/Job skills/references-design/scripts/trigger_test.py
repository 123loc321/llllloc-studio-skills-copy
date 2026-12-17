#!/usr/bin/env python3
"""Test the mix trigger: it must fire on purpose and never by accident.

Usage: python3 trigger_test.py [corpus files...]   (default: his words, the memory notes)
Every quoted phrase and every line of the corpus is tried as a message. Prints each hit; exit 1 on a false hit or a missed positive.
"""
import re, sys, glob, os

# MIX trigger (his pick, 10 Dec 2026 15:37: "for keyword i want to use mix"). `remix` is a silent alias.
# Fires when the message STARTS with mix (alone, "mix:", "mix -", "mix close", "mix refs"), or says "mix refs" anywhere,
# AND the message holds no sound word. A thread that is not a design job: the router asks one line first.
START = re.compile(r"^\s*/?(re)?mix(\s*$|\s*[:\-]|\s+(close|refs?|references?)\b)|\b(re)?mix (refs?|references?)\b", re.I)
SOUND = re.compile(r"\b(vo|voice\w*|music\w*|sfx|audio|sounds?|tracks?|stems?|down|levels?|loud\w*|quiet\w*|bass|vocals?|songs?|master\w*|lufs|db|eq|reverb|dialogue|beat\w*|muddy|premiere|stereo|mono)\b", re.I)


def fires(msg):
    return bool(START.search(msg)) and not SOUND.search(msg)


class _T:  # keeps TRIGGER.search(m) working below
    search = staticmethod(fires)


TRIGGER = _T

POSITIVE = ["mix", "Mix", "mix close", "mix: more grain, less blue", "mix - try a swiss one", "mix refs",
            "ok now mix refs", "/mix", "mix references from atlas", "mix close: keep the blue", "mix: something rougher",
            "remix", "remix close", "remix: bolder type"]
NEGATIVE = ["mix the VO louder", "music mix", "mix down", "mixed in", "the mix is muddy", "mix the SFX", "final mix",
            "mix it with the music", "mix: the VO is too quiet", "mix: louder", "mix - drop the music 3 db",
            "mix down the stems", "mix the audio", "mix the sound", "mix the track", "mix level is too high",
            "mix close to -14 LUFS", "mix: more bass", "mix refs for the music video sound", "remix the music for the reel",
            "the remix track is too loud", "mix the VO and music", "fix the sound mix", "mix: vocals up",
            "mix - the beat drops late", "mix: reverb on the dialogue", "mix in premiere please",
            "can you mix these two colours", "blend the edges", "combine these two frames", "use the mix of ref 2 and 3",
            "I like this mix", "mixing the stems now", "mix it with the music bed", "remix it louder"]


def corpus(paths):
    for p in paths:
        for line in open(p, errors="ignore"):
            yield line.strip()
            for q in re.findall(r'"([^"]{3,})"', line):
                yield q.strip()


def main():
    paths = sys.argv[1:] or [os.path.expanduser("~/Desktop/Claude/llllloc_workflow/1_Lessons/Your words.md")] + \
        glob.glob(os.path.expanduser("~/Desktop/Claude/llllloc/9_Memory/**/*.md"), recursive=True)
    n, bad = 0, 0
    for m in corpus(paths):
        n += 1
        if TRIGGER.search(m):
            bad += 1; print("FALSE HIT in corpus:", m[:120])
    miss = [m for m in POSITIVE if not TRIGGER.search(m)]
    fire = [m for m in NEGATIVE if TRIGGER.search(m)]
    print(f"corpus messages tried: {n}, false hits: {bad}")
    print(f"positives: {len(POSITIVE) - len(miss)}/{len(POSITIVE)} fire" + (f", missed {miss}" if miss else ""))
    print(f"negatives: {len(fire)}/{len(NEGATIVE)} fire" + (f": {fire}" if fire else ""))
    sys.exit(1 if bad or miss or fire else 0)


if __name__ == "__main__":
    main()
