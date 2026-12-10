import re


TOPICS = {
    "Operations research": r"operations research|optimization|solver|highs|pdlp|mixed.integer|cuopt",
    "AI": r"\bai\b|\bagi\b|\bllms?\b|gpt|claude|gemini|\bagents?\b|artificial intelligence|machine learning",
    "Chips and compute": r"chips?|semiconductors?|tsmc|compute|gpus?|data cent(?:er|re)|transistors?|\bn2\b",
    "Energy and fusion": r"electricity|energy|fusion|\biter\b|helion|nuclear|\bsolar\b|wind turbine",
    "Biotech and longevity": r"biotech|longevity|healthspan|clinical|\btrial\b|fda|vaccine|drug|biolog",
    "Space": r"nasa|artemis|space|\borbit|telescope|plato|\bmoon\b",
    "Robotics and autonomous vehicles": r"robot|humanoids?|hyundai.{0,24}atlas|waymo|autonomous (?:ride|vehicle|driv)|self.driv",
    "Quantum": r"quantum|qubits?|qiskit|kookaburra|cockatoo",
    "Brain–computer interfaces": r"brain.computer|neuralink|\bbci\b|neurotech",
    "AR and VR": r"\b[avx]r\b|augmented reality|virtual reality|mixed reality|vision pro|metaverse|glasses|\bquest\b",
    "Policy and economy": r"regulation|policy|econom|\bact\b|employment|\bjobs?\b|labor|regulator",
}


def claim_topics(claim):
    subject = f"{claim['speaker']} {claim['statement']} {claim['quote']}"
    return [topic for topic, pattern in TOPICS.items() if re.search(pattern, subject, re.I)] or [
        "Other frontier technology"
    ]
