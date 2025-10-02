-- Nexus AI Engine 2.0 Database Initialization

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- Create schemas
CREATE SCHEMA IF NOT EXISTS nexus;
CREATE SCHEMA IF NOT EXISTS agents;
CREATE SCHEMA IF NOT EXISTS tasks;
CREATE SCHEMA IF NOT EXISTS memory;
CREATE SCHEMA IF NOT EXISTS tools;
CREATE SCHEMA IF NOT EXISTS communication;

-- Set default schema
SET search_path TO nexus, public;

-- Create enum types
CREATE TYPE task_status AS ENUM ('pending', 'running', 'completed', 'failed', 'cancelled');
CREATE TYPE agent_status AS ENUM ('idle', 'busy', 'offline', 'error');
CREATE TYPE message_type AS ENUM ('task_request', 'task_response', 'collaboration', 'status_update');

-- Tasks table
CREATE TABLE IF NOT EXISTS tasks.tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    prompt TEXT NOT NULL,
    status task_status DEFAULT 'pending',
    priority INTEGER DEFAULT 0,
    created_by VARCHAR(100),
    assigned_to VARCHAR(100),
    parent_task_id UUID REFERENCES tasks.tasks(id),
    config JSONB DEFAULT '{}',
    context JSONB DEFAULT '{}',
    result JSONB,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Agents table
CREATE TABLE IF NOT EXISTS agents.agents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,
    type VARCHAR(50) NOT NULL,
    persona TEXT,
    capabilities JSONB DEFAULT '[]',
    tools JSONB DEFAULT '[]',
    status agent_status DEFAULT 'idle',
    config JSONB DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_seen_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Agent sessions table
CREATE TABLE IF NOT EXISTS agents.sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_id UUID NOT NULL REFERENCES agents.agents(id) ON DELETE CASCADE,
    task_id UUID REFERENCES tasks.tasks(id) ON DELETE CASCADE,
    session_data JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE
);

-- Memory entries table
CREATE TABLE IF NOT EXISTS memory.entries (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_id UUID REFERENCES agents.agents(id) ON DELETE CASCADE,
    task_id UUID REFERENCES tasks.tasks(id) ON DELETE CASCADE,
    memory_type VARCHAR(50) NOT NULL, -- 'short_term', 'long_term', 'episodic', 'semantic'
    content TEXT NOT NULL,
    embedding VECTOR(1536), -- For vector similarity search
    metadata JSONB DEFAULT '{}',
    importance_score FLOAT DEFAULT 0.0,
    access_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE
);

-- Communication messages table
CREATE TABLE IF NOT EXISTS communication.messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    from_agent VARCHAR(100) NOT NULL,
    to_agent VARCHAR(100) NOT NULL,
    message_type message_type NOT NULL,
    subject VARCHAR(255),
    content JSONB NOT NULL,
    correlation_id UUID,
    reply_to UUID REFERENCES communication.messages(id),
    priority INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'sent', -- 'sent', 'delivered', 'processed', 'failed'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    delivered_at TIMESTAMP WITH TIME ZONE,
    processed_at TIMESTAMP WITH TIME ZONE
);

-- Tools registry table
CREATE TABLE IF NOT EXISTS tools.registry (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,
    type VARCHAR(50) NOT NULL,
    description TEXT,
    version VARCHAR(20) DEFAULT '1.0.0',
    config_schema JSONB,
    capabilities JSONB DEFAULT '[]',
    requirements JSONB DEFAULT '{}',
    status VARCHAR(20) DEFAULT 'active', -- 'active', 'inactive', 'deprecated'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Tool executions table
CREATE TABLE IF NOT EXISTS tools.executions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tool_name VARCHAR(100) NOT NULL,
    agent_id UUID REFERENCES agents.agents(id),
    task_id UUID REFERENCES tasks.tasks(id),
    action VARCHAR(100) NOT NULL,
    parameters JSONB DEFAULT '{}',
    result JSONB,
    error_message TEXT,
    execution_time_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE
);

-- Audit log table
CREATE TABLE IF NOT EXISTS nexus.audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    entity_type VARCHAR(50) NOT NULL, -- 'task', 'agent', 'tool', 'message'
    entity_id UUID NOT NULL,
    action VARCHAR(50) NOT NULL, -- 'create', 'update', 'delete', 'execute'
    actor VARCHAR(100), -- agent or user who performed the action
    changes JSONB,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks.tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks.tasks(created_at);
CREATE INDEX IF NOT EXISTS idx_tasks_assigned_to ON tasks.tasks(assigned_to);
CREATE INDEX IF NOT EXISTS idx_tasks_parent_task_id ON tasks.tasks(parent_task_id);

CREATE INDEX IF NOT EXISTS idx_agents_name ON agents.agents(name);
CREATE INDEX IF NOT EXISTS idx_agents_status ON agents.agents(status);
CREATE INDEX IF NOT EXISTS idx_agents_type ON agents.agents(type);

CREATE INDEX IF NOT EXISTS idx_memory_agent_id ON memory.entries(agent_id);
CREATE INDEX IF NOT EXISTS idx_memory_task_id ON memory.entries(task_id);
CREATE INDEX IF NOT EXISTS idx_memory_type ON memory.entries(memory_type);
CREATE INDEX IF NOT EXISTS idx_memory_importance ON memory.entries(importance_score DESC);
CREATE INDEX IF NOT EXISTS idx_memory_created_at ON memory.entries(created_at);

CREATE INDEX IF NOT EXISTS idx_messages_from_agent ON communication.messages(from_agent);
CREATE INDEX IF NOT EXISTS idx_messages_to_agent ON communication.messages(to_agent);
CREATE INDEX IF NOT EXISTS idx_messages_correlation_id ON communication.messages(correlation_id);
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON communication.messages(created_at);

CREATE INDEX IF NOT EXISTS idx_tools_name ON tools.registry(name);
CREATE INDEX IF NOT EXISTS idx_tools_type ON tools.registry(type);
CREATE INDEX IF NOT EXISTS idx_tools_status ON tools.registry(status);

CREATE INDEX IF NOT EXISTS idx_tool_executions_tool_name ON tools.executions(tool_name);
CREATE INDEX IF NOT EXISTS idx_tool_executions_agent_id ON tools.executions(agent_id);
CREATE INDEX IF NOT EXISTS idx_tool_executions_task_id ON tools.executions(task_id);
CREATE INDEX IF NOT EXISTS idx_tool_executions_created_at ON tools.executions(created_at);

CREATE INDEX IF NOT EXISTS idx_audit_entity_type ON nexus.audit_log(entity_type);
CREATE INDEX IF NOT EXISTS idx_audit_entity_id ON nexus.audit_log(entity_id);
CREATE INDEX IF NOT EXISTS idx_audit_action ON nexus.audit_log(action);
CREATE INDEX IF NOT EXISTS idx_audit_created_at ON nexus.audit_log(created_at);

-- Create triggers for updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_tasks_updated_at BEFORE UPDATE ON tasks.tasks
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_agents_updated_at BEFORE UPDATE ON agents.agents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_tools_updated_at BEFORE UPDATE ON tools.registry
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert default data
INSERT INTO agents.agents (name, type, persona, capabilities, tools, status) VALUES
('orchestrator', 'orchestrator', 'Central orchestrator agent responsible for task planning and delegation', 
 '["planning", "delegation", "coordination"]', '[]', 'idle'),
('research-agent', 'specialist', 'Research specialist focused on information gathering and analysis',
 '["web_search", "data_analysis", "synthesis"]', '["web_search", "document_reader"]', 'idle'),
('synthesis-agent', 'specialist', 'Synthesis specialist for combining and analyzing multiple information sources',
 '["analysis", "synthesis", "reasoning"]', '["text_analyzer", "report_generator"]', 'idle'),
('code-agent', 'specialist', 'Code specialist for software development and analysis tasks',
 '["code_generation", "code_analysis", "debugging"]', '["code_analyzer", "test_generator"]', 'idle'),
('tool-agent', 'specialist', 'Tool specialist for executing external tools and integrations',
 '["tool_execution", "api_integration", "automation"]', '["api_caller", "file_processor"]', 'idle')
ON CONFLICT (name) DO NOTHING;

-- Insert default tools
INSERT INTO tools.registry (name, type, description, capabilities) VALUES
('web_search', 'research', 'Web search and content extraction tool', '["search", "extract", "summarize"]'),
('document_reader', 'research', 'Document reading and analysis tool', '["read", "parse", "analyze"]'),
('text_analyzer', 'analysis', 'Text analysis and processing tool', '["analyze", "classify", "extract"]'),
('report_generator', 'output', 'Report generation tool', '["generate", "format", "export"]'),
('code_analyzer', 'development', 'Code analysis and review tool', '["analyze", "review", "suggest"]'),
('test_generator', 'development', 'Test generation tool', '["generate", "validate", "execute"]'),
('api_caller', 'integration', 'API calling and integration tool', '["call", "authenticate", "process"]'),
('file_processor', 'utility', 'File processing and manipulation tool', '["read", "write", "convert"]')
ON CONFLICT (name) DO NOTHING;

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA nexus TO nexus;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA agents TO nexus;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA tasks TO nexus;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA memory TO nexus;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA tools TO nexus;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA communication TO nexus;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA nexus TO nexus;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA agents TO nexus;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA tasks TO nexus;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA memory TO nexus;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA tools TO nexus;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA communication TO nexus;
