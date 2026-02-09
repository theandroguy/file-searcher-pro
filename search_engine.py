from rapidfuzz import process, fuzz
from db import Database

class SearchEngine:
    def __init__(self, db: Database):
        self.db = db

    def search(self, query, filters=None, limit=20, exact_match=False, sort_by="relevance"):
        """
        Perform a search for the query.
        
        Args:
            query (str): The search string.
            filters (list): List of allowed extensions ['.docx', '.xlsx'] etc.
            limit (int): Max results to return.
            exact_match (bool): If True, use strict substring matching.
            sort_by (str): 'relevance', 'newest', 'oldest', 'name'.
            
        Returns:
            list: List of dictionaries with search results.
        """
        all_docs = self.db.get_all_documents()
        results = []
        
        # filters is a list of extensions e.g. ['.docx', '.xlsx']
        if filters:
            filters = set(f.lower() for f in filters)
        
        lower_query = query.lower()

        for doc_id, path, filename, extension, content, last_modified in all_docs:
            if filters and extension not in filters:
                continue
            
            final_score = 0
            
            if exact_match:
                # Exact Match Logic
                if lower_query in filename.lower():
                    final_score = 100
                elif content and lower_query in content.lower():
                    final_score = 90
                else:
                    continue # No match
            else:
                # Fuzzy Match Logic
                filename_score = fuzz.WRatio(query, filename)
                content_score = 0
                if content and query:
                    content_score = fuzz.partial_ratio(lower_query, content.lower())
                
                final_score = max(filename_score, content_score)
                if final_score < 50: # Threshold
                    continue

            snippet = self.get_snippet(content, query)
            # Fetch last_modified for sorting if needed (not in current tuple, need to fetch or change query)
            # Optimization: The current get_all_documents returns (id, path, filename, extension, content)
            # We might need last_modified from DB. 
            # Let's adjust get_all_documents in DB or fetch here? 
            # Better to fetch it in get_all_documents.
            
            results.append({
                'id': doc_id,
                'filename': filename,
                'path': path,
                'score': final_score,
                'type': extension,
                'snippet': snippet,
                'last_modified': last_modified
            })
        
        # Sort results
        if sort_by == "newest":
            results.sort(key=lambda x: x.get('last_modified', 0), reverse=True)
        elif sort_by == "oldest":
            results.sort(key=lambda x: x.get('last_modified', 0))
        elif sort_by == "name":
            results.sort(key=lambda x: x['filename'].lower())
        else: # relevance
            results.sort(key=lambda x: x['score'], reverse=True)
            
        return results[:limit]

    def get_snippet(self, content, query, window=50):
        """Extract a snippet of text surrounding the match."""
        if not content: return ""
        
        # Find rough location of match (case insensitive)
        lower_content = content.lower()
        lower_query = query.lower()
        
        # Simple string find for snippet generation (fuzzy found it, but we need to show WHERE)
        # If fuzzy found it but exact string isn't there, this might fail to find the exact spot.
        # We'll default to first occurance of first word of query?
        
        start_idx = lower_content.find(lower_query)
        if start_idx == -1:
            # If exact substring not found (because it was a fuzzy match), try finding the first word
            first_word = lower_query.split(' ')[0]
            start_idx = lower_content.find(first_word)
        
        if start_idx == -1:
            # Still not found, just return start of content
            return content[:150] + "..."
            
        start = max(0, start_idx - window)
        end = min(len(content), start_idx + len(query) + window)
        
        snippet = "..." + content[start:end].replace('\n', ' ') + "..."
        return snippet
