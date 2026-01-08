"""Commercial readiness upgrade

Revision ID: 002_commercial_readiness
Revises: 001_initial
Create Date: 2024-01-02 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '002_commercial_readiness'
down_revision = '001_initial'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add new enums
    op.execute("CREATE TYPE scanintent AS ENUM ('internal_security_audit', 'compliance_assessment', 'bug_bounty_preparation')")
    op.execute("CREATE TYPE targetenvironment AS ENUM ('production', 'staging', 'development')")
    op.execute("CREATE TYPE assetcriticality AS ENUM ('low', 'medium', 'high', 'mission_critical')")
    op.execute("CREATE TYPE findingstatus AS ENUM ('active', 'dismissed', 'false_positive')")
    op.execute("CREATE TYPE dismissalreason AS ENUM ('not_applicable', 'acceptable_risk', 'false_positive', 'mitigated', 'other')")

    # Add fields to scans table
    op.add_column('scans', sa.Column('scan_intent', sa.Enum('internal_security_audit', 'compliance_assessment', 'bug_bounty_preparation', name='scanintent'), nullable=True))
    op.add_column('scans', sa.Column('target_environment', sa.Enum('production', 'staging', 'development', name='targetenvironment'), nullable=True))
    op.add_column('scans', sa.Column('asset_criticality', sa.Enum('low', 'medium', 'high', 'mission_critical', name='assetcriticality'), nullable=True))
    op.add_column('scans', sa.Column('business_context', sa.Text(), nullable=True))
    op.add_column('scans', sa.Column('legal_disclaimer_acknowledged', sa.Boolean(), nullable=True, server_default='false'))
    op.add_column('scans', sa.Column('authorization_confirmed', sa.Boolean(), nullable=True, server_default='false'))
    op.add_column('scans', sa.Column('authorization_confirmed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('scans', sa.Column('authorization_confirmed_by', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_scans_auth_confirmed_by', 'scans', 'users', ['authorization_confirmed_by'], ['id'])

    # Add fields to findings table
    op.add_column('findings', sa.Column('confidence_score', sa.Integer(), nullable=True))
    op.add_column('findings', sa.Column('status', sa.Enum('active', 'dismissed', 'false_positive', name='findingstatus'), nullable=True, server_default='active'))
    op.add_column('findings', sa.Column('analyst_notes', sa.Text(), nullable=True))
    op.add_column('findings', sa.Column('dismissed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('findings', sa.Column('dismissed_by', sa.Integer(), nullable=True))
    op.add_column('findings', sa.Column('dismissal_reason', sa.Enum('not_applicable', 'acceptable_risk', 'false_positive', 'mitigated', 'other', name='dismissalreason'), nullable=True))
    op.add_column('findings', sa.Column('dismissal_notes', sa.Text(), nullable=True))
    op.add_column('findings', sa.Column('owasp_top10_category', sa.String(), nullable=True))
    op.add_column('findings', sa.Column('owasp_asvs_category', sa.String(), nullable=True))
    op.create_foreign_key('fk_findings_dismissed_by', 'findings', 'users', ['dismissed_by'], ['id'])

    # Create audit_logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('workspace_id', sa.Integer(), nullable=False),
        sa.Column('scan_id', sa.Integer(), nullable=True),
        sa.Column('finding_id', sa.Integer(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('action', sa.String(), nullable=False),
        sa.Column('entity_type', sa.String(), nullable=False),
        sa.Column('entity_id', sa.Integer(), nullable=False),
        sa.Column('details', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('ip_address', sa.String(), nullable=True),
        sa.Column('user_agent', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ),
        sa.ForeignKeyConstraint(['scan_id'], ['scans.id'], ),
        sa.ForeignKeyConstraint(['finding_id'], ['findings.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_audit_logs_id'), 'audit_logs', ['id'], unique=False)


def downgrade() -> None:
    op.drop_table('audit_logs')
    op.drop_constraint('fk_findings_dismissed_by', 'findings', type_='foreignkey')
    op.drop_column('findings', 'owasp_asvs_category')
    op.drop_column('findings', 'owasp_top10_category')
    op.drop_column('findings', 'dismissal_notes')
    op.drop_column('findings', 'dismissal_reason')
    op.drop_column('findings', 'dismissed_by')
    op.drop_column('findings', 'dismissed_at')
    op.drop_column('findings', 'analyst_notes')
    op.drop_column('findings', 'status')
    op.drop_column('findings', 'confidence_score')
    op.drop_constraint('fk_scans_auth_confirmed_by', 'scans', type_='foreignkey')
    op.drop_column('scans', 'authorization_confirmed_by')
    op.drop_column('scans', 'authorization_confirmed_at')
    op.drop_column('scans', 'authorization_confirmed')
    op.drop_column('scans', 'legal_disclaimer_acknowledged')
    op.drop_column('scans', 'business_context')
    op.drop_column('scans', 'asset_criticality')
    op.drop_column('scans', 'target_environment')
    op.drop_column('scans', 'scan_intent')
    op.execute('DROP TYPE IF EXISTS dismissalreason')
    op.execute('DROP TYPE IF EXISTS findingstatus')
    op.execute('DROP TYPE IF EXISTS assetcriticality')
    op.execute('DROP TYPE IF EXISTS targetenvironment')
    op.execute('DROP TYPE IF EXISTS scanintent')

