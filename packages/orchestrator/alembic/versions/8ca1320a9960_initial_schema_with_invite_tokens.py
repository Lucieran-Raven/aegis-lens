"""initial_schema_with_invite_tokens

Revision ID: 8ca1320a9960
Revises: 
Create Date: 2026-08-12 17:46:23.318720

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8ca1320a9960'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create sessions table with invite token support
    op.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            session_id VARCHAR(255) UNIQUE NOT NULL,
            invite_token VARCHAR(255) UNIQUE NOT NULL,
            candidate_name VARCHAR(255) NOT NULL,
            hr_user_id VARCHAR(255) NOT NULL,
            status VARCHAR(50) DEFAULT 'scheduled',
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            scheduled_time TIMESTAMP WITH TIME ZONE,
            duration_minutes INTEGER,
            metadata JSONB DEFAULT '{}'
        )
    """)
    
    # Create indexes for sessions
    op.execute("CREATE INDEX IF NOT EXISTS idx_session_id ON sessions(session_id)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_invite_token ON sessions(invite_token)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_hr_user_id ON sessions(hr_user_id)")
    
    # Create verdicts table
    op.execute("""
        CREATE TABLE IF NOT EXISTS verdicts (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            session_id VARCHAR(255) NOT NULL,
            status VARCHAR(50) NOT NULL,
            trust_score FLOAT NOT NULL,
            confidence FLOAT NOT NULL,
            reasoning TEXT,
            anomaly JSONB,
            trend JSONB,
            metadata JSONB,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        )
    """)
    
    # Create recommendations table
    op.execute("""
        CREATE TABLE IF NOT EXISTS recommendations (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            session_id VARCHAR(255) NOT NULL,
            verdict_id UUID,
            risk_level VARCHAR(50),
            summary TEXT,
            recommendations JSONB,
            suggested_flow JSONB,
            metadata JSONB,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        )
    """)
    
    # Create trust_history table
    op.execute("""
        CREATE TABLE IF NOT EXISTS trust_history (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            session_id VARCHAR(255) NOT NULL,
            trust_score FLOAT NOT NULL,
            recorded_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        )
    """)


def downgrade() -> None:
    # Drop tables in reverse order
    op.execute("DROP TABLE IF EXISTS trust_history")
    op.execute("DROP TABLE IF EXISTS recommendations")
    op.execute("DROP TABLE IF EXISTS verdicts")
    op.execute("DROP TABLE IF EXISTS sessions")
