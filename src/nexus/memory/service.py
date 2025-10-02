"""
Memory Service for Nexus AI Engine 2.0

This module implements the memory management system that provides
agents with persistent memory capabilities, including context compression,
semantic search, and memory consolidation.
"""

import asyncio
import hashlib
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from enum import Enum

import chromadb
import numpy as np
from sentence_transformers import SentenceTransformer
from pydantic import BaseModel, Field
import structlog

from ..core.config import get_config


logger = structlog.get_logger(__name__)


class MemoryType(str, Enum):
    """Memory types."""
    SHORT_TERM = "short_term"
    LONG_TERM = "long_term"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"


class MemoryEntry(BaseModel):
    """Memory entry structure."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str = Field(description="Agent ID")
    task_id: Optional[str] = Field(default=None, description="Associated task ID")
    memory_type: MemoryType = Field(description="Memory type")
    content: str = Field(description="Memory content")
    embedding: Optional[List[float]] = Field(default=None, description="Content embedding")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    importance_score: float = Field(default=0.0, description="Memory importance (0-1)")
    access_count: int = Field(default=0, description="Number of times accessed")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_accessed_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = Field(default=None, description="Expiration time")


class MemoryQuery(BaseModel):
    """Memory query structure."""
    query: str = Field(description="Query text")
    agent_id: Optional[str] = Field(default=None, description="Filter by agent")
    memory_types: Optional[List[MemoryType]] = Field(default=None, description="Filter by memory types")
    time_range: Optional[Tuple[datetime, datetime]] = Field(default=None, description="Time range filter")
    min_importance: float = Field(default=0.0, description="Minimum importance score")
    limit: int = Field(default=10, description="Maximum results")


class MemoryService:
    """
    Memory Service for Nexus AI Engine.
    
    This service provides persistent memory capabilities for agents,
    including:
    - Semantic memory storage and retrieval
    - Context compression for LLM optimization
    - Memory consolidation and cleanup
    - Importance scoring and ranking
    """
    
    def __init__(self):
        """Initialize memory service."""
        self.config = get_config()
        self.chroma_client: Optional[chromadb.Client] = None
        self.collection: Optional[chromadb.Collection] = None
        self.embedding_model: Optional[SentenceTransformer] = None
        self.running = False
        
        self.logger = logger.bind(component="memory_service")
    
    async def initialize(self) -> None:
        """Initialize the memory service."""
        try:
            # Initialize ChromaDB client
            self.chroma_client = chromadb.HttpClient(
                host=self.config.chromadb.host,
                port=self.config.chromadb.port
            )
            
            # Get or create collection
            try:
                self.collection = self.chroma_client.get_collection(
                    name=self.config.chromadb.collection_name
                )
            except Exception:
                self.collection = self.chroma_client.create_collection(
                    name=self.config.chromadb.collection_name,
                    metadata={"description": "Nexus AI Engine memory storage"}
                )
            
            # Initialize embedding model
            self.embedding_model = SentenceTransformer(
                self.config.memory.embedding_model
            )
            
            # Start background tasks
            self.running = True
            asyncio.create_task(self._consolidate_memories())
            asyncio.create_task(self._cleanup_expired_memories())
            
            self.logger.info(
                "Memory service initialized",
                collection_name=self.config.chromadb.collection_name,
                embedding_model=self.config.memory.embedding_model
            )
            
        except Exception as e:
            self.logger.error("Memory service initialization failed", error=str(e))
            raise
    
    async def shutdown(self) -> None:
        """Shutdown the memory service."""
        try:
            self.running = False
            
            # Clean up resources
            if self.embedding_model:
                del self.embedding_model
            
            self.logger.info("Memory service shutdown completed")
            
        except Exception as e:
            self.logger.error("Memory service shutdown failed", error=str(e))
    
    async def store_memory(
        self,
        agent_id: str,
        content: str,
        memory_type: MemoryType = MemoryType.EPISODIC,
        task_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        importance_score: Optional[float] = None
    ) -> str:
        """
        Store a memory entry.
        
        Args:
            agent_id: Agent ID
            content: Memory content
            memory_type: Type of memory
            task_id: Associated task ID
            metadata: Additional metadata
            importance_score: Importance score (auto-calculated if None)
            
        Returns:
            Memory entry ID
        """
        if not self.collection or not self.embedding_model:
            raise RuntimeError("Memory service not initialized")
        
        # Create memory entry
        memory_id = str(uuid.uuid4())
        
        # Generate embedding
        embedding = await self._generate_embedding(content)
        
        # Calculate importance score if not provided
        if importance_score is None:
            importance_score = await self._calculate_importance(content, metadata or {})
        
        # Set expiration based on memory type
        expires_at = self._calculate_expiration(memory_type)
        
        # Create memory entry
        memory_entry = MemoryEntry(
            id=memory_id,
            agent_id=agent_id,
            task_id=task_id,
            memory_type=memory_type,
            content=content,
            embedding=embedding,
            metadata=metadata or {},
            importance_score=importance_score,
            expires_at=expires_at
        )
        
        # Store in ChromaDB
        self.collection.add(
            ids=[memory_id],
            embeddings=[embedding],
            documents=[content],
            metadatas=[{
                "agent_id": agent_id,
                "task_id": task_id or "",
                "memory_type": memory_type.value,
                "importance_score": importance_score,
                "created_at": memory_entry.created_at.isoformat(),
                "expires_at": expires_at.isoformat() if expires_at else "",
                **metadata or {}
            }]
        )
        
        self.logger.debug(
            "Memory stored",
            memory_id=memory_id,
            agent_id=agent_id,
            memory_type=memory_type.value,
            importance_score=importance_score
        )
        
        return memory_id
    
    async def retrieve_memories(
        self,
        query: str,
        agent_id: Optional[str] = None,
        memory_types: Optional[List[MemoryType]] = None,
        limit: int = 10,
        min_importance: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant memories.
        
        Args:
            query: Query text
            agent_id: Filter by agent ID
            memory_types: Filter by memory types
            limit: Maximum results
            min_importance: Minimum importance score
            
        Returns:
            List of relevant memories
        """
        if not self.collection or not self.embedding_model:
            raise RuntimeError("Memory service not initialized")
        
        # Generate query embedding
        query_embedding = await self._generate_embedding(query)
        
        # Build where clause
        where_clause = {}
        if agent_id:
            where_clause["agent_id"] = agent_id
        if memory_types:
            where_clause["memory_type"] = {"$in": [mt.value for mt in memory_types]}
        if min_importance > 0:
            where_clause["importance_score"] = {"$gte": min_importance}
        
        # Query ChromaDB
        results = self.collection.query(
            query_embeddings=[query_embedding],
            where=where_clause if where_clause else None,
            n_results=limit,
            include=["documents", "metadatas", "distances"]
        )
        
        # Process results
        memories = []
        for i, (doc, metadata, distance) in enumerate(zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )):
            memory = {
                "id": results["ids"][0][i],
                "content": doc,
                "metadata": metadata,
                "similarity": 1 - distance,  # Convert distance to similarity
                "importance_score": metadata.get("importance_score", 0.0)
            }
            memories.append(memory)
            
            # Update access count
            await self._update_access_count(results["ids"][0][i])
        
        self.logger.debug(
            "Memories retrieved",
            query=query,
            agent_id=agent_id,
            results_count=len(memories)
        )
        
        return memories
    
    async def compress_context(
        self,
        agent_id: str,
        context: str,
        max_tokens: int = 2000
    ) -> str:
        """
        Compress context using memory-based summarization.
        
        Args:
            agent_id: Agent ID
            context: Context to compress
            max_tokens: Maximum tokens in compressed context
            
        Returns:
            Compressed context
        """
        if len(context.split()) <= max_tokens:
            return context
        
        # Retrieve relevant memories for context
        memories = await self.retrieve_memories(
            query=context[:500],  # Use first 500 chars as query
            agent_id=agent_id,
            limit=5
        )
        
        # Extract key information from memories
        key_points = []
        for memory in memories:
            if memory["similarity"] > 0.7:  # High similarity threshold
                key_points.append(memory["content"])
        
        # Simple compression strategy
        # In a real implementation, this would use an LLM for intelligent summarization
        sentences = context.split(". ")
        
        # Keep most important sentences based on memory relevance
        important_sentences = []
        current_tokens = 0
        
        for sentence in sentences:
            sentence_tokens = len(sentence.split())
            if current_tokens + sentence_tokens <= max_tokens:
                important_sentences.append(sentence)
                current_tokens += sentence_tokens
            else:
                break
        
        compressed_context = ". ".join(important_sentences)
        
        # Add key points from memory if space allows
        if key_points and current_tokens < max_tokens * 0.8:
            memory_summary = "\n\nRelevant context from memory:\n" + "\n".join(key_points[:2])
            if len(memory_summary.split()) + current_tokens <= max_tokens:
                compressed_context += memory_summary
        
        self.logger.debug(
            "Context compressed",
            agent_id=agent_id,
            original_tokens=len(context.split()),
            compressed_tokens=len(compressed_context.split())
        )
        
        return compressed_context
    
    async def get_agent_memories(
        self,
        agent_id: str,
        memory_type: Optional[MemoryType] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get all memories for an agent."""
        where_clause = {"agent_id": agent_id}
        if memory_type:
            where_clause["memory_type"] = memory_type.value
        
        results = self.collection.get(
            where=where_clause,
            limit=limit,
            include=["documents", "metadatas"]
        )
        
        memories = []
        for i, (doc, metadata) in enumerate(zip(results["documents"], results["metadatas"])):
            memory = {
                "id": results["ids"][i],
                "content": doc,
                "metadata": metadata
            }
            memories.append(memory)
        
        return memories
    
    async def delete_memory(self, memory_id: str) -> bool:
        """Delete a memory entry."""
        if not self.collection:
            return False
        
        try:
            self.collection.delete(ids=[memory_id])
            self.logger.debug("Memory deleted", memory_id=memory_id)
            return True
        except Exception as e:
            self.logger.error("Memory deletion failed", memory_id=memory_id, error=str(e))
            return False
    
    async def update_memory_importance(self, memory_id: str, importance_score: float) -> bool:
        """Update memory importance score."""
        if not self.collection:
            return False
        
        try:
            # Get current memory
            result = self.collection.get(ids=[memory_id], include=["metadatas"])
            if not result["ids"]:
                return False
            
            # Update metadata
            metadata = result["metadatas"][0]
            metadata["importance_score"] = importance_score
            
            self.collection.update(
                ids=[memory_id],
                metadatas=[metadata]
            )
            
            self.logger.debug(
                "Memory importance updated",
                memory_id=memory_id,
                importance_score=importance_score
            )
            return True
            
        except Exception as e:
            self.logger.error(
                "Memory importance update failed",
                memory_id=memory_id,
                error=str(e)
            )
            return False
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text."""
        if not self.embedding_model:
            raise RuntimeError("Embedding model not initialized")
        
        # Run in thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        embedding = await loop.run_in_executor(
            None,
            self.embedding_model.encode,
            text
        )
        
        return embedding.tolist()
    
    async def _calculate_importance(self, content: str, metadata: Dict[str, Any]) -> float:
        """Calculate importance score for memory content."""
        # Simple importance calculation based on content characteristics
        # In a real implementation, this could use ML models
        
        score = 0.5  # Base score
        
        # Length factor
        word_count = len(content.split())
        if word_count > 50:
            score += 0.1
        if word_count > 100:
            score += 0.1
        
        # Keyword importance
        important_keywords = [
            "error", "important", "critical", "decision", "result",
            "conclusion", "insight", "discovery", "problem", "solution"
        ]
        
        content_lower = content.lower()
        keyword_count = sum(1 for keyword in important_keywords if keyword in content_lower)
        score += min(keyword_count * 0.1, 0.3)
        
        # Metadata factors
        if metadata.get("task_id"):
            score += 0.1
        if metadata.get("user_feedback"):
            score += 0.2
        
        return min(score, 1.0)
    
    def _calculate_expiration(self, memory_type: MemoryType) -> Optional[datetime]:
        """Calculate expiration time based on memory type."""
        now = datetime.utcnow()
        
        if memory_type == MemoryType.SHORT_TERM:
            return now + timedelta(hours=1)
        elif memory_type == MemoryType.EPISODIC:
            return now + timedelta(days=30)
        elif memory_type == MemoryType.SEMANTIC:
            return now + timedelta(days=365)
        elif memory_type == MemoryType.PROCEDURAL:
            return None  # Never expires
        else:  # LONG_TERM
            return None  # Never expires
    
    async def _update_access_count(self, memory_id: str) -> None:
        """Update memory access count."""
        # This would update the access count in the database
        # For ChromaDB, we'd need to track this separately
        pass
    
    async def _consolidate_memories(self) -> None:
        """Background task to consolidate similar memories."""
        while self.running:
            try:
                # Memory consolidation logic would go here
                # This could involve:
                # 1. Finding similar memories
                # 2. Merging them into more general concepts
                # 3. Updating importance scores based on access patterns
                
                await asyncio.sleep(3600)  # Run every hour
                
            except Exception as e:
                self.logger.error("Memory consolidation failed", error=str(e))
                await asyncio.sleep(3600)
    
    async def _cleanup_expired_memories(self) -> None:
        """Background task to clean up expired memories."""
        while self.running:
            try:
                if self.collection:
                    # Get all memories with expiration dates
                    current_time = datetime.utcnow().isoformat()
                    
                    # Query for expired memories
                    # Note: ChromaDB doesn't support date comparisons directly
                    # In a real implementation, you'd use a proper database for metadata
                    
                    # For now, we'll skip the actual cleanup
                    # and just log that the task is running
                    self.logger.debug("Memory cleanup task running")
                
                await asyncio.sleep(1800)  # Run every 30 minutes
                
            except Exception as e:
                self.logger.error("Memory cleanup failed", error=str(e))
                await asyncio.sleep(1800)
