from openai import OpenAI
import os
import numpy
import json
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"), 
    api_key=os.getenv("API_KEY"),
)

EMBED_MODEL = os.getenv("EMBED_MODEL")
KB_FOLDER = os.getenv("KB_FOLDER")
VECTOR_STORE_FILE = os.getenv("VECTOR_STORE_FILE")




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




#adding embedding to each chunks
def add_embedding(chunks):
    for chunk in chunks:
        vector = get_embedding(chunk["text"])
        chunk["vector"] = vector
    return chunks

def search(query, chunks, top_k=3):
    results = []
    query_vector = get_embedding(query)
    for chunk in chunks:
        score= cosine_similarity(query_vector, chunk["vector"])
        results.append({
            "source": chunk["source"],
            "text": chunk["text"],
            "score": score,
            "chunk_id": chunk["chunk_id"],
            "size": len(chunk["text"]),
        })
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]


# Take a document and split it into chunks based on double newlines 
def chunk_documents(document):
     chunks=[]
     chunk_id=0 ;
     for part in document["text"].split("\n\n"):
         part = part.strip()
         if part:
             chunks.append({
                 "source": document["source"],
                 "chunk_id": chunk_id,
                 "text": part,
             })
             chunk_id += 1
     return chunks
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



def create_chunks():
    documents = load_documents()
    chunks = []
    
    for document in documents:
        chunks.extend(chunk_documents(document))

    return chunks

def test(user_query , chunks , top_k=3):
    results = search(user_query, chunks, top_k)
    print("\n query: ", user_query)
    for r in results:
       print(f" {r['score']:.2f} - {r['source']} - {r['size']} characters)")
       print(f"text: {r['text']}\n\n")

def save_vector_store(chunks, file_path):
    with open(VECTOR_STORE_FILE, "w", encoding="utf-8") as f:
        json.dump(chunks, f,indent=4)

def load_vector_store(file_path):
    with open(VECTOR_STORE_FILE, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    return chunks

if os.path.exists(VECTOR_STORE_FILE):
    chunks = load_vector_store(VECTOR_STORE_FILE)
    print(f"Loaded {len(chunks)} chunks from vector store {VECTOR_STORE_FILE} with {len(chunks[0]['vector'])} dimensions")
else:
    chunks = create_chunks()  # Assuming you have a function to load chunks
    chunks = add_embedding(chunks)
    save_vector_store(chunks, VECTOR_STORE_FILE)
    print(f"Created and saved {len(chunks)} chunks to vector store {VECTOR_STORE_FILE}")


 
print(f"we have embedded {len(chunks)} chunks from the knowledge base")

user_query = "how many days of maternity leave is available?"

test(user_query, chunks)
