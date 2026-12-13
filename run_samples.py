"""Run the sample questions and save the outputs used in the README (deliverables 5, 6 and 7).

Run:  python run_samples.py
Writes: results/retrieval_samples.md, results/agent_traces.md, results/agent_graph.png, results/agent_graph.mmd
"""
import json
import time
from pathlib import Path

from agent import CHAT_MODEL, ask, build_agent
from vectorstore import search

OUT = Path("results")

# questions for the agent: the 4 required types + extra documentation questions
QUESTIONS = [
    ("Docs only", "How do I add a page to the navigation?"),
    ("Time only", "What's today's date?"),
    ("Both tools", "Give me the `copyright` line for my mkdocs.yml with the current year."),
    ("No tool", "Hi, what can you help me with?"),
    ("Docs only", "How do I deploy my documentation to GitHub Pages?"),
    ("Docs only", "How can I switch my site to the readthedocs theme?"),
]
# questions whose vector-DB context is shown (the ones that need the documentation)
RETRIEVAL_QUESTIONS = [q for kind, q in QUESTIONS if kind in ("Docs only", "Both tools")]


def short(text, n=600):
    text = text.strip()
    return text if len(text) <= n else text[:n].rstrip() + " …"


def retrieval_report():
    lines = ["# Sample questions and the context returned by the vector DB",
             "", "Top-4 chunks per question from Chroma (cosine distance: lower = more similar).", ""]
    for q in RETRIEVAL_QUESTIONS:
        lines += [f"## {q}", ""]
        for rank, hit in enumerate(search(q, k=4), 1):
            lines += [f"**{rank}. `{hit['source']}` — {hit['section']}** (distance {hit['distance']})", "",
                      "````text", short(hit["text"]), "````", ""]
    (OUT / "retrieval_samples.md").write_text("\n".join(lines), encoding="utf-8")


def trace_report(agent):
    lines = ["# Agent traces", "", f"Chat model: `{CHAT_MODEL}`. For each question: the tools the agent called, "
             "their arguments, a preview of what each tool returned, and the final answer.", ""]
    summary = []
    for kind, q in QUESTIONS:
        answer, calls = ask(agent, q)
        time.sleep(4)                                  # stay inside free-tier requests-per-minute
        tools_used = ", ".join(c["tool"] for c in calls) or "none"
        summary.append(f"| {kind} | {q} | {tools_used} |")
        lines += [f"## {q}", f"*Needs: {kind}*", "", "**Tool calls:**", ""]
        if not calls:
            lines += ["- *(no tool called: answered directly)*"]
        for i, c in enumerate(calls, 1):
            lines += [f"{i}. `{c['tool']}({json.dumps(c['args'], ensure_ascii=False)})`",
                      "", "   <details><summary>tool output</summary>", "",
                      "   ````text", *["   " + l for l in short(c["result"], 900).split("\n")], "   ````",
                      "   </details>", ""]
        lines += ["", "**Final answer:**", "", answer.strip(), "", "---", ""]
    header = ["| Needs | Question | Tools called |", "|---|---|---|", *summary, ""]
    (OUT / "agent_traces.md").write_text("\n".join(lines[:4] + header + lines[4:]), encoding="utf-8")
    return header


def graph_picture(agent):
    g = agent.get_graph()
    (OUT / "agent_graph.mmd").write_text(g.draw_mermaid(), encoding="utf-8")
    (OUT / "agent_graph.png").write_bytes(g.draw_mermaid_png())


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    agent = build_agent()
    graph_picture(agent)
    retrieval_report()
    print("\n".join(trace_report(agent)))
    print("saved results/ (retrieval_samples.md, agent_traces.md, agent_graph.png)")
