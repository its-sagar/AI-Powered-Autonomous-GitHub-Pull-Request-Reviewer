# System Architecture

## High-Level Architecture
The system follows an asynchronous event-driven architecture using FastAPI, Celery, and a multi-agent LLM framework (LangGraph).

```mermaid
graph TD
    GH[GitHub] -- Webhook --> API[FastAPI]
    API -- Enqueue --> Queue[Redis / Celery]
    Queue -- Process --> Worker[Celery Worker]
    Worker -- Sync --> Repo[Local Git Clone]
    Worker -- Embed --> Chroma[ChromaDB]
    
    subgraph Multi-Agent Review Pipeline
        Worker --> Planner[Planner Agent]
        Planner --> Bug[Bug Agent]
        Planner --> Sec[Security Agent]
        Planner --> Perf[Performance Agent]
        Planner --> Style[Style Agent]
        Planner --> Arch[Architecture Agent]
        Bug & Sec & Perf & Style & Arch --> Agg[Review Aggregator]
    end
    
    Agg -- Wait for Approval --> HITL1[HITL Checkpoint 1]
    HITL1 -- Approved --> Fix[Fix Generation Agent]
    Fix -- Wait for Approval --> HITL2[HITL Checkpoint 2]
    HITL2 -- Approved --> Test[Docker Sandbox Testing]
    Test -- Wait for Approval --> HITL3[HITL Checkpoint 3]
    HITL3 -- Approved --> GH_PR[Create GitHub PR]
    
    Worker -- Live Events --> WS[WebSocket Server]
    WS --> UI[Dashboard / UI]
```

## Core Components
- **API (FastAPI)**: Handles webhooks, REST endpoints, and WebSocket connections.
- **Workers (Celery)**: Executes long-running tasks like git clone, LLM generation, and Docker sandbox testing.
- **RAG Engine (ChromaDB + LlamaIndex)**: Maintains an incremental vector index of the repository.
- **Agents**: Specialized AI models that focus on specific aspects of code review.
- **Docker Sandbox**: Securely runs static analysis and unit tests on generated code fixes.
