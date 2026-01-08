"""
Health check endpoint for system status
"""
from fastapi import APIRouter
from typing import Dict, Any

router = APIRouter()

@router.get("/api/health")
async def health_check() -> Dict[str, Any]:
    """
    Check system health and component status.
    Returns status of orchestrator, ChromaDB, and LLM.
    """
    from app.main import orchestrator
    
    health_status = {
        "status": "healthy",
        "components": {}
    }
    
    # Check orchestrator
    if orchestrator is None:
        health_status["status"] = "degraded"
        health_status["components"]["orchestrator"] = {
            "status": "unavailable",
            "message": "Orchestrator not initialized"
        }
    else:
        health_status["components"]["orchestrator"] = {
            "status": "healthy",
            "version": orchestrator.AGENT_VERSION
        }
        
        # Check ChromaDB (via RAG agent)
        try:
            if hasattr(orchestrator, 'rag_agent') and orchestrator.rag_agent:
                count = orchestrator.rag_agent.vector_store.collection.count()
                health_status["components"]["chromadb"] = {
                    "status": "healthy",
                    "documents": count
                }
            else:
                health_status["components"]["chromadb"] = {
                    "status": "unknown",
                    "message": "RAG agent not available"
                }
        except Exception as e:
            health_status["status"] = "degraded"
            health_status["components"]["chromadb"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        # Check LLM
        try:
            if hasattr(orchestrator, 'story_agent') and orchestrator.story_agent:
                from app.agents.llm_client import MockLLMClient
                is_mock = isinstance(orchestrator.story_agent.llm_client, MockLLMClient)
                health_status["components"]["llm"] = {
                    "status": "healthy",
                    "mode": "demo" if is_mock else "production",
                    "type": "MockLLM" if is_mock else "Ollama"
                }
            else:
                health_status["components"]["llm"] = {
                    "status": "unknown",
                    "message": "Story agent not available"
                }
        except Exception as e:
            health_status["components"]["llm"] = {
                "status": "unknown",
                "error": str(e)
            }
    
    return health_status
