"""add_users_table

Revision ID: 001_add_users_table
Revises: 8ca1320a9960
Create Date: 2026-08-13 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001_add_users_table'
down_revision: Union[str, None] = '8ca1320a9960'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create users table
    op.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            email VARCHAR(255) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            full_name VARCHAR(255) NOT NULL,
            role VARCHAR(50) NOT NULL CHECK (role IN ('hr', 'admin')),
            is_active BOOLEAN DEFAULT true,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        )
    """)
    
    # Create indexes
    op.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)")
    
    # Seed default HR user for development
    # Password: hr_password_123 (hashed with bcrypt)
    op.execute("""
        INSERT INTO users (email, password_hash, full_name, role)
        VALUES (
            'hr@aegislens.example.com',
            '$2b$12$qLgdzAvkDDK6SLUE.PE/SucZCUSVsJvr/LJRc94WyPv60RucrdXx.',
            'HR Admin User',
            'hr'
        )
        ON CONFLICT (email) DO NOTHING
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS users")
