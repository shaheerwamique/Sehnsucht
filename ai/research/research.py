"""
Research Layer - External web research integration

Responsibilities:
- Query external knowledge bases
- Gather documentation and release notes
- Search for known issues in public forums
- Supplement local knowledge with web context

Libraries:
- tavily-python (web search API)
"""
from typing import List, Dict, Any, Optional
import os

try:
    from tavily import Client as TavilyClient
except ImportError:
    TavilyClient = None


class ResearchService:
    """Web research integration via Tavily API."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize research service.
        
        Args:
            api_key: Tavily API key (or use TAVILY_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("TAVILY_API_KEY")
        self.client = None
        
        if self.api_key and TavilyClient is not None:
            self.client = TavilyClient(api_key=self.api_key)
    
    def search_issue(
        self,
        query: str,
        max_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """Search web for issue-related information.
        
        Args:
            query: Search query
            max_results: Maximum results to return
            
        Returns:
            List of search results with title, URL, snippet
        """
        if self.client is None:
            return []
        
        try:
            response = self.client.search(
                query=query,
                max_results=max_results,
                search_depth="basic",
            )
            
            results = []
            for result in response.get("results", []):
                results.append({
                    "title": result.get("title", ""),
                    "url": result.get("url", ""),
                    "snippet": result.get("content", ""),
                    "source": "web",
                })
            
            return results
        except Exception as e:
            print(f"Research error: {e}")
            return []
    
    def search_documentation(
        self,
        library_or_framework: str,
        query: str,
    ) -> List[Dict[str, Any]]:
        """Search for documentation references.
        
        Args:
            library_or_framework: Name of library/framework
            query: What to search for
            
        Returns:
            Documentation references
        """
        search_query = f"site:docs.* OR site:github.com {library_or_framework} {query}"
        return self.search_issue(search_query, max_results=3)
    
    def search_known_issues(
        self,
        component: str,
        version: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Search for known issues in a component.
        
        Args:
            component: Component name
            version: Optional version number
            
        Returns:
            Known issues from public forums/issue trackers
        """
        q = f"known issues {component}"
        if version:
            q += f" {version}"
        q += " site:github.com OR site:stackoverflow.com OR site:issues"
        
        return self.search_issue(q, max_results=5)
