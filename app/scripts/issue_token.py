from __future__ import annotations

import argparse

from app.auth.jwt import issue_token


def main() -> None:
    p = argparse.ArgumentParser(description="Issue a dev JWT for local testing.")
    p.add_argument("--sub", required=True, help="Subject/user id (e.g., demo-user)")
    p.add_argument("--ttl-minutes", type=int, default=60, help="Token TTL minutes")
    args = p.parse_args()

    token = issue_token(sub=args.sub, ttl_minutes=args.ttl_minutes)
    print(token)


if __name__ == "__main__":
    main()

