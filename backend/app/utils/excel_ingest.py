import pandas as pd
from typing import List, Dict

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except Exception:
    RecursiveCharacterTextSplitter = None


def read_testcases_excel(path: str, sheet_name: str | None = None) -> List[Dict]:
    df = pd.read_excel(path, sheet_name=sheet_name, engine="openpyxl")
    out = []
    for _, row in df.fillna("").iterrows():
        steps = str(row.get("steps", ""))
        # split steps into smaller chunks if long
        pieces = [steps]
        if RecursiveCharacterTextSplitter is not None and steps:
            splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=50)
            pieces = splitter.split_text(steps)
        for idx, p in enumerate(pieces):
            out.append({
                "test_case_id": str(row.get("test_case_id") or row.get("id") or ""),
                "name": row.get("name", ""),
                "component": row.get("component", ""),
                "steps": p,
                "expected_results": row.get("expected_results", ""),
                "linked_ticket_ids": row.get("linked_ticket_ids", ""),
                "chunk_index": idx,
            })
    return out
