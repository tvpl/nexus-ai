"""
Sistema de Memória Persistente para AIgents.

Este módulo implementa um sistema de memória que permite aos agentes
manter contexto histórico, aprender com interações passadas e fornecer
respostas mais personalizadas e contextualmente relevantes.
"""

import os
import json
import sqlite3
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


@dataclass
class MemoryEntry:
    """
    Representa uma entrada na memória do agente.
    """
    id: str
    agent_name: str
    user_id: str
    session_id: str
    timestamp: datetime
    memory_type: str  # 'conversation', 'fact', 'preference', 'context'
    content: Dict[str, Any]
    importance: float  # 0.0 a 1.0
    tags: List[str]
    expires_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte para dicionário para serialização."""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        if self.expires_at:
            data['expires_at'] = self.expires_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MemoryEntry':
        """Cria instância a partir de dicionário."""
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        if data.get('expires_at'):
            data['expires_at'] = datetime.fromisoformat(data['expires_at'])
        return cls(**data)


class MemoryManager:
    """
    Gerenciador de memória persistente para agentes.
    
    Funcionalidades:
    - Armazenamento persistente de conversas e contexto
    - Recuperação inteligente baseada em relevância
    - Expiração automática de memórias antigas
    - Categorização por tipo e importância
    - Busca semântica (quando disponível)
    """
    
    def __init__(self, memory_dir: str = "./memory", max_memory_size_mb: int = 100):
        """
        Inicializa o gerenciador de memória.
        
        Args:
            memory_dir (str): Diretório para armazenar dados de memória
            max_memory_size_mb (int): Tamanho máximo da memória em MB
        """
        self.memory_dir = Path(memory_dir)
        self.memory_dir.mkdir(exist_ok=True)
        
        self.max_memory_size = max_memory_size_mb * 1024 * 1024  # Converter para bytes
        self.db_path = self.memory_dir / "memory.db"
        
        # Inicializar banco de dados
        self._init_database()
        
        # Cache em memória para acesso rápido
        self._memory_cache: Dict[str, List[MemoryEntry]] = {}
        self._cache_max_size = 1000
    
    def _init_database(self):
        """Inicializa o banco de dados SQLite."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    agent_name TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    memory_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    importance REAL NOT NULL,
                    tags TEXT NOT NULL,
                    expires_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Índices para performance
            conn.execute("CREATE INDEX IF NOT EXISTS idx_agent_user ON memories(agent_name, user_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON memories(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_memory_type ON memories(memory_type)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_importance ON memories(importance)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_expires_at ON memories(expires_at)")
            
            conn.commit()
    
    def store_memory(self, memory: MemoryEntry) -> bool:
        """
        Armazena uma entrada de memória.
        
        Args:
            memory (MemoryEntry): Entrada de memória para armazenar
            
        Returns:
            bool: True se armazenado com sucesso
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO memories 
                    (id, agent_name, user_id, session_id, timestamp, memory_type, 
                     content, importance, tags, expires_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    memory.id,
                    memory.agent_name,
                    memory.user_id,
                    memory.session_id,
                    memory.timestamp.isoformat(),
                    memory.memory_type,
                    json.dumps(memory.content),
                    memory.importance,
                    json.dumps(memory.tags),
                    memory.expires_at.isoformat() if memory.expires_at else None
                ))
                conn.commit()
            
            # Atualizar cache
            cache_key = f"{memory.agent_name}:{memory.user_id}"
            if cache_key in self._memory_cache:
                self._memory_cache[cache_key].append(memory)
                # Manter cache limitado
                if len(self._memory_cache[cache_key]) > self._cache_max_size:
                    self._memory_cache[cache_key] = self._memory_cache[cache_key][-self._cache_max_size:]
            
            # Limpeza periódica
            self._cleanup_expired_memories()
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao armazenar memória: {str(e)}")
            return False
    
    def retrieve_memories(
        self,
        agent_name: str,
        user_id: str,
        memory_types: Optional[List[str]] = None,
        limit: int = 50,
        min_importance: float = 0.0,
        days_back: int = 30
    ) -> List[MemoryEntry]:
        """
        Recupera memórias relevantes.
        
        Args:
            agent_name (str): Nome do agente
            user_id (str): ID do usuário
            memory_types (List[str]): Tipos de memória a buscar
            limit (int): Número máximo de memórias
            min_importance (float): Importância mínima
            days_back (int): Dias para trás na busca
            
        Returns:
            List[MemoryEntry]: Lista de memórias relevantes
        """
        try:
            # Verificar cache primeiro
            cache_key = f"{agent_name}:{user_id}"
            if cache_key in self._memory_cache:
                cached_memories = self._memory_cache[cache_key]
                # Filtrar memórias do cache
                filtered = [
                    m for m in cached_memories
                    if (not memory_types or m.memory_type in memory_types) and
                       m.importance >= min_importance and
                       (datetime.now() - m.timestamp).days <= days_back
                ]
                if len(filtered) >= limit:
                    return sorted(filtered, key=lambda x: (x.importance, x.timestamp), reverse=True)[:limit]
            
            # Buscar no banco de dados
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            query = """
                SELECT * FROM memories 
                WHERE agent_name = ? AND user_id = ? 
                AND timestamp >= ? AND importance >= ?
                AND (expires_at IS NULL OR expires_at > ?)
            """
            params = [agent_name, user_id, cutoff_date.isoformat(), min_importance, datetime.now().isoformat()]
            
            if memory_types:
                placeholders = ','.join(['?' for _ in memory_types])
                query += f" AND memory_type IN ({placeholders})"
                params.extend(memory_types)
            
            query += " ORDER BY importance DESC, timestamp DESC LIMIT ?"
            params.append(limit)
            
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(query, params)
                rows = cursor.fetchall()
            
            memories = []
            for row in rows:
                memory = MemoryEntry(
                    id=row['id'],
                    agent_name=row['agent_name'],
                    user_id=row['user_id'],
                    session_id=row['session_id'],
                    timestamp=datetime.fromisoformat(row['timestamp']),
                    memory_type=row['memory_type'],
                    content=json.loads(row['content']),
                    importance=row['importance'],
                    tags=json.loads(row['tags']),
                    expires_at=datetime.fromisoformat(row['expires_at']) if row['expires_at'] else None
                )
                memories.append(memory)
            
            # Atualizar cache
            self._memory_cache[cache_key] = memories
            
            return memories
            
        except Exception as e:
            logger.error(f"Erro ao recuperar memórias: {str(e)}")
            return []
    
    def store_conversation(
        self,
        agent_name: str,
        user_id: str,
        session_id: str,
        user_message: str,
        agent_response: str,
        importance: float = 0.5,
        tags: Optional[List[str]] = None
    ) -> bool:
        """
        Armazena uma conversa completa.
        
        Args:
            agent_name (str): Nome do agente
            user_id (str): ID do usuário
            session_id (str): ID da sessão
            user_message (str): Mensagem do usuário
            agent_response (str): Resposta do agente
            importance (float): Importância da conversa
            tags (List[str]): Tags para categorização
            
        Returns:
            bool: True se armazenado com sucesso
        """
        conversation_id = self._generate_id(f"{agent_name}:{user_id}:{session_id}:{datetime.now().isoformat()}")
        
        memory = MemoryEntry(
            id=conversation_id,
            agent_name=agent_name,
            user_id=user_id,
            session_id=session_id,
            timestamp=datetime.now(),
            memory_type='conversation',
            content={
                'user_message': user_message,
                'agent_response': agent_response,
                'context': self._extract_context(user_message, agent_response)
            },
            importance=importance,
            tags=tags or [],
            expires_at=datetime.now() + timedelta(days=90)  # Conversas expiram em 90 dias
        )
        
        return self.store_memory(memory)
    
    def store_fact(
        self,
        agent_name: str,
        user_id: str,
        fact: str,
        category: str,
        importance: float = 0.7,
        permanent: bool = False
    ) -> bool:
        """
        Armazena um fato aprendido.
        
        Args:
            agent_name (str): Nome do agente
            user_id (str): ID do usuário
            fact (str): Fato a ser armazenado
            category (str): Categoria do fato
            importance (float): Importância do fato
            permanent (bool): Se o fato é permanente
            
        Returns:
            bool: True se armazenado com sucesso
        """
        fact_id = self._generate_id(f"{agent_name}:{user_id}:{fact}")
        
        memory = MemoryEntry(
            id=fact_id,
            agent_name=agent_name,
            user_id=user_id,
            session_id='system',
            timestamp=datetime.now(),
            memory_type='fact',
            content={
                'fact': fact,
                'category': category,
                'learned_from': 'conversation'
            },
            importance=importance,
            tags=[category, 'fact'],
            expires_at=None if permanent else datetime.now() + timedelta(days=365)
        )
        
        return self.store_memory(memory)
    
    def store_preference(
        self,
        agent_name: str,
        user_id: str,
        preference_type: str,
        preference_value: Any,
        importance: float = 0.8
    ) -> bool:
        """
        Armazena uma preferência do usuário.
        
        Args:
            agent_name (str): Nome do agente
            user_id (str): ID do usuário
            preference_type (str): Tipo de preferência
            preference_value (Any): Valor da preferência
            importance (float): Importância da preferência
            
        Returns:
            bool: True se armazenado com sucesso
        """
        pref_id = self._generate_id(f"{agent_name}:{user_id}:pref:{preference_type}")
        
        memory = MemoryEntry(
            id=pref_id,
            agent_name=agent_name,
            user_id=user_id,
            session_id='system',
            timestamp=datetime.now(),
            memory_type='preference',
            content={
                'type': preference_type,
                'value': preference_value,
                'source': 'user_interaction'
            },
            importance=importance,
            tags=['preference', preference_type],
            expires_at=None  # Preferências são permanentes
        )
        
        return self.store_memory(memory)
    
    def get_context_for_agent(
        self,
        agent_name: str,
        user_id: str,
        current_message: str,
        max_context_length: int = 2000
    ) -> str:
        """
        Gera contexto relevante para o agente baseado na memória.
        
        Args:
            agent_name (str): Nome do agente
            user_id (str): ID do usuário
            current_message (str): Mensagem atual do usuário
            max_context_length (int): Tamanho máximo do contexto
            
        Returns:
            str: Contexto formatado para o agente
        """
        # Recuperar memórias relevantes
        recent_conversations = self.retrieve_memories(
            agent_name, user_id, ['conversation'], limit=5, days_back=7
        )
        
        important_facts = self.retrieve_memories(
            agent_name, user_id, ['fact'], limit=10, min_importance=0.7
        )
        
        preferences = self.retrieve_memories(
            agent_name, user_id, ['preference'], limit=5
        )
        
        # Construir contexto
        context_parts = []
        
        # Adicionar preferências do usuário
        if preferences:
            context_parts.append("=== PREFERÊNCIAS DO USUÁRIO ===")
            for pref in preferences:
                pref_type = pref.content.get('type', 'unknown')
                pref_value = pref.content.get('value', 'unknown')
                context_parts.append(f"- {pref_type}: {pref_value}")
            context_parts.append("")
        
        # Adicionar fatos importantes
        if important_facts:
            context_parts.append("=== FATOS IMPORTANTES ===")
            for fact in important_facts:
                fact_content = fact.content.get('fact', '')
                category = fact.content.get('category', 'geral')
                context_parts.append(f"- [{category}] {fact_content}")
            context_parts.append("")
        
        # Adicionar conversas recentes
        if recent_conversations:
            context_parts.append("=== CONVERSAS RECENTES ===")
            for conv in recent_conversations[-3:]:  # Últimas 3 conversas
                user_msg = conv.content.get('user_message', '')[:100]
                agent_resp = conv.content.get('agent_response', '')[:100]
                timestamp = conv.timestamp.strftime("%d/%m %H:%M")
                context_parts.append(f"[{timestamp}] Usuário: {user_msg}...")
                context_parts.append(f"[{timestamp}] Você: {agent_resp}...")
            context_parts.append("")
        
        # Juntar e limitar tamanho
        full_context = "\n".join(context_parts)
        
        if len(full_context) > max_context_length:
            # Truncar mantendo as partes mais importantes
            lines = full_context.split('\n')
            truncated_lines = []
            current_length = 0
            
            for line in lines:
                if current_length + len(line) > max_context_length:
                    break
                truncated_lines.append(line)
                current_length += len(line) + 1
            
            full_context = "\n".join(truncated_lines)
            if current_length >= max_context_length:
                full_context += "\n[... contexto truncado ...]"
        
        return full_context
    
    def _generate_id(self, content: str) -> str:
        """Gera ID único baseado no conteúdo."""
        return hashlib.md5(content.encode()).hexdigest()
    
    def _extract_context(self, user_message: str, agent_response: str) -> Dict[str, Any]:
        """Extrai contexto relevante de uma conversa."""
        # Análise simples de contexto
        context = {
            'topics': [],
            'entities': [],
            'sentiment': 'neutral'
        }
        
        # Identificar tópicos financeiros
        financial_keywords = [
            'investimento', 'ação', 'fundo', 'renda fixa', 'poupança',
            'carteira', 'dividendo', 'juros', 'inflação', 'mercado',
            'bolsa', 'ibovespa', 'tesouro', 'cdb', 'lci', 'lca'
        ]
        
        combined_text = (user_message + " " + agent_response).lower()
        
        for keyword in financial_keywords:
            if keyword in combined_text:
                context['topics'].append(keyword)
        
        return context
    
    def _cleanup_expired_memories(self):
        """Remove memórias expiradas."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    DELETE FROM memories 
                    WHERE expires_at IS NOT NULL AND expires_at < ?
                """, (datetime.now().isoformat(),))
                conn.commit()
        except Exception as e:
            logger.error(f"Erro na limpeza de memórias: {str(e)}")
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """
        Retorna estatísticas da memória.
        
        Returns:
            Dict: Estatísticas da memória
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Total de memórias
                total_memories = conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
                
                # Por tipo
                type_stats = conn.execute("""
                    SELECT memory_type, COUNT(*) as count 
                    FROM memories 
                    GROUP BY memory_type
                """).fetchall()
                
                # Por agente
                agent_stats = conn.execute("""
                    SELECT agent_name, COUNT(*) as count 
                    FROM memories 
                    GROUP BY agent_name
                """).fetchall()
                
                # Tamanho do banco
                db_size = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
                
                return {
                    'total_memories': total_memories,
                    'by_type': dict(type_stats),
                    'by_agent': dict(agent_stats),
                    'database_size_mb': round(db_size / (1024 * 1024), 2),
                    'cache_size': len(self._memory_cache)
                }
                
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas: {str(e)}")
            return {}
    
    def clear_user_memory(self, user_id: str, agent_name: Optional[str] = None) -> bool:
        """
        Limpa memória de um usuário específico.
        
        Args:
            user_id (str): ID do usuário
            agent_name (str): Nome do agente (opcional)
            
        Returns:
            bool: True se limpeza foi bem-sucedida
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                if agent_name:
                    conn.execute("""
                        DELETE FROM memories 
                        WHERE user_id = ? AND agent_name = ?
                    """, (user_id, agent_name))
                else:
                    conn.execute("DELETE FROM memories WHERE user_id = ?", (user_id,))
                conn.commit()
            
            # Limpar cache
            keys_to_remove = [k for k in self._memory_cache.keys() if user_id in k]
            for key in keys_to_remove:
                del self._memory_cache[key]
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao limpar memória do usuário: {str(e)}")
            return False


# Instância global do gerenciador de memória
_memory_manager = None

def get_memory_manager(memory_dir: str = "./memory") -> MemoryManager:
    """
    Retorna a instância global do gerenciador de memória.
    
    Args:
        memory_dir (str): Diretório de memória
        
    Returns:
        MemoryManager: Instância do gerenciador
    """
    global _memory_manager
    if _memory_manager is None:
        _memory_manager = MemoryManager(memory_dir)
    return _memory_manager
