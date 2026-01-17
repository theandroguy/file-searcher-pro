from rapidfuzz import process, fuzz
from db import Database

class SearchEngine:
    def __init__(self, db: Database):
        self.db = db

    def search(self, query, filters=None, limit=20):
        """
        Perform a fuzzy search for the query.
        
        Args:
            query (str): The search string.
            filters (list): List of allowed extensions ['.docx', '.xlsx'] etc.
            limit (int): Max results to return.
            
        Returns:
            list: List of dictionaries with search results.
        """
        # Fetch all candidate documents
        # Optimization: In a real large-scale production app, we wouldn't load all text into memory.
        # We might use FTS5 (SQLite Full Text Search) for exact words, then re-rank.
        # But for "fuzzy" search (typos) across 10k files, we need to compare strings.
        # We'll fetch all content. If memory is an issue, we'd need a more complex index (like n-grams).
        
        # Let's try a hybrid approach:
        # 1. Fetch metadata + content.
        # 2. Filter by extension if needed.
        # 3. Score against filename AND content.
        
        all_docs = self.db.get_all_documents()
        results = []
        
        # filters is a list of extensions e.g. ['.docx', '.xlsx']
        if filters:
            # Normalize filters
            filters = set(f.lower() for f in filters)
        
        for doc_id, path, filename, extension, content in all_docs:
            if filters and extension not in filters:
                continue
            
            # Score filename (higher weight for filename match)
            # using WRatio for best partial/token set matching
            filename_score = fuzz.WRatio(query, filename)
            
            # Score content
            # Content might be huge, creating a token set ratio or partial ratio is expensive.
            # Let's extract best snippet first? 
            # Actually, standard process.extractOne is good but we need to scan the whole text.
            # partial_ratio is good for finding needle in haystack.
            
            content_score = 0
            if content and query:
                # Limit content scan to first N chars if too slow? 
                # For now, let's try full partial_ratio.
                # Optimization: Check if all query characters are roughly present? 
                # Or just run partial_ratio.
                content_score = fuzz.partial_ratio(query.lower(), content.lower())
            
            # Final score: Weighted average or Max?
            # If filename matches perfectly, that's great. If content matches perfectly, also great.
            final_score = max(filename_score, content_score)
            
            if final_score > 50: # Threshold
                snippet = self.get_snippet(content, query)
                results.append({
                    'id': doc_id,
                    'filename': filename,
                    'path': path,
                    'score': final_score,
                    'type': extension,
                    'snippet': snippet
                })
        
        # Sort by score descending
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
