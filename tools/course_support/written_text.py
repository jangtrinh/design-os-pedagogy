"""Compare printed prompts, criteria and practice answers with their declared keys.

Only digits and written notation are read. The meaning of words (thêm, bớt), numbers
spelled out in words, teacher models, pictures and objects stay with a human reviewer.
"""
import re
from collections import Counter

# Next to =, < or > a hyphen is a minus sign. Elsewhere it needs a space on both sides,
# because 0-10 or 15-3 can be a range or a date.
SUM = r"\d+(?:\s*[+-]\s*\d+)*"
EXPRESSION = r"\d+(?:(?:\s*\+\s*|\s+-\s+)\d+)+"
START = r"(?<![\d+-])(?<![+-]\s)"  # Never begin in the middle of a longer sum.
STATEMENT = re.compile(rf"{START}{SUM}(?:\s*[=<>]\s*{SUM})+(?!\d)")
WRITTEN = re.compile(rf"{START}{EXPRESSION}(?!\d|\s*[+-]\s*(?:\d|\.\.\.|…))")
UNSOLVED = re.compile(rf"(?<![=<>])(?<![=<>]\s){WRITTEN.pattern}(?!\s*[=<>])")
UNCLEAR_HYPHEN = re.compile(r"\d+(?:\s*-\s*\d+)+")
BLANK = re.compile(rf"{START}(\d+)\s*(?:\.{{3}}|…)\s*(\d+)(?!\d|\s*[+-]\s*\d)")
# Where the pupil writes: 5 + 3 = ?, 5 + ... = 8, 7 □ 9. A list (1 2 3 ... 10) or a range (từ 1 ... 10) is not a gap.
RANGE = re.compile(r"[Tt]ừ\s+\d+\s*(?:-|\.{2,}|…)\s*\d+(?!\d|\s*[=+-])")
GAP = r"mấy|bao nhiêu|\.{2,}|…|_+|[□○◯▢⬜]|\(\s*\)|\[\s*\]"
TERMS = rf"(?:\d+|\?|{GAP})(?:\s*[+-]\s*(?:\d+|\?|{GAP}))*"
EQUATION = re.compile(rf"{TERMS}\s*=[ \t]*(?:{TERMS}|(?![ \t]*\w))")  # 6 + 3 = tám is answered.
COMPARISON = re.compile(rf"(?<!\d)(?<!\d[,;])(?<!\d\s)(?<!\d[,;]\s)\d+(?:\s*(?:{GAP})\s*|\s+\?\s+)\d+")
SERIES = re.compile(r"\d+(?:\s*,\s*\d+)+")
MINUS = str.maketrans("−–", "--")


def _numbers(text):
    return [int(n) for n in re.findall(r"\d+(?!\w)", text)]


def _signs(expression):
    return re.findall(r"[+-]", expression)


def _value(expression):
    first, *rest = _numbers(expression)
    return first + sum(n if sign == "+" else -n for sign, n in zip(_signs(expression), rest))


def _is_true(statement):
    values = [_value(side) for side in re.split(r"[=<>]", statement)]
    return all({"=": left == right, "<": left < right, ">": left > right}[sign]
               for left, sign, right in zip(values, re.findall(r"[=<>]", statement), values[1:]))


def false_statements(text):
    """Return written equations and comparisons that are not true."""
    return [statement for statement in STATEMENT.findall(text) if not _is_true(statement)]


def _expression_matches(expression, operands, operators):
    shown = _numbers(expression)
    if _signs(expression) != operators:
        return False
    return shown == operands or ("-" not in operators and sorted(shown) == sorted(operands))


def _shown(task, prompt):
    """Return what the prompt shows, what the key uses and whether they agree; None if not comparable."""
    kind = task.get("kind")
    if kind == "arithmetic":
        operands, operators = task.get("operands"), task.get("operators")
        if not isinstance(operands, list) or any(type(n) is not int for n in operands):
            return None
        written = WRITTEN.findall(prompt)
        if written:
            key = {"operands": operands, "operators": operators}
            return written, key, any(_expression_matches(e, operands, operators) for e in written)
        shown = _numbers(UNCLEAR_HYPHEN.sub("", prompt))
        # Fewer digits than operands means that a quantity is spelled out in words.
        if len(shown) < len(operands):
            return None
        return shown, operands, not Counter(operands) - Counter(shown)
    if kind == "place":
        shown, value = [int(n) for n in re.findall(r"(?<![Cc]hữ )[Ss]ố\s+(\d+)", prompt)], task.get("value")
        return (shown, value, value in shown) if shown else None
    if kind == "compare":
        blank = BLANK.search(prompt)
        shown, declared = [int(n) for n in blank.groups()] if blank else [], task.get("values")
    elif kind == "order":
        series = SERIES.search(prompt)
        shown, declared = sorted(_numbers(series.group(0))) if series else [], task.get("answer")
        if isinstance(declared, list) and all(type(n) is int for n in declared):
            declared = sorted(declared)
    elif kind == "measurement":
        marks = [int(n) for n in re.findall(r"vạch\s+(\d+)", prompt)]
        shown, declared = sorted(marks) if len(marks) == 2 else [], task.get("positions_cm")
    elif kind == "clock":
        hands = re.search(r"kim phút\D+(\d+)\D+kim giờ\D+(\d+)", prompt)
        shown, declared = [int(n) for n in hands.groups()] if hands else [], [12, task.get("hour")]
    else:
        return None
    return (shown, declared, shown == declared) if shown else None


def _is_open_sum(equation):
    left, right = equation.split("=")
    return bool(re.search(r"[+-]", equation) and (not right.strip() or re.search(rf"\?|{GAP}", equation)))


def _is_wrong_kind(kind, prompt):
    """True when the prompt prints a sum or a comparison and this kind of question recomputes something else."""
    prompt = RANGE.sub("", prompt)
    compare = COMPARISON.search(prompt)
    solve = UNSOLVED.search(prompt) or any(_is_open_sum(equation) for equation in EQUATION.findall(prompt))
    # 3 ... 1 = 2 asks for + or -, not for a comparison.
    sign = compare and (re.match(r"(?:\s*[+-]\s*\d+)*\s*=", prompt[compare.end():])
                        or re.search(r"=\s*(?:\d+\s*[+-]\s*)*$", prompt[:compare.start()]))
    if kind == "arithmetic":
        return bool(compare and not sign)
    if kind == "compare":
        return bool(sign or solve and not compare)
    return bool(solve or compare)


def check_prompt(task):
    """Return errors and whether the prompt shows something the key can be compared with."""
    if not isinstance(task, dict) or not isinstance(task.get("prompt"), str):
        return [], False
    errors, prompt = [], task["prompt"].translate(MINUS)
    kind = task.get("kind")
    if _is_wrong_kind(kind, prompt):
        errors.append(f"PROMPT_KIND: the prompt shows a sum or a comparison, which {kind} does not recompute")
    pair = _shown(task, prompt)
    if pair and not pair[2]:
        errors.append(f"PROMPT_KEY: prompt shows {pair[0]}; key uses {pair[1]}")
    criterion, answer = task.get("criterion"), task.get("answer")
    if isinstance(criterion, str):
        criterion = criterion.translate(MINUS)
        errors.extend(f"FALSE_STATEMENT: criterion says {s!r}" for s in false_statements(criterion))
        stated = re.match(r"(?:Kết quả|Số)\s+(\d+)\s*(?:[.;]|$)", criterion)
        if stated and type(answer) is int and int(stated.group(1)) != answer:
            errors.append(f"CRITERION_KEY: criterion says {stated.group(1)}; key says {answer}")
    return errors, pair is not None


def _practice_results(prompt, answer):
    """Pair each unsolved sum in the prompt with the result the answer gives; None if that is a guess."""
    expressions = UNSOLVED.findall(prompt)
    expected = [_value(e) for e in expressions]
    declared, results = {}, []
    for part in filter(None, (p.strip(" .") for p in answer.split(";"))):
        statements = STATEMENT.findall(part)
        if part.isdecimal():
            results.append(int(part))
        elif not statements:
            return None
        for side in (side for statement in statements for side in re.split(r"[=<>]", statement)):
            same = [i for i, e in enumerate(expressions) if i not in declared
                    and _expression_matches(side, _numbers(e), _signs(e))]
            if same:
                declared[same[0]] = expected[same[0]]
    # Bare numbers answer the sums that no equation has answered, in the order they are printed.
    open_sums = [i for i in range(len(expressions)) if i not in declared]
    if len(results) > len(open_sums):
        return None
    declared.update(zip(open_sums, results))
    return ([declared[i] for i in sorted(declared)], expected) if declared else None


def _uses_numbers_of(statement, prompt):
    sums = [side for side in re.split(r"[=<>]", statement) if _signs(side)]
    return not Counter(_numbers(sums[0] if sums else statement)) - Counter(_numbers(prompt))


def check_practice(practice):
    """Return errors and whether the practice answer states a result that can be recomputed."""
    if not isinstance(practice, dict):
        return [], False
    if any(not isinstance(practice.get(k), str) or not practice[k].strip() for k in ("prompt", "answer")):
        return ["PRACTICE_TEXT: prompt and answer must be text"], False
    prompt, answer = (practice[k].translate(MINUS) for k in ("prompt", "answer"))
    errors = [f"FALSE_STATEMENT: answer says {s!r}" for s in false_statements(answer)]
    results = _practice_results(prompt, answer)
    if results and results[0] != results[1]:
        errors.append(f"PRACTICE_KEY: declared {results[0]}; recomputed {results[1]}")
    if UNSOLVED.search(prompt):
        return errors, results is not None
    return errors, any(_uses_numbers_of(s, prompt) for s in STATEMENT.findall(answer))
