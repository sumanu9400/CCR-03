from qdrant_client import QdrantClient
client = QdrantClient(":memory:")
print(f"Has search: {hasattr(client, 'search')}")
print(f"Dir: {dir(client)}")
