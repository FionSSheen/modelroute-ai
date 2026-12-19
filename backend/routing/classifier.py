import re


TASK_PATTERNS = {
    "translation": [
        r"\btranslat\w*\b",
        r"\bhow do you say\b",
        r"\bhow to say\b"
    ],

    "summarization": [
        r"\bsummari[sz]\w*\b",
        r"\bsummary\b",
        r"\bcondense\b",
        r"\bmain points\b",
        r"\bkey takeaways\b"
    ],

    "reasoning": [
        r"\b(?:conclusion|infer|implies|deduce|syllogism|ordering|sequence|riddle|contradiction)\b",
        r"\blogic\b",
        r"\blogical\b",
        r"\breason\w*\b",
        r"\bpuzzle\b",
        r"\bdeduction\b",
        r"\bclues\b",
        r"\bcounterexample\b",
        r"\bodd one out\b",
        r"\bcompass direction\b",
        r"\bconclude\b",
        r"\bshortest schedule\b",
        r"\bfewest trips\b",
        r"\bwho is closer\b",
        r"\bexactly one statement\b",
        r"\bgive their order\b",
        r"\bafter tomorrow\b"
    ],

    "mathematics": [
        r"\b(?:multiplied by|divided by|cube root|median|variance|algebra|arithmetic|geometry|integer|logarithm|matrix|ratio)\b",
        r"\d.*\b(?:rates?|speed|distance|interest|volume|area|sum|product)\b",
        r"\bcalculate\b",
        r"\bequation\b",
        r"\bsolve\b",
        r"\bintegral\b",
        r"\bmathematics\b",
        r"\bsquare root\b",
        r"\bpercent\w*\b",
        r"\bprobability\b",
        r"\baverage\b",
        r"\bfraction\b",
        r"\bperimeter\b",
        r"\bderivative\b",
        r"\binduction\b",
        r"\bprime numbers?\b",
        r"\b\d+\s*times\s*\d+\b",
        r"\d+\s*[+\-*/]\s*\d+",
        r"\d+[a-z]\s*[+=-]"
    ],

    "coding": [
        r"\b(?:schema|indexes|regex|recursion|api endpoint|unit tests?|typescript|rust|thread-safe)\b",
        r"\bcode\b",
        r"\bcoding\b",
        r"\bpython\b",
        r"\bjava\b",
        r"\bjavascript\b",
        r"\bsql\b",
        r"\bprogram\w*\b",
        r"\bdebug\w*\b",
        r"\balgorithm\b",
        r"\bfunction\b",
        r"\bimplement\b",
        r"\bcallback\b",
        r"\bhtml\b",
        r"\bcss\b"
    ]
}


def classify_task(prompt):

    text = prompt.lower().strip()

    if re.fullmatch(
        r"what is (python|java|javascript|sql|html|css)[?.!]?",
        text
    ):
        return "general"

    for task, patterns in TASK_PATTERNS.items():

        for pattern in patterns:

            if re.search(pattern, text):
                return task

    if re.search(
        r"\b(analyze|evaluate|justify|design)\b",
        text
    ):
        return "reasoning"

    return "general"