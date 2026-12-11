import argparse


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="stuck-candidates",
        description="Prepare hiring follow-up drafts from a Discovered export.",
    )
    parser.parse_args()


if __name__ == "__main__":
    main()
