"""
FAQ Chatbot Backend Server
A FastAPI-based NLP chatbot using NLTK and Scikit-learn for intent matching.
"""

import json
import string
from typing import Dict, List

import nltk
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize
from pydantic import BaseModel
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

try:
    nltk.data.find('corpora/wordnet')
except LookupError:
    nltk.download('wordnet')

try:
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    nltk.download('punkt_tab')

# Initialize FastAPI app
app = FastAPI(title="FAQ Chatbot API", version="1.0.0")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Initialize NLP components
lemmatizer = WordNetLemmatizer()
stop_words = set(stopwords.words('english'))

# Global variables for FAQ data
faq_data: List[Dict] = []
faq_questions: List[str] = []
vectorizer: TfidfVectorizer = None
question_vectors = None


# Pydantic model for request validation
class UserMessage(BaseModel):
    """Schema for user message input."""
    message: str


def load_faq_data() -> None:
    """
    Load FAQ data from JSON file and initialize the vectorizer.
    This function is called once at startup to prepare the knowledge base.
    """
    global faq_data, faq_questions, vectorizer, question_vectors
    
    try:
        with open('data.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            faq_data = data.get('faqs', [])
            
        if not faq_data:
            raise ValueError("No FAQs found in data.json")
            
        # Extract all questions for vectorization
        faq_questions = [faq['question'] for faq in faq_data]
        
        # Preprocess all questions
        processed_questions = [preprocess_text(q) for q in faq_questions]
        
        # Initialize and fit the TF-IDF vectorizer
        vectorizer = TfidfVectorizer(
            lowercase=True,
            max_features=500,
            ngram_range=(1, 2)  # Use unigrams and bigrams
        )
        
        # Transform questions into TF-IDF vectors
        question_vectors = vectorizer.fit_transform(processed_questions)
        
        print(f"✓ Successfully loaded {len(faq_data)} FAQs")
        
    except FileNotFoundError:
        print("✗ Error: data.json file not found!")
        raise
    except json.JSONDecodeError:
        print("✗ Error: Invalid JSON format in data.json!")
        raise
    except Exception as e:
        print(f"✗ Error loading FAQ data: {str(e)}")
        raise


def preprocess_text(text: str) -> str:
    """
    Preprocess text using NLP techniques:
    1. Convert to lowercase
    2. Tokenize
    3. Remove punctuation
    4. Remove stopwords
    5. Lemmatize
    
    Args:
        text: Raw input text string
        
    Returns:
        Preprocessed text string ready for vectorization
    """
    # Convert to lowercase
    text = text.lower()
    
    # Tokenize
    tokens = word_tokenize(text)
    
    # Remove punctuation and stopwords, then lemmatize
    processed_tokens = [
        lemmatizer.lemmatize(token)
        for token in tokens
        if token not in string.punctuation and token not in stop_words
    ]
    
    # Join tokens back into a string
    return ' '.join(processed_tokens)


def get_best_match(user_query: str, similarity_threshold: float = 0.5) -> Dict:
    """
    Find the best matching FAQ answer using cosine similarity.
    
    Args:
        user_query: The user's question/message
        similarity_threshold: Minimum similarity score to consider a match (0.0 to 1.0)
        
    Returns:
        Dictionary containing the answer and confidence score
    """
    # Preprocess the user query
    processed_query = preprocess_text(user_query)
    
    # Transform query into TF-IDF vector
    query_vector = vectorizer.transform([processed_query])
    
    # Calculate cosine similarity with all FAQ questions
    similarities = cosine_similarity(query_vector, question_vectors).flatten()
    
    # Get the index of the highest similarity score
    best_match_idx = similarities.argmax()
    best_similarity = similarities[best_match_idx]
    
    # Check if similarity meets threshold
    if best_similarity >= similarity_threshold:
        return {
            "answer": faq_data[best_match_idx]['answer'],
            "confidence": float(best_similarity),
            "matched_question": faq_questions[best_match_idx]
        }
    else:
        return {
            "answer": "I'm sorry, I don't understand that question. Could you please rephrase it or ask something else about the Smart Watch?",
            "confidence": float(best_similarity),
            "matched_question": None
        }


@app.on_event("startup")
async def startup_event():
    """Load FAQ data when the server starts."""
    load_faq_data()


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """Serve the main chat interface."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/get_response")
async def get_response(user_message: UserMessage) -> Dict:
    """
    API endpoint to process user messages and return chatbot responses.
    
    Args:
        user_message: Pydantic model containing the user's message
        
    Returns:
        Dictionary with the bot's response and metadata
        
    Raises:
        HTTPException: If message is empty or processing fails
    """
    try:
        # Validate input
        if not user_message.message or not user_message.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # Get best matching answer
        result = get_best_match(user_message.message)
        
        return {
            "status": "success",
            "response": result['answer'],
            "confidence": result['confidence'],
            "matched_question": result['matched_question']
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error processing message: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "total_faqs": len(faq_data)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)