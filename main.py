import argparse
import sys

from agent import run_agent
from evaluator import run_evaluation
from usage import USAGE


def main() -> None:
    parser = argparse.ArgumentParser(description="CodeCrafts AI Social Media Agent")
    parser.add_argument("idea", nargs="?", help="A content idea for CodeCrafts")
    parser.add_argument("--url", help="Optional article URL to use as source context")
    parser.add_argument("--evaluate", action="store_true", help="Evaluate 10 ideas / 30 drafts")
    args = parser.parse_args()

    # Windows par emoji sahi print hon.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    try:
        if args.evaluate:
            run_evaluation()
        elif args.idea:
            run_agent(args.idea, args.url)
        else:
            parser.error('Provide an idea, e.g. "Why every business needs a website"')
    except (KeyboardInterrupt, SystemExit):
        raise
    except Exception as error:
        
        print(f"ERROR: {error}", file=sys.stderr)
        print("Nothing was scheduled.", file=sys.stderr)
        sys.exit(1)

    print(USAGE.summary())  # cost per run


if __name__ == "__main__":
    main()
