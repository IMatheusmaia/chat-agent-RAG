import os
import gradio as gr
from google import genai
from google.genai import types
from langsmith import wrappers
from dotenv import load_dotenv
from docs.paths import paths_pdf
from utils.rag import RAGEngine

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

modelClient = genai.Client()

lang_smith_client = wrappers.wrap_gemini(
        modelClient,
        tracing_extra={
            "tags": ["gemini", "python"],
            "metadata": {
                "integration": "google-genai",
            },
        },
    )


with open ('./prompt/instructions.md', 'r', encoding='utf-8') as f:
    system_instructions = f.read()

chat = modelClient.chats.create(
    model="gemini-2.5-flash",
    config= types.GenerateContentConfig(
        system_instruction=system_instructions,
        temperature=1.9,
        top_p=0.9,
        top_k=50,
        max_output_tokens=1548,
    )
)

print("Inicializando RAG Engine...")
rag = RAGEngine(paths_pdf, api_key=GEMINI_API_KEY)

def generate_answer(user_message, history):
    try:
        retriveled_ctx = rag.search_context(user_message)
        mensagem_com_contexto = f"""

        Mensagem do usuário:
        {user_message}
        
        Contexto relevante:        
        {retriveled_ctx}

        Responda a  mensagem do usuário utilizando o contexto encontrado, se necessário.
        """
        response = chat.send_message(mensagem_com_contexto)
        return response.text
    except Exception as err:
        return f"Erro: {str(err)}"
    

ui = gr.ChatInterface(
    fn=generate_answer,
    title='Assistente Virtual de Aprendizagem AILA',
    description='Gradio Chat Agent UI.'
)

if __name__ == "__main__":
    ui.launch(share=True)