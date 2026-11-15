from openai import OpenAI
import os
import numpy

from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"), 
    api_key=os.getenv("API_KEY"),
)

EMBED_MODEL = os.getenv("EMBED_MODEL")
KB_FOLDER = os.getenv("KB_FOLDER")





def get_embedding(text):
    response = client.embeddings.create(
        model=EMBED_MODEL,
        input=text,
    )
    return response.data[0].embedding

#getting cosine similarity between two vectors
def cosine_similarity(A,B):
    dot_prod=numpy.dot(A,B)
    norm_a=numpy.linalg.norm(A)
    norm_b=numpy.linalg.norm(B)
    return dot_prod/(norm_a*norm_b)


#loading documents from knowledge base folder
def load_documents():
    documents = []
    for file in os.listdir(KB_FOLDER):
        if file.endswith(".txt"):
            # WITH Keyword helps to automatically close the file after reading it  
            with open(os.path.join(KB_FOLDER, file), "r", encoding="utf-8") as f:
                documents.append({
                "source": file,
                "text": f.read(),
            })
    return documents
#adding embedding to each document
def add_embedding(documents):
    for doc in documents:
        vector = get_embedding(doc["text"])
        doc["vector"] = vector
    return documents

def search(query, documents, top_k=3):
    results = []
    query_vector = get_embedding(query)
    for doc in documents:
        score= cosine_similarity(query_vector, doc["vector"])
        results.append({
            "source": doc["source"],
            "text": doc["text"],
            "score": score,
            "size": len(doc["text"]),
        })
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]


def test(user_query , documents , top_k=3):
    results = search(user_query, documents, top_k)
    print("\n query: ", user_query)
    for r in results:
       print(f" {r['score']:.2f} - {r['source']} - {r['size']} characters)")

documents = load_documents()
documents = add_embedding(documents)

user_query = "how many days of maternity leave is available?"

test(user_query, documents)
