"""Run ingestion end-to-end for provided sources.

Usage:
  python run_ingest.py --tickets PATH --testcases PATH --pdfs PATH --repo PATH
"""
import argparse
import asyncio
from backend.app.services.ingestion import IngestionService


async def main(args):
    svc = IngestionService()
    if args.tickets:
        print("Ingesting tickets...", args.tickets)
        await svc.ingest_tickets(args.tickets)
    if args.testcases:
        print("Ingesting testcases...", args.testcases)
        await svc.ingest_testcases(args.testcases)
    if args.pdfs:
        print("Ingesting pdf...", args.pdfs)
        await svc.ingest_pdfs(args.pdfs)
    if args.repo:
        print("Ingesting repository...", args.repo)
        await svc.ingest_repository(args.repo)
    print("Ingestion completed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tickets", help="Path to tickets JSON")
    parser.add_argument("--testcases", help="Path to testcases spreadsheet (.xlsx)")
    parser.add_argument("--pdfs", help="Path to PDF file")
    parser.add_argument("--repo", help="Path to repository folder")
    args = parser.parse_args()
    asyncio.run(main(args))
