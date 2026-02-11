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
    from app.config import global_state
    
    orchestrator_ref = global_state.orchestrator
    
    health_status = {
        "status": "healthy",
        "components": {}
    }
    
    # Check orchestrator
    if orchestrator_ref is None:
        health_status["status"] = "degraded"
        health_status["components"]["orchestrator"] = {
            "status": "unavailable",
            "message": "Orchestrator not initialized"
        }
    else:
        # Issue 60: Use getattr for defensive access to AGENT_VERSION
        health_status["components"]["orchestrator"] = {
            "status": "healthy",
            "version": getattr(orchestrator_ref, "AGENT_VERSION", "unknown")
        }
        
        # Check ChromaDB (via RAG agent)
        try:
            if hasattr(orchestrator_ref, 'rag_agent') and orchestrator_ref.rag_agent:
                count = orchestrator_ref.rag_agent.vector_store.collection.count()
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
        
        # Issue 39: Check LLM via llm_router instead of llm_client
        try:
            if hasattr(orchestrator_ref, 'story_agent') and orchestrator_ref.story_agent:
                story_agent = orchestrator_ref.story_agent
                # Check for llm_router (new architecture) first
                if hasattr(story_agent, 'llm_router'):
                    backend, backend_name, _ = story_agent.llm_router.get_backend()
                    health_status["components"]["llm"] = {
                        "status": "healthy",
                        "backend": backend_name,
                        "mode": "mock" if backend_name == "mock" else "production"
                    }
                # Fallback to legacy llm_client check
                elif hasattr(story_agent, 'llm_client'):
                    from app.agents.llm_client import MockLLMClient
                    is_mock = isinstance(story_agent.llm_client, MockLLMClient)
                    health_status["components"]["llm"] = {
                        "status": "healthy",
                        "mode": "demo" if is_mock else "production",
                        "type": "MockLLM" if is_mock else "Ollama"
                    }
                else:
                    health_status["components"]["llm"] = {
                        "status": "unknown",
                        "message": "No LLM router or client found"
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

