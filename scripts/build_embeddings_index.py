import pandas as pd
import numpy as np
import os
import time
import kagglehub
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

def build_index():
    print("Loading Phase 3 features to get resolved issues...")
    features_path = os.path.join("ml", "data", "features.csv")
    df_features = pd.read_csv(features_path, parse_dates=['timestamp'])
    
    # Get the final state of each issue (the latest snapshot)
    df_latest = df_features.sort_values(by=['key', 'timestamp']).groupby('key').last().reset_index()
    
    # We only index issues that are fully resolved
    resolved_keys = df_latest['key'].unique()
    
    print("Downloading/Locating original dataset via kagglehub...")
    dataset_path = kagglehub.dataset_download("tedlozzo/apaches-jira-issues")
    issues_path = os.path.join(dataset_path, "issues.csv")
    
    print("Loading issues for summary and description...")
    issues = pd.read_csv(issues_path, usecols=['key', 'summary', 'description'], low_memory=False)
    
    # Merge
    merged = pd.merge(df_latest, issues, on='key', how='inner')
    
    # Sort chronologically by the snapshot timestamp (resolution/closure proxy)
    merged = merged.sort_values(by='timestamp', ascending=False)
    
    # Sample the latest 50,000 issues for speed
    n_samples = min(50000, len(merged))
    print(f"Sampling the most recent {n_samples} resolved issues to build the index...")
    merged = merged.head(n_samples).copy()
    
    # Handle NaNs in text
    merged['summary'] = merged['summary'].fillna("")
    merged['description'] = merged['description'].fillna("")
    
    # Create the text to embed
    merged['embed_text'] = merged['summary'] + " . " + merged['description']
    
    print("Loading SentenceTransformer model 'all-MiniLM-L6-v2'...")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    print(f"Encoding {n_samples} issues (this may take a few minutes)...")
    start_time = time.time()
    embeddings = model.encode(merged['embed_text'].tolist(), show_progress_bar=True, batch_size=64)
    encode_time = time.time() - start_time
    print(f"Encoding completed in {encode_time:.2f} seconds.")
    
    print("Initializing Qdrant locally...")
    qdrant_dir = os.path.join("backend", "app", "qdrant_data")
    os.makedirs(qdrant_dir, exist_ok=True)
    
    client = QdrantClient(path=qdrant_dir)
    collection_name = "similar_issues"
    
    if client.collection_exists(collection_name):
        print(f"Recreating existing collection '{collection_name}'...")
        client.delete_collection(collection_name)
        
    client.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(size=384, distance=Distance.COSINE),
    )
    
    print("Upserting points to Qdrant...")
    points = []
    for idx, (i, row) in enumerate(merged.iterrows()):
        # Clean metadata for JSON serialization
        points.append(
            PointStruct(
                id=idx,  # Just use integer index as ID
                vector=embeddings[idx].tolist(),
                payload={
                    "key": str(row['key']),
                    "summary": str(row['summary']),
                    "resolution_time_days": float(row['total_resolution_time_days']),
                    "status": str(row['current_status'])
                }
            )
        )
    
    # Upsert in batches
    batch_size = 500
    for i in range(0, len(points), batch_size):
        client.upsert(
            collection_name=collection_name,
            points=points[i:i+batch_size]
        )
        
    print(f"Successfully indexed {len(points)} issues into Qdrant.")
    print(f"Throughput: {len(points) / encode_time:.2f} embeddings/sec")

if __name__ == "__main__":
    build_index()
