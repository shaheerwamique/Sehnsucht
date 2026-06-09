from tavily import Client as TavilyClient
from typing import List, Dict, Any
from ..core.config import settings


class TavilyService:
    def __init__(self, api_key: str | None = None):
        key = api_key or settings.tavily_api_key
        if key and TavilyClient is not None:
            self.client = TavilyClient(api_key=key)
        else:
            self.client = None

    def research(self, query: str) -> List[Dict[str, Any]]:
        if not self.client:
            return []
        # lightweight wrapper
        resp = self.client.search(query)
        return resp or []
