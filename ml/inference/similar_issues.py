import os
import time
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient

class SimilarIssueSearcher:
    def __init__(self):
        print("Loading SentenceTransformer model 'all-MiniLM-L6-v2'...")
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        
        qdrant_dir = os.path.join("backend", "app", "qdrant_data")
        self.client = QdrantClient(path=qdrant_dir)
        self.collection_name = "similar_issues"

    def find_similar_issues(self, query_text, top_k=5):
        # 1. Embed query
        start_time = time.perf_counter()
        query_vector = self.model.encode([query_text])[0]
        embed_time = time.perf_counter() - start_time
        
        # 2. Search Qdrant
        search_start = time.perf_counter()
        hits = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_vector.tolist(),
            limit=top_k
        )
        search_time = time.perf_counter() - search_start
        
        # 3. Format results
        results = []
        for hit in hits:
            payload = hit.payload
            results.append({
                "issue_id": payload.get("key"),
                "summary": payload.get("summary"),
                "resolution_time_days": payload.get("resolution_time_days"),
                "resolution_status": payload.get("status"),
                "similarity_score": hit.score
            })
            
        metrics = {
            "embed_time_ms": embed_time * 1000,
            "search_time_ms": search_time * 1000,
            "total_latency_ms": (embed_time + search_time) * 1000
        }
            
        return results, metrics

if __name__ == "__main__":
    searcher = SimilarIssueSearcher()
    
    test_query = "Kafka topic consumer lag is spiking during high load causing alerts"
    print(f"\nTest Query: '{test_query}'")
    
    results, metrics = searcher.find_similar_issues(test_query, top_k=5)
    
    print("\nResults:")
    for i, res in enumerate(results):
        print(f"{i+1}. [{res['issue_id']}] {res['summary']}")
        print(f"   Status: {res['resolution_status']} | Time: {res['resolution_time_days']:.2f} days")
        print(f"   Similarity: {res['similarity_score']:.4f}\n")
        
    print(f"Latency: Embedding = {metrics['embed_time_ms']:.2f}ms, Search = {metrics['search_time_ms']:.2f}ms")
