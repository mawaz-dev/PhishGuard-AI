"""Aggregate-only CSV export. All labels are controlled constants."""
import csv
import io


def report_csv(report):
    buffer=io.StringIO(newline="")
    writer=csv.writer(buffer)
    writer.writerow(["priority","status","count"])
    for priority in ("low","review","high"):
        for status in ("open","reviewed","dismissed"):
            writer.writerow([priority,status,report["by_priority_and_status"][priority][status]])
    writer.writerow(["all","total_cases",report["total_cases"]])
    writer.writerow(["alerts","total",report["total_alerts"]])
    writer.writerow(["alerts","unacknowledged",report["unacknowledged_alerts"]])
    return buffer.getvalue()
