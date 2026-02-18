# AILA - Artificial Intelligence Learning Assistant

Assistente virtual educacional de alta performance para aprendizado de tecnologias, construído com RAG (Retrieval-Augmented Generation) e monitoramento via LangSmith.

## Descrição

AILA é um chatbot especializado em responder perguntas sobre IA e Dados, Desenvolvimento, Cloud & Infra e Serviços de TI. O sistema utiliza arquitetura RAG para recuperar contexto relevante de documentos PDF técnicos e gerar respostas precisas e objetivas.

### Características Principais

- Respostas técnicas e sintéticas em menos de 10 segundos de leitura
- Recuperação de contexto via RAG utilizando embeddings semânticos
- Monitoramento completo de traces via LangSmith
- Interface web moderna via Gradio
- Sistema de instruções com Few-Shot prompting

## Arquitetura

```
┌─────────────────────────────────────────────────────────────────┐
│                        Camada de Interface                       │
│                     Gradio Web UI (Chat Interface)               │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Camada de Orquestração                    │
│                        agent.py                                  │
│  - Sistema de instruções (system prompt)                         │
│  - Injeção de contexto RAG na mensagem do usuário              │
│  - Integração com LangSmith para tracing                         │
└──────────────┬────────────────────────────────┬─────────────────┘
               │                                │
               ▼                                ▼
┌──────────────────────────────┐  ┌───────────────────────────────┐
│   Google Generative AI       │  │         RAG Engine             │
│   (gemini-2.5-flash)         │  │         utils/rag.py           │
│                              │  │                               │
│  - LLM Principal             │  │  1. Carregamento de PDFs      │
│  - Geração de Respostas      │  │  2. Chunking (text splitter)  │
│  - System Instructions       │  │  3. Embedding Generation      │
└──────────────────────────────┘  │  4. FAISS Vector Store        │
                                   │  5. Semantic Search           │
                                   └──────────────┬────────────────┘
                                                  │
                                                  ▼
                                   ┌───────────────────────────────┐
                                   │   Camada de Infraestrutura    │
                                   │                               │
                                   │  - LangSmith (Tracing)        │
                                   │  - FAISS (Vector DB)          │
                                   │  - Google AI (Embeddings)     │
                                   └───────────────────────────────┘
```

## Bibliotecas e Tecnologias

### Core - LLM e Embeddings

| Biblioteca | Versão | Propósito |
|------------|--------|-----------|
| **google-genai** | latest | Cliente oficial para acessar a API Google Generative AI (Gemini 2.5 Flash) |
| **langchain-google-genai** | latest | Integração LangChain com Google GenAI para embeddings (gemini-embedding-001) |

### RAG (Retrieval-Augmented Generation)

| Biblioteca | Propósito |
|------------|-----------|
| **langchain** | Framework principal para orquestração de LLMs e RAG |
| **langchain-community** | Integradores de comunidade (document loaders, retrievers) |
| **langchain-text-splitters** | `RecursiveCharacterTextSplitter` para dividir documentos em chunks |
| **langchain-huggingface** | Acesso a modelos HuggingFace (sentença-transformers) |
| **pypdf** | `PyPDFLoader` para extração de texto de arquivos PDF |
| **faiss-cpu** | Vector store otimizado para busca similiar (CPU version) |
| **sentence-transformers** | Modelos de embeddings baseados em BERT (alternativa aos da Google) |

### Monitoramento e Observabilidade

| Biblioteca | Propósito |
|------------|-----------|
| **langsmith** | Plataforma de observabilidade para monitorar traces, avaliações e debugging de LLMs |
| **langsmith.wrappers** | Wrapper `wrap_gemini()` para instrumentar automaticamente chamadas à API do Gemini |

### Interface de Usuário

| Biblioteca | Propósito |
|------------|-----------|
| **gradio** | Interface web interativa para chatbot (ChatInterface) |
| **streamlit** | Framework alternativo para dashboards e apps de ML (incluído como opção) |

### Utilitários

| Biblioteca | Propósito |
|------------|-----------|
| **python-dotenv** | Gerenciamento de variáveis de ambiente via arquivo `.env` |
| **mcp** | Model Context Protocol (suporte a context switching) |
| **protobuf** | Protocol Buffers (dependência do google-genai) |

## Fluxo de Execução

### 1. Inicialização

```python
# agent.py:8-23
# Carregamento de variáveis de ambiente
load_dotenv()

# Criação do cliente Gemini com wrapping do LangSmith
lang_smith_client = wrappers.wrap_gemini(
    modelClient,
    tracing_extra={
        "tags": ["gemini", "python"],
        "metadata": {"integration": "google-genai"},
    },
)

# Configuração do modelo com system instructions
chat = modelClient.chats.create(
    model="gemini-2.5-flash",
    config=types.GenerateContentConfig(
        system_instruction=system_instructions,
        temperature=1.9,
        top_p=0.9,
        top_k=50,
        max_output_tokens=1548,
    )
)
```

### 2. Inicialização do RAG Engine

```python
# agent.py:40-41
rag = RAGEngine(paths_pdf, api_key=GEMINI_API_KEY)

# utils/rag.py:8-37
class RAGEngine:
    def __init__(self, pdf_paths, api_key):
        # 1. Carregamento de PDFs
        docs = []
        for path in pdf_paths:
            loader = PyPDFLoader(path)
            docs.extend(loader.load())

        # 2. Chunking (divisão em pedaços)
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
        )
        split = text_splitter.split_documents(docs)

        # 3. Geração de Embeddings
        embeddings = GoogleGenerativeAIEmbeddings(
            model='models/gemini-embedding-001',
            google_api_key=self.api_key
        )

        # 4. Criação do Vector Store (FAISS)
        self.vector_store = FAISS.from_documents(
            documents=split, embedding=embeddings
        )

        # 5. Configuração do Retriever
        self.retriever = self.vector_store.as_retriever(search_kwargs={"k": 3})
```

### 3. Processamento de Mensagem

```python
# agent.py:43-59
def generate_answer(user_message, history):
    # 1. Busca contextual via RAG
    retriveled_ctx = rag.search_context(user_message)

    # 2. Injeção do contexto na prompt
    mensagem_com_contexto = f"""
        Mensagem do usuário: {user_message}
        Contexto relevante: {retriveled_ctx}
        Responda a mensagem do usuário utilizando o contexto encontrado.
    """

    # 3. Geração da resposta pelo LLM
    response = chat.send_message(mensagem_com_contexto)
    return response.text
```

## Documentos de Conhecimento

O RAG Engine carrega os seguintes eBooks técnicos:

- `Ebook Apis Llm.pdf` - APIs para Large Language Models
- `Ebook Aplicacoes RAG Avaliacao.pdf` - Aplicações RAG e Avaliação
- `Ebook IA Etica.pdf` - Ética em Inteligência Artificial
- `Ebook IA Generativa.pdf` - IA Generativa
- `Ebook MCP Model Context Protocol.pdf` - Model Context Protocol
- `Ebook Prompt Engineering.pdf` - Prompt Engineering
- `Ebook RAG Contextual.pdf` - RAG Contextual
- `Ebook Vetorizacao Embeddings.pdf` - Vetorização e Embeddings

## Configuração do Ambiente

### Pré-requisitos

- Python 3.10 ou superior
- pip (gerenciador de pacotes Python)
- Conta Google Cloud com acesso à API Gemini
- Conta LangSmith (opcional, para monitoramento)

### Passo 1: Clonar o Repositório

```bash
git clone <URL-DO-REPOSITORIO>
cd mcp-class
```

### Passo 2: Criar Ambiente Virtual

```bash
# Criar o ambiente virtual (nome: .venv)
python3 -m venv .venv

# Ativar o ambiente virtual
# Linux/Mac:
source .venv/bin/activate

# Windows:
.venv\Scripts\activate
```

### Passo 3: Instalar Dependências

```bash
pip install -r requirements.txt
```

### Passo 4: Configurar Variáveis de Ambiente

Crie um arquivo `.env` baseado no exemplo fornecido:

```bash
cp .env.exemple .env
```

Edite o arquivo `.env` com suas credenciais:

```env
GEMINI_API_KEY=<YOUR_GOOGLE_AI_API_KEY>
LANGSMITH_TRACING=true
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_API_KEY=<your-langsmith-api-key>
LANGSMITH_PROJECT="Geração Tech"
```

#### Como obter as API Keys:

1. **Google Gemini API Key:**
   - Acesse [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Crie uma nova API key
   - Copie para o arquivo `.env`

2. **LangSmith API Key:**
   - Acesse [LangSmith](https://smith.langchain.com/)
   - Crie uma conta (plano gratuito disponível)
   - Gere uma API key em Settings > API Keys
   - Crie um projeto para monitorar suas traces

### Passo 5: Preparar os Documentos

Certifique-se de que os arquivos PDF estejam na pasta `src/docs/`:

```bash
ls src/docs/
# Deve listar os 8 eBooks mencionados acima
```

## Execução do Projeto

### Execução com Interface Gradio

```bash
python src/agent.py
```

A interface estará disponível em `http://127.0.0.1:7860` (ou URL pública via `share=True`).

### Monitoramento via LangSmith

Após executar o projeto, acesse o [Dashboard LangSmith](https://smith.langchain.com/) para:

- Visualizar traces de todas as chamadas ao Gemini
- Analisar latência e custos
- Comparar diferentes versões de prompts
- Identificar erros e anomalias

## Estrutura de Pastas

```
mcp-class/
├── .env                    # Variáveis de ambiente (não commitar)
├── .env.exemple           # Template de configuração
├── .gitignore             # Arquivos ignorados pelo Git
├── README.md              # Esta documentação
├── requirements.txt       # Dependências Python
├── .venv/                # Ambiente virtual (criado localmente)
└── src/
    ├── agent.py           # Script principal - Chatbot com Gradio
    ├── docs/
    │   ├── paths.py       # Configuração dos caminhos dos PDFs
    │   └── *.pdf          # 8 eBooks técnicos
    ├── prompt/
    │   └── instructions.md # System prompt com Few-Shot examples
    └── utils/
        └── rag.py         # Engine de RAG (FAISS + Embeddings)
```

## Parâmetros de Configuração

### Model Parameters (Gemini 2.5 Flash)

```python
temperature=1.9     # Alta criatividade e variedade nas respostas
top_p=0.9           # Nucleus sampling com 90% de massa de probabilidade
top_k=50            # Top-K sampling com 50 candidatos
max_output_tokens=1548  # Limite de tokens na resposta
```

### RAG Parameters

```python
chunk_size=1000         # Tamanho de cada chunk de texto
chunk_overlap=200       # Sobreposição entre chunks para contexto
search_kwargs={"k": 3}   # Número de documentos recuperados por query
```

## Troubleshooting

### Problema: "Arquivo não encontrado" ao inicializar RAG

Verifique se os caminhos em `src/docs/paths.py` correspondem aos arquivos PDF reais na pasta `src/docs/`.

### Problema: Erro de autenticação Gemini

Certifique-se de que a `GEMINI_API_KEY` está correta no arquivo `.env` e que a chave tem permissão para acessar a API Gemini.

### Problema: FAISS não funciona adequadamente

O projeto utiliza `faiss-cpu`. Para melhor performance, considere instalar `faiss-gpu` se tiver GPU NVIDIA disponível:

```bash
pip install faiss-gpu
```

## Referências

- [LangChain Documentation](https://python.langchain.com/)
- [FAISS Library](https://github.com/facebookresearch/faiss)
- [Google Generative AI](https://ai.google.dev/)
- [Gradio](https://www.gradio.app/)
- [LangSmith](https://docs.smith.langchain.com/)
- [Sentence Transformers](https://www.sbert.net/)

## Licença

Este projeto é utilizado para fins educacionais.
