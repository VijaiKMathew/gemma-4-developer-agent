#!/usr/bin/env python3
"""
Automated UTC-Reset Submitter for Gemma 4 Developer Agent.
Polls every 60s until 00:00:00 UTC (or until daily quota opens) and immediately dispatches the target candidate.
"""
import sys
import time
import datetime
import subprocess

def log(msg: str):
    print(f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)

def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "S34"
    hypothesis = sys.argv[2] if len(sys.argv) > 2 else f"Automated reset dispatch for {tag}"

    log(f"Starting auto-submitter daemon for candidate: {tag}")
    log(f"Hypothesis: {hypothesis}")

    while True:
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        reset_utc = (now_utc + datetime.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        remaining_s = (reset_utc - now_utc).total_seconds()

        if remaining_s <= 5 or remaining_s >= 86390:
            log("00:00:00 UTC reached! Attempting submission...")
            cmd = [
                "uv", "run", "python", "-m", "harness.submit",
                "--tag", tag,
                "--hypothesis", hypothesis
            ]
            res = subprocess.run(cmd, capture_output=True, text=True)
            log("STDOUT: " + res.stdout)
            log("STDERR: " + res.stderr)
            if res.returncode == 0 and "submitted" in res.stdout.lower():
                log(f"SUCCESS: {tag} submitted successfully!")
                return 0
            else:
                log("Submission attempt did not complete, waiting 30s before retry...")
                time.sleep(30)
        else:
            hours = remaining_s / 3600.0
            log(f"Current UTC: {now_utc.strftime('%H:%M:%S')}. {hours:.2f} hours remaining until 00:00 UTC reset. Sleeping 60s...")
            time.sleep(60)

if __name__ == "__main__":
    sys.exit(main())
