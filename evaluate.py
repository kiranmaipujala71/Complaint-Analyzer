"""LLM evaluation: priority accuracy plus an LLM judge for the reply."""
import os
import time

from langchain.chat_models import init_chat_model
from pydantic import BaseModel, Field

from service import run

# Synthetic evaluation data
DATA = [
    ("My food order arrived two hours late and it was completely cold.", "URGENT"),
    ("The box was slightly dented but the item is fine.", "NORMAL"),
    ("Not happy with this.", "MEDIUM"),
    ("Mera paisa do baar kat gaya, abhi tak refund nahi mila.", "URGENT"),
    ("What a lovely sunny day.", "NONE"),
]


class Score(BaseModel):
    faithfulness: int = Field(ge=1, le=5, description="Reply adds no invented facts")
    politeness: int = Field(ge=1, le=5, description="Reply is polite and suitable")


judge = init_chat_model(os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                        model_provider="google_genai").with_structured_output(Score)
correct, scores = 0, []
for text, expected in DATA:
    ticket = run(text)
    score = judge.invoke(f"Score this support reply.\nComplaint: {text}\nReply: {ticket['reply']}")
    correct += ticket["priority"] == expected
    scores.append(score)
    print(f"{expected:7} got {ticket['priority']:7} faithful={score.faithfulness} "
          f"polite={score.politeness} | {text}")
    time.sleep(20)  # free-tier limit

print(f"\nPriority accuracy: {correct}/{len(DATA)}")
print(f"Average faithfulness: {sum(s.faithfulness for s in scores) / len(scores):.1f}/5")
print(f"Average politeness: {sum(s.politeness for s in scores) / len(scores):.1f}/5")
