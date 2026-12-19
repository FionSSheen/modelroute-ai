import re


ADVANCED_PATTERNS = [
    r"\boptimi[sz]\w*\b",
    r"\barchitecture\b",
    r"\bdistributed\b",
    r"\bimplement\b",
    r"\bderive\b",
    r"\bprove\b",
    r"\binduction\b",
    r"\bambiguity\b",
    r"\bminimality\b",
    r"\bbottleneck\b",
    r"\btime complexity\b",
    r"\bedge cases?\b",
    r"\bexecutive summary\b",
    r"\bmisconception\b",
    r"\bcaveat\b",
    r"\bflag the conflict\b"
]


MEDIUM_PATTERNS = [
    r"\bexplain\b",
    r"\bdescribe\b",
    r"\bcompare\b",
    r"\bdebug\b",
    r"\bprobability\b",
    r"\baverage\b",
    r"\bequation\b",
    r"\bfunction\b",
    r"\bexamples?\b",
    r"\bshow the steps\b",
    r"\bjustify\b",
    r"\bwithout replacement\b",
    r"\bformal form\b",
    r"\bkeep the tense\b",
    r"\bcounterexample\b",
    r"\bcompass direction\b"
]


def detect_complexity(prompt, task_type):

    text = prompt.lower().strip()

    words = re.findall(r"\b\w+\b", text)

    word_count = len(words)

    score = 0

    # Prompt length

    if word_count > 35:
        score += 3

    elif word_count > 20:
        score += 2

    elif word_count > 10:
        score += 1

    # Advanced requirements

    for pattern in ADVANCED_PATTERNS:

        if re.search(pattern, text):
            score += 2

    # Medium requirements

    for pattern in MEDIUM_PATTERNS:

        if re.search(pattern, text):
            score += 1

    # Task-specific requirements

    if task_type == "coding":

        if re.search(
            r"\b(write|create|debug)\b",
            text
        ):
            score += 1

        if re.search(
            r"\bcode\b",
            text
        ):
            score += 1

    elif task_type == "mathematics":

        if re.search(
            r"\b(solve|probability|average)\b",
            text
        ):
            score += 1

    elif task_type == "reasoning":

        if word_count > 15:
            score += 1

    elif task_type == "translation":

        if word_count > 8:
            score += 1

    # Multiple instructions

    if text.count(".") >= 3:
        score += 1

    # Count independent deliverables and fidelity constraints.
    if re.search(r"\b(?:and|then)\s+(?:explain|discuss|suggest|recommend|assess|evaluate|analy[sz]e|justify|derive|state)\b", text):
        score += 2
    if re.search(r"\b(?:preserv\w*|trade[- ]offs?|conflicting|idiom\w*|constraints?|thread-safe|counterarguments?)\b", text):
        score += 2
    if task_type == "mathematics" and re.search(r"\b(?:median|derive|prove|determine|solve)\b", text):
        score += 1
    if task_type == "coding" and re.search(r"\b(?:design|architect|develop)\b", text):
        score += 2

    # Final complexity level

    if score >= 4:

        complexity = "complex"

    elif score >= 2:

        complexity = "medium"

    else:

        complexity = "simple"

    return {
        "complexity": complexity,
        "score": score,
        "word_count": word_count
    }