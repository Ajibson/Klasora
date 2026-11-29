"""Record the scripted demo questions live (Claude API) into data/demo_cache/ for offline replay.

Re-run after any change to data, parameters or tools (tests/test_cache_fresh.py fails when the cache is stale).

Usage:  python scripts/record_demo_cache.py            # all questions
        python scripts/record_demo_cache.py q1 q4      # selected ids
Needs ANTHROPIC_API_KEY in the environment or .env.
"""

from __future__ import annotations

import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from klasora.agent.loop import run_agent  # noqa: E402
from klasora.agent.replay import save_entry  # noqa: E402
from klasora.agent.tools import ToolContext  # noqa: E402

QUESTIONS = [
    ("q1", "state", "🏫 Where should 13,000 classrooms go?",
     "Where should 13,000 new classrooms go to reach the most out-of-school children?"),
    ("q2", "state", "📍 Where are the biggest gaps?",
     "Which states have the most out-of-school children, and how short of teachers are they?"),
    ("q3", "state", "⚖️ Classrooms + teachers vs naive plan",
     "With a ₦500 billion budget, how should we combine new classrooms and new teachers? "
     "How does that compare with simply building where the need looks biggest?"),
    ("q4", "state", "🔎 Profile: Kano",
     "Give me a short profile of Kano: its gaps and what Klasora would prioritise there."),
    ("q5", "state", "📐 How are these numbers made?",
     "How do you calculate these numbers, and what are the main assumptions I should know about?"),
    ("q7", "state", "🌱 Where should reusable materials go?",
     "With a ₦1.5 billion budget, where should sustainability curricula and reusable textbooks go first, and how "
     "much resource waste would reuse avoid?"),
    ("q9", "state", "🌍 How does Nigeria compare globally?",
     "How does Nigeria compare with Sub-Saharan Africa and lower-middle-income countries on learning-adjusted "
     "schooling, gender parity and out-of-school children?"),
    ("q8", "jss", "🪜 Junior secondary: where are children lost?",
     "Which states have the highest primary-to-secondary retention risk, and what would 10,000 new JSS classrooms "
     "achieve if targeted at them?"),
    ("q10", "state", "🛠️ Repair before build?",
     "Half our classrooms are in bad condition. With ₦600 billion, should we repair before we build? Reserve "
     "₦100 billion for repairs, plan Hope-Edu's 13,000 classrooms and teachers with the rest, and tell me what the "
     "repairs achieve."),
    ("q11", "state", "📚 Curriculum + reusable textbooks",
     "With ₦0.5 billion for a sustainability curriculum and ₦1.5 billion for reusable textbooks, where should each go "
     "first, and what would they achieve?"),
    ("q6", "lga", "🔁 Redeploy surplus teachers (LGA)",
     "Without hiring anyone, how many more children could we reach by redeploying surplus teachers "
     "within states, alongside the 13,000 Hope-Edu classrooms?"),
]


def main(ids: list[str]) -> None:
    for qid, level, label, question in QUESTIONS:
        if ids and qid not in ids:
            continue
        print(f"--- {qid} ({level}): {question}")
        turn, _ = run_agent(question, [], ToolContext(level=level),
                            on_tool_call=lambda c: print(f"    tool {c.name} {c.input}{' ERROR' if c.is_error else ''}"))
        path = save_entry(turn, qid, label, level)
        print(turn.final_text)
        if turn.unmatched_numbers:
            print(f"    !! unmatched numbers: {turn.unmatched_numbers}")
        for n in turn.notes:
            print(f"    note: {n}")
        print(f"    saved {path.relative_to(ROOT)} (model {turn.model}, stop {turn.stop_reason})\n")


if __name__ == "__main__":
    main(sys.argv[1:])
