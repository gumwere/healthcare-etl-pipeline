import pandas as pd

def calculate_quality_score(reports):

    total_checks = 0
    passed_checks = 0

    for report in reports:
        for check in report.checks:
            total_checks += 1
            if check["passed"]:
                passed_checks += 1

    score = (passed_checks / total_checks) * 100

    return round(score, 2)