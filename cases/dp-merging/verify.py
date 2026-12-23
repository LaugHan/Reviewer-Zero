"""Compare the printed task scores in arXiv:2310.02575v2 and arXiv:2608.26655v1."""

import re
import subprocess
import sys
from itertools import permutations

METHODS = ("Individual", "Weight Averaging", "RegMean", "Task Arithmetic", "Ties-Merging")


def scores(pdf, page, prefix):
    text = subprocess.check_output(
        ["pdftotext", "-layout", "-f", str(page), "-l", str(page), pdf, "-"],
        encoding="utf-8",
    )
    rows = []
    for method in METHODS:
        label = (prefix + method).lower()
        matches = []
        for line in text.splitlines():
            if line.strip().lower().startswith(label):
                values = re.findall(r"\b\d+\.\d\b", line)
                if len(values) == 9:
                    matches.append([int(v.replace(".", "")) for v in values[:8]])
        if len(matches) != 1:
            raise ValueError(f"Expected one {label} row on page {page}, found {len(matches)}")
        rows.append(matches[0])
    return rows


if __name__ == "__main__":
    ada_pdf, dp_pdf = sys.argv[1:]
    ada = scores(ada_pdf, 7, "")
    vision = scores(dp_pdf, 16, "DP + ")
    glue = scores(dp_pdf, 18, "DP + ")
    print("Weight Averaging differences (pp)", [(v - a) / 10 for v, a in zip(vision[1], ada[1])])
    for method, source, target in zip(METHODS, ada, glue):
        pairs = list(zip(source, target))
        print(method, "tenths", sum(a % 10 == b % 10 for a, b in pairs),
              "equal", sum(a == b for a, b in pairs))

    counts = [
        sum(a[j] % 10 == b[i] % 10 for a, b in zip(ada, glue) for i, j in enumerate(order))
        for order in permutations(range(8))
    ]
    print("Printed order", counts[0], "best other order", max(counts[1:]))
